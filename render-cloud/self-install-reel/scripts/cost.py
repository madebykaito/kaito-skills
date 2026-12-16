#!/usr/bin/env python3
"""Two jobs: the estimate BEFORE you spend, and the receipt AFTER.

  estimate  python3 cost.py estimate --clips 7 --seconds 6 [--model wan3_0-480p] [--previews 2] [--rerolls 1] [--photos 8]
            prints what the reel will cost on every start+end frame model in the table, cheapest first,
            and the total for the model you picked. Run it and show the number before generating anything.

  receipt   python3 cost.py receipt runs/tv-mount [--usd-per-credit 0.0417]
            reads <run>/ledger.jsonl (one line per paid call: {"what", "service", "job", "credits" or "usd", "bucket"})
            and prints the total per bucket. bucket "reel" = what the reel cost, "research" = one-time model tests.

Prices checked Dec 8 2026 (Higgsfield estimate_video_cost / estimate_image_cost quotes, VidLab /v1/models).
Higgsfield credits are turned into dollars with --usd-per-credit: 0.0417 is the 6,000-credit plan billed monthly
($250 / 6,000). Billed yearly it is about 0.0133. Use your own plan's number.
"""
import argparse, json, os

# per second of video, start + end frame supported, no audio. hf = Higgsfield credits, vl = VidLab dollars
VIDEO = {
    'wan3_0-480p':            {'svc': 'hf', 'per_s': 0.75, 'note': 'Higgsfield wan3_0 480p. THE PICK: rigid parts, real physics, cheapest that held up'},
    'gemini_omni_1_2-360p':   {'svc': 'hf', 'per_s': 0.75, 'note': 'Higgsfield gemini_omni_flash_1_2 360p. Clean motion but 360p is soft'},
    'kling_o3_flf-std':       {'svc': 'hf', 'per_s': 1.0,  'note': 'Higgsfield kling_o3_flf std 720p. Melted the bracket in our test'},
    'kling_o3_flf-pro':       {'svc': 'hf', 'per_s': 1.25, 'note': 'Higgsfield kling_o3_flf pro'},
    'kling3_0-std':           {'svc': 'hf', 'per_s': 1.25, 'note': 'Higgsfield kling3_0 std, sound off'},
    'wan3_0-720p':            {'svc': 'hf', 'per_s': 1.5,  'note': 'Higgsfield wan3_0 720p: the upgrade if 480p looks soft'},
    'wan2_7-720p':            {'svc': 'hf', 'per_s': 1.5,  'note': 'Higgsfield wan2_7 720p'},
    'minimax_h3_max-480p':    {'svc': 'hf', 'per_s': 1.5,  'note': 'Higgsfield minimax_h3_max 480p'},
    'veo3_1_lite':            {'svc': 'hf', 'per_s': 1.5,  'note': 'Higgsfield veo3_1_lite (4, 6 or 8 s only)'},
    'seedance_2_5_flash-480p': {'svc': 'hf', 'per_s': 2.0, 'note': 'Higgsfield seedance_2_5_flash 480p'},
    'gemini_omni_1_2-720p':   {'svc': 'hf', 'per_s': 2.25, 'note': 'Higgsfield gemini_omni_flash_1_2 720p'},
    'seedance_2_0-480p':      {'svc': 'hf', 'per_s': 3.0,  'note': 'Higgsfield seedance_2_0 480p'},
    'seedance_2_5-480p-draft': {'svc': 'hf', 'per_s': 3.0, 'note': 'Higgsfield seedance_2_5 480p draft (can be finalized later)'},
    'flux_3_video-720p':      {'svc': 'hf', 'per_s': 6.0,  'note': 'Higgsfield flux_3_video 720p'},
    'vl:gemini-omni-1.2-flash-360p': {'svc': 'vl', 'per_s': 0.019, 'note': 'VidLab, cheapest per second anywhere, 360p'},
    'vl:pixverse-v6-360p':    {'svc': 'vl', 'per_s': 0.02,  'note': 'VidLab pixverse-v6 360p (5, 8 or 10 s)'},
    'vl:wan-4-preview-480p':  {'svc': 'vl', 'per_s': 0.025, 'note': 'VidLab wan-4-preview 480p (untested here)'},
    'vl:seedance-2.0-mini-480p': {'svc': 'vl', 'per_s': 0.03, 'note': 'VidLab seedance-2.0-mini 480p'},
    'vl:pixverse-v6-720p':    {'svc': 'vl', 'per_s': 0.04,  'note': 'VidLab pixverse-v6 720p'},
    'vl:gemini-omni-1.2-flash-720p': {'svc': 'vl', 'per_s': 0.044, 'note': 'VidLab gemini-omni-1.2-flash 720p'},
    'vl:minimax-h3-768p':     {'svc': 'vl', 'per_s': 0.045, 'note': 'VidLab minimax-h3 768p'},
    'vl:wan-4-preview-720p':  {'svc': 'vl', 'per_s': 0.05,  'note': 'VidLab wan-4-preview 720p'},
    'vl:kling-3.0-omni-720p': {'svc': 'vl', 'per_s': 0.09,  'note': 'VidLab kling-3.0-omni 720p'},
}
# per image edit
IMAGE = {
    'seedream_5_0_flash-2k': {'svc': 'hf', 'each': 0.5,  'note': 'Higgsfield. THE PICK for step edits: keeps the room, 2k out'},
    'gpt_image_2_6-1k-low':  {'svc': 'hf', 'each': 0.75, 'note': 'Higgsfield'},
    'gpt_image_2_6-1k-medium': {'svc': 'hf', 'each': 1.0, 'note': 'Higgsfield. THE PICK for the first photo (most real)'},
    'nano_banana_2-1k':      {'svc': 'hf', 'each': 1.5,  'note': 'Higgsfield'},
    'vl:seedream-5.0-flash': {'svc': 'vl', 'each': 0.02, 'note': 'VidLab'},
    'vl:gpt-image-2':        {'svc': 'vl', 'each': 0.03, 'note': 'VidLab'},
    'vl:nano-banana-2':      {'svc': 'vl', 'each': 0.03, 'note': 'VidLab'},
}


def usd(svc, amount, rate):
    return amount * rate if svc == 'hf' else amount


def estimate(a):
    seconds = a.clips * a.seconds + a.previews * a.preview_seconds + a.rerolls * a.seconds
    img = IMAGE[a.image_model]
    img_usd = usd(img['svc'], img['each'], a.usd_per_credit) * (a.photos + a.photo_rerolls)
    rows = []
    for k, m in VIDEO.items():
        v = usd(m['svc'], m['per_s'], a.usd_per_credit) * seconds
        rows.append((v + img_usd, k, m))
    rows.sort()
    print(f'{a.clips} clips x {a.seconds}s + {a.previews} previews x {a.preview_seconds}s + {a.rerolls} re-rolls '
          f'= {seconds}s of video, + {a.photos + a.photo_rerolls} photos on {a.image_model} (${img_usd:.2f})')
    print(f'{"total":>8}  model')
    for tot, k, m in rows:
        mark = '  <-- picked' if k == a.model else ''
        print(f'  ${tot:6.2f}  {k:32s} {m["note"]}{mark}')
    pick = next(r for r in rows if r[1] == a.model)
    print(f'\nESTIMATE: ${pick[0]:.2f} on {a.model} (credits at ${a.usd_per_credit}/credit). Target: under $3 per reel.')


def receipt(a):
    path = os.path.join(a.run, 'ledger.jsonl')
    tot = {}
    lines = [json.loads(l) for l in open(path) if l.strip()]
    for x in lines:
        b = x.get('bucket', 'reel')
        d = x['usd'] if 'usd' in x else x['credits'] * a.usd_per_credit
        t = tot.setdefault(b, [0.0, 0.0, 0])
        t[0] += x.get('credits', 0)
        t[1] += d
        t[2] += 1
        if a.lines:
            print(f'  {b:8s} {x.get("credits", 0):6.2f} cr  ${d:5.2f}  {x["what"]}')
    for b, (c, d, n) in tot.items():
        print(f'{b}: {n} paid calls, {c:.2f} credits = ${d:.2f}')
    allc = sum(t[0] for t in tot.values())
    alld = sum(t[1] for t in tot.values())
    print(f'all: {allc:.2f} credits = ${alld:.2f}  (at ${a.usd_per_credit}/credit)')
    out = os.path.join(a.run, 'cost.json')
    json.dump({'usd_per_credit': a.usd_per_credit, 'buckets': {b: {'credits': round(c, 2), 'usd': round(d, 2), 'calls': n} for b, (c, d, n) in tot.items()},
               'total_usd': round(alld, 2)}, open(out, 'w'), indent=2)
    print('wrote', out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('estimate')
    e.add_argument('--clips', type=int, required=True)
    e.add_argument('--seconds', type=float, default=6)
    e.add_argument('--model', default='wan3_0-480p', choices=list(VIDEO))
    e.add_argument('--previews', type=int, default=0, help='short previews (risky pairs only)')
    e.add_argument('--preview-seconds', type=float, default=3)
    e.add_argument('--rerolls', type=int, default=1, help='budget for redoing bad clips')
    e.add_argument('--photos', type=int, default=0, help='step photos to generate (0 if you have real photos)')
    e.add_argument('--photo-rerolls', type=int, default=1)
    e.add_argument('--image-model', default='seedream_5_0_flash-2k', choices=list(IMAGE))
    e.add_argument('--usd-per-credit', type=float, default=0.0417)
    r = sub.add_parser('receipt')
    r.add_argument('run')
    r.add_argument('--usd-per-credit', type=float, default=0.0417)
    r.add_argument('--lines', action='store_true')
    a = ap.parse_args()
    estimate(a) if a.cmd == 'estimate' else receipt(a)


if __name__ == '__main__':
    main()
