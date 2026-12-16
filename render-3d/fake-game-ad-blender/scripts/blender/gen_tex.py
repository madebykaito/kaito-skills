import os as _os
BL = _os.environ.get('FGA_WORK', _os.getcwd()).replace(chr(92), '/')  # working folder (was a hard-coded sandbox path)
import numpy as np, cv2
rng = np.random.default_rng(11)
def pnoise(h, w, f0, f1, seed):
    """periodic band-limited noise in [−1,1]"""
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h; fx = np.fft.fftfreq(w)[None, :] * w
    # anisotropic: texture covers 12.4 x 24.8 m -> equalise units (2x more cycles along y)
    fr = np.sqrt(fx ** 2 + (fy / 2) ** 2)
    amp = np.where((fr >= f0) & (fr <= f1), 1.0 / np.maximum(fr, 1) ** 1.0, 0)
    spec = amp * np.exp(2j * np.pi * r.random((h, w)))
    n = np.real(np.fft.ifft2(spec)); n /= np.abs(n).max() + 1e-9
    return n
H, W = 3072, 1536   # 24.8 m (y) x 12.4 m (x)
low = pnoise(H, W, 1, 6, 1); mid = pnoise(H, W, 6, 40, 2); hi = pnoise(H, W, 60, 700, 3)
base = 0.235 + 0.035 * low + 0.025 * mid + 0.05 * hi
# aggregate speckle
sp = rng.random((H, W)); base += np.where(sp > 0.985, 0.08, 0) - np.where(sp < 0.01, 0.06, 0)
base = cv2.GaussianBlur(base.astype(np.float32), (0, 0), 0.6)
# patches (repairs): darker smooth asphalt blocks
pt = pnoise(H, W, 1, 4, 5)
patch = cv2.GaussianBlur(((pt > 0.55)).astype(np.float32), (0, 0), 2)
base = base * (1 - 0.35 * patch) + 0.13 * patch * 0.35
# cracks: ridges of band noise
cn = pnoise(H, W, 3, 14, 7) + 0.25 * pnoise(H, W, 14, 60, 8)
crack = np.clip(1 - np.abs(cn) / 0.018, 0, 1)
cmask = (pnoise(H, W, 1, 5, 9) > 0.15).astype(np.float32)
cmask = cv2.GaussianBlur(cmask, (0, 0), 25)
crack = crack * cmask
base = base * (1 - 0.75 * crack)
# oil / tyre wear stains
st = pnoise(H, W, 2, 10, 12)
base *= 1 - 0.18 * np.clip(st - 0.3, 0, 1) * 2
col = np.stack([base, base * 1.01, base * 1.04], -1)
# road paint (x from -6.2..6.2 m)
x = (np.arange(W) + 0.5) / W * 12.4 - 6.2
y = (np.arange(H) + 0.5) / H * 24.8
X = np.broadcast_to(x[None, :], (H, W)); Y = np.broadcast_to(y[:, None], (H, W))
wear = np.clip(0.75 + 0.6 * pnoise(H, W, 10, 120, 13), 0, 1) * (1 - 0.6 * crack)
yl = ((np.abs(np.abs(X) - 0.16) < 0.07)).astype(np.float32)
yl = cv2.GaussianBlur(yl, (0, 0), 0.8) * wear
edge = (np.abs(np.abs(X) - 5.5) < 0.09).astype(np.float32)
edge = cv2.GaussianBlur(edge, (0, 0), 0.8) * wear
# dashed lane lines at x=±2.9 (between platforms region appear before platforms)
dash = ((np.abs(np.abs(X) - 3.0) < 0.07) & ((Y % 6.2) < 3.1)).astype(np.float32)
dash = cv2.GaussianBlur(dash, (0, 0), 0.8) * wear
for m_, c in ((yl, (0.95, 0.66, 0.04)), (edge, (0.86, 0.86, 0.83)), (dash, (0.86, 0.86, 0.83))):
    col = col * (1 - m_[..., None]) + np.array(c)[None, None] * m_[..., None]
height = (0.5 + 0.25 * hi + 0.12 * mid - 0.6 * crack + 0.08 * (yl + edge + dash)).astype(np.float32)
srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.clip(col, 0, 1), 1 / 2.4) - 0.055)
cv2.imwrite(BL + '/tex_asphalt.png', (np.clip(srgb[..., ::-1], 0, 1) * 255).astype(np.uint8))
cv2.imwrite(BL + '/tex_asphalt_h.png', (np.clip(height, 0, 1) * 255).astype(np.uint8))
# ---- facade tile: 8 x 12 window cells, wall transparent mask in alpha
CW, CH = 64, 56
fw, fh = 8, 12
img = np.zeros((fh * CH, fw * CW, 4), np.float32)
r2 = np.random.default_rng(5)
for j in range(fh):
    for i in range(fw):
        v = r2.random()
        c = np.array([0.10, 0.16, 0.26]) if v < 0.55 else (np.array([0.2, 0.3, 0.42]) if v < 0.88 else (np.array([0.5, 0.58, 0.66]) if v < 0.96 else np.array([0.75, 0.68, 0.5])))
        y0, x0 = j * CH, i * CW
        img[y0 + 11:y0 + CH - 9, x0 + 10:x0 + CW - 10, :3] = c
        img[y0 + 11:y0 + CH - 9, x0 + 10:x0 + CW - 10, 3] = 1
        # reflection gradient + frame bar
        gy = np.linspace(1.25, 0.8, CH - 20)[:, None, None]
        img[y0 + 11:y0 + CH - 9, x0 + 10:x0 + CW - 10, :3] *= gy
        img[y0 + 11:y0 + CH - 9, x0 + CW // 2 - 1:x0 + CW // 2 + 1, :3] *= 0.5
srgb = np.where(img[..., :3] <= 0.0031308, img[..., :3] * 12.92, 1.055 * np.power(np.clip(img[..., :3], 0, 1), 1 / 2.4) - 0.055)
out = np.concatenate([srgb[..., ::-1], img[..., 3:]], -1)
cv2.imwrite(BL + '/tex_facade.png', (out * 255).astype(np.uint8))
print('ok')
