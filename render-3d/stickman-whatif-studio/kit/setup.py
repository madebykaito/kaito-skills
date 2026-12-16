"""setup.py: find or install every free tool the kit needs, then write kit/env.json. Run it with any Python 3.10+:
    python kit/setup.py            (Mac/Linux: python3 kit/setup.py)

It reuses what is already on this computer before it downloads anything:
  python   a Python that already has kokoro-onnx, soundfile, numpy, pillow, faster-whisper and imageio-ffmpeg
           (this one, or a venv under ~/.cache/*/venv); otherwise it makes ~/.cache/stickman-studio/venv and pip-installs them
  blender  Blender 4.2+ (PATH, the usual install folders, ./blender/); otherwise the free portable Blender from blender.org
  ffmpeg   from imageio-ffmpeg (comes with the packages)
  voice    the Kokoro-82M model (kokoro-v1.0.onnx + voices-v1.0.bin, Apache-2.0, ~350 MB) from ~/.cache or its GitHub release
  timing   the faster-whisper base.en model (~150 MB) for word times
  font     a heavy rounded font for captions: Nunito (OFL) from Google Fonts' GitHub, else a bold system font
Nothing here needs an account, a key or a card. If a download fails, run it again; every step falls back to the next option."""
import glob, json, os, platform, re, shutil, subprocess, sys, tarfile, urllib.request, zipfile

KIT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(KIT)
HOME = os.path.join(os.path.expanduser("~"), ".cache", "stickman-studio")
os.makedirs(HOME, exist_ok=True)
WIN = platform.system() == "Windows"
PKGS = ["kokoro-onnx", "soundfile", "numpy", "pillow", "faster-whisper", "imageio-ffmpeg"]
CHECK = "import kokoro_onnx, soundfile, numpy, PIL, faster_whisper, imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
NUNITO_URL = "https://github.com/google/fonts/raw/main/ofl/nunito/Nunito%5Bwght%5D.ttf"


def say(*a):
    print("[setup]", *a, flush=True)


def py_ok(py):
    try:
        r = subprocess.run([py, "-c", CHECK], capture_output=True, text=True, timeout=180)
        return r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


def find_python():
    cands = [sys.executable]
    pat = "Scripts/python.exe" if WIN else "bin/python"
    cands += [os.path.join(HOME, "venv", pat)]
    cands += sorted(glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "*", "venv", pat)))
    cands += sorted(glob.glob(os.path.join(ROOT, ".venv", pat)))
    for c in cands:
        if os.path.exists(c):
            ff = py_ok(c)
            if ff:
                return c, ff
    venv = os.path.join(HOME, "venv")
    say("making a Python venv in", venv, "(once)")
    subprocess.run([sys.executable, "-m", "venv", venv], check=True)
    py = os.path.join(venv, pat)
    subprocess.run([py, "-m", "pip", "install", "--upgrade", "pip"], check=False)
    subprocess.run([py, "-m", "pip", "install"] + PKGS, check=True)
    ff = py_ok(py)
    if not ff:
        sys.exit("the packages did not install: run `" + py + " -m pip install " + " ".join(PKGS) + "` and read the error")
    return py, ff


def blender_ok(p):
    try:
        out = subprocess.run([p, "-b", "--factory-startup", "--version"], capture_output=True, text=True, timeout=180).stdout
        m = re.search(r"Blender (\d+)\.(\d+)", out)
        return bool(m) and (int(m.group(1)), int(m.group(2))) >= (4, 2)
    except Exception:
        return False


def find_blender():
    cands = []
    if os.environ.get("BLENDER"): cands.append(os.environ["BLENDER"])
    if shutil.which("blender"): cands.append(shutil.which("blender"))
    local = os.path.join(HOME, "blender")
    pats = [os.path.join(local, "**", "blender.exe"), os.path.join(local, "**", "blender"), os.path.join(ROOT, "blender", "**", "blender*")]
    if WIN:
        pats += [r"C:\Program Files\Blender Foundation\*\blender.exe", os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\*\blender.exe"),
                 r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"]
    elif platform.system() == "Darwin":
        pats += ["/Applications/Blender*.app/Contents/MacOS/Blender"]
    else:
        pats += ["/usr/bin/blender", "/snap/bin/blender", os.path.expanduser("~/blender*/blender")]
    for pat in pats:
        cands += sorted(glob.glob(pat, recursive=True), reverse=True)
    for c in cands:
        if os.path.isfile(c) and blender_ok(c):
            return c
    if platform.system() == "Darwin":
        sys.exit("No Blender found. Install Blender from https://www.blender.org/download/ (free), then run this again.")
    base = "https://download.blender.org/release/Blender5.2/"
    arch = "windows-x64.zip" if WIN else "linux-x64.tar.xz"
    listing = urllib.request.urlopen(base, timeout=60).read().decode()
    files = sorted(set(re.findall(r'href="(blender-5\.2\.\d+-' + re.escape(arch) + ')"', listing)), key=lambda s: int(re.search(r"5\.2\.(\d+)", s).group(1)))
    if not files: sys.exit("could not find the portable Blender on download.blender.org: install Blender 4.2+ yourself and run this again")
    os.makedirs(local, exist_ok=True)
    dst = os.path.join(local, files[-1])
    say("downloading Blender (once, ~350 MB):", base + files[-1])
    urllib.request.urlretrieve(base + files[-1], dst + ".part"); os.replace(dst + ".part", dst)
    (zipfile.ZipFile(dst).extractall if dst.endswith(".zip") else tarfile.open(dst).extractall)(local)
    for c in glob.glob(os.path.join(local, "**", "blender.exe" if WIN else "blender"), recursive=True):
        if blender_ok(c): return c
    sys.exit("the portable Blender did not run")


def find_kokoro():
    for name in ("kokoro-v1.0.onnx",):
        hits = glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "*", "models", name)) + glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "*", name))
        for h in hits:
            v = os.path.join(os.path.dirname(h), "voices-v1.0.bin")
            if os.path.getsize(h) > 300e6 and os.path.exists(v):
                return h, v
    d = os.path.join(HOME, "models"); os.makedirs(d, exist_ok=True)
    for n in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(d, n)
        if not os.path.exists(p):
            say("downloading the free Kokoro voice model (once):", n)
            urllib.request.urlretrieve(KOKORO_URL + n, p + ".part"); os.replace(p + ".part", p)
    return os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin")


def find_whisper(py):
    hits = glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "*", "models", "whisper-base.en", "model.bin"))
    if hits:
        return os.path.dirname(hits[0])
    d = os.path.join(HOME, "models", "whisper-base.en")
    if not os.path.exists(os.path.join(d, "model.bin")):
        say("downloading the word-timing model (once, ~150 MB)")
        r = subprocess.run([py, "-c", f"from faster_whisper import download_model; download_model('base.en', output_dir=r'{d}')"])
        if r.returncode != 0:
            say("timing model download failed: voice.py will estimate word times instead (captions a little less exact)")
            return None
    return d


def find_font():
    home = os.path.expanduser("~")
    for pat in [os.path.join(ROOT, "assets", "fonts", "*.ttf"), os.path.join(home, ".cache", "*", "fonts", "Nunito*.ttf"), os.path.join(home, ".cache", "*", "fonts", "Montserrat*.ttf")]:
        hits = sorted(glob.glob(pat))
        if hits: return hits[0]
    d = os.path.join(HOME, "fonts"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "Nunito.ttf")
    try:
        say("downloading the caption font Nunito (OFL, once)")
        urllib.request.urlretrieve(NUNITO_URL, p + ".part"); os.replace(p + ".part", p)
        return p
    except Exception as e:
        say("font download failed (", e, "): using a bold system font")
    for f in [r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\seguibl.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf"]:
        if os.path.exists(f): return f
    return ""


def main():
    py, ff = find_python(); say("python:", py)
    bl = find_blender(); say("blender:", bl)
    km, kv = find_kokoro(); say("kokoro:", km)
    wh = find_whisper(py); say("timing model:", wh)
    font = find_font(); say("font:", font)
    env = {"python": py, "blender": bl, "ffmpeg": ff, "kokoro_model": km, "kokoro_voices": kv, "whisper": wh, "font": font}
    json.dump(env, open(os.path.join(KIT, "env.json"), "w"), indent=1)
    say("wrote", os.path.join(KIT, "env.json"))
    print(json.dumps(env, indent=1))


if __name__ == "__main__":
    main()
