#!/usr/bin/env python3
"""Make the step photos and the animated clips from plan.json, through the Higgsfield CLI or the VidLab API.
(Using the Higgsfield MCP inside Claude instead? SKILL.md has the exact tool calls. This script is the no-MCP path.)

  python3 gen.py photos runs/x/plan.json --backend hf|vidlab [--only 3,4]
  python3 gen.py clips  runs/x/plan.json --backend hf|vidlab [--preview] [--only 2,5] [--quote]

photos  For every step without a photo file yet: step 0 with "prompt" = a new start photo (text to image).
        Later steps edit the step before them ("edit" = what changes). "crop" first cuts a close-up out of the step
        before (zoom.py), "paste": "05 into 02" first puts close-up 05 back into wide 02. Saves photos/NN.png.
clips   One clip per consecutive pair (plan["clips"]: from, to, seconds, prompt), start frame + end frame.
        --preview = the short low-res test (3 s) into preview/NN.mp4. Without it: the full clip into clips/NN.mp4.
        --quote = price it and stop (VidLab only; for Higgsfield use cost.py estimate or the MCP estimate tool).
Every paid call adds a line to <run>/ledger.jsonl, so `cost.py receipt <run>` is the real spend.
Existing files are skipped: delete a file to redo it.

Keys come from the environment only: VIDLAB_API_KEY for VidLab. The Higgsfield CLI uses its own login
(`higgsfield auth login`; check credits with `higgsfield account status`).
"""
import argparse, json, mimetypes, os, re, subprocess, sys, time, urllib.error, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cost  # noqa: E402  (price table)

EDIT = ('Edit this photo. Keep everything exactly the same: same room, same camera position, angle and framing, same light, '
        'same objects in the same places, same colors and the same phone-photo grain. Change only this: {edit} '
        'No people, no hands, no text, no logos.')

# backend -> settings. hf = Higgsfield CLI job types, vidlab = VidLab model ids
B = {
    'hf': {'start_model': 'gpt_image_2_6', 'start_args': {'quality': 'medium', 'resolution': '1k'}, 'start_price': ('gpt_image_2_6-1k-medium', 1.0),
           'edit_model': 'seedream_5_0_flash', 'edit_args': {'resolution': '2k'}, 'edit_price': ('seedream_5_0_flash-2k', 0.5),
           'video_model': 'wan3_0', 'video_args': {'resolution': '480p', 'generate_audio': 'false'}, 'video_price': ('wan3_0-480p', 0.75)},
    'vidlab': {'start_model': 'gpt-image-2', 'start_args': {}, 'start_price': ('vl:gpt-image-2', 0.03),
               'edit_model': 'seedream-5.0-flash', 'edit_args': {}, 'edit_price': ('vl:seedream-5.0-flash', 0.02),
               'video_model': 'gemini-omni-1.2-flash', 'video_args': {'resolution': '360p'}, 'video_price': ('vl:gemini-omni-1.2-flash-360p', 0.019)},
}


def log(run, what, model, amount, svc, job=''):
    line = {'what': what, 'service': svc, 'model': model, 'job': job, 'bucket': 'reel'}
    line['credits' if svc == 'higgsfield' else 'usd'] = round(amount, 4)
    with open(os.path.join(run, 'ledger.jsonl'), 'a') as f:
        f.write(json.dumps(line) + '\n')


def fetch(url, out):
    req = urllib.request.Request(url, headers={'User-Agent': 'curl/8.7.1'})
    with urllib.request.urlopen(req, timeout=600) as r, open(out, 'wb') as f:
        f.write(r.read())
    return out


# ---------- Higgsfield CLI ----------
def hf(job_type, args, media):
    cmd = ['higgsfield', 'generate', 'create', job_type, '--json', '--aspect_ratio', '9:16']
    for k, v in args.items():
        cmd += [f'--{k}', str(v)]
    for flag, path in media:
        cmd += [f'--{flag}', path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'higgsfield failed: {r.stderr.strip() or r.stdout.strip()}  (a false NSFW block? reword plainly and retry)')
    d = json.loads(r.stdout)
    jid = d[0] if isinstance(d, list) else (d.get('id') or d.get('job_id') or d['jobs'][0]['id'])
    jid = jid if isinstance(jid, str) else jid.get('id')
    subprocess.run(['higgsfield', 'generate', 'wait', jid, '--quiet'], capture_output=True)
    g = json.loads(subprocess.run(['higgsfield', 'generate', 'get', jid, '--json'], capture_output=True, text=True).stdout)
    url = g.get('result_url') or (g.get('results') or [{}])[0].get('url') or re.search(r'https://\S+\.(?:png|jpg|jpeg|webp|mp4)', json.dumps(g)).group(0)
    if g.get('status') not in (None, 'completed'):
        raise SystemExit(f'job {jid} ended {g.get("status")}: {g.get("error")}')
    return jid, url


# ---------- VidLab ----------
VL = 'https://vidlab.ai/v1'


def vl_key():
    k = os.environ.get('VIDLAB_API_KEY')
    if not k:
        raise SystemExit('set VIDLAB_API_KEY in your environment')
    return k


def vl_req(method, path, body=None, raw=None, ctype=None):
    h = {'Authorization': f'Bearer {vl_key()}', 'User-Agent': 'curl/8.7.1'}
    data = raw
    if body is not None:
        data = json.dumps(body).encode()
        h['Content-Type'] = 'application/json'
        if method == 'POST' and path == '/generations':
            h['Idempotency-Key'] = str(uuid.uuid4())
    if ctype:
        h['Content-Type'] = ctype
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(VL + path, data=data, headers=h, method=method), timeout=180))['data']
    except urllib.error.HTTPError as e:
        raise SystemExit(f'VidLab {e.code}: {e.read()[:400]}')


def vl_upload(path):
    return vl_req('POST', '/uploads', raw=open(path, 'rb').read(), ctype=mimetypes.guess_type(path)[0] or 'image/png')['url']


def vl_run(model, inp, out, max_cost):
    g = vl_req('POST', '/generations', {'model': model, 'input': inp, 'max_cost_usd': max_cost})
    gid = g['id']
    while True:
        try:
            g = vl_req('GET', f'/generations/{gid}?wait=60')
        except SystemExit:
            time.sleep(5); continue
        if g['status'] in ('succeeded', 'failed'):
            break
        time.sleep(2)
    if g['status'] != 'succeeded':
        raise SystemExit(f'{gid} failed: {g.get("error")}  (failed generations are not charged)')
    # /content redirects to storage that refuses the Authorization header: follow it by hand
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try:
        data = urllib.request.build_opener(NoRedir).open(urllib.request.Request(f'{VL}/generations/{gid}/content', headers={'Authorization': f'Bearer {vl_key()}'})).read()
        open(out, 'wb').write(data)
    except urllib.error.HTTPError as e:
        fetch(e.headers['Location'], out)
    return gid, float(g.get('cost_usd') or g.get('price_usd') or 0)


# ---------- steps ----------
def photos(a, plan, run):
    be = B[a.backend]
    steps = plan['steps']
    os.makedirs(os.path.join(run, 'photos'), exist_ok=True)
    for i, s in enumerate(steps):
        out = os.path.join(run, s['photo'])
        if os.path.exists(out) or (a.only and i + 1 not in a.only):
            continue
        if i == 0:
            if 'prompt' not in s:
                raise SystemExit('step 1 needs a photo file or a "prompt"')
            prompt, refs, model, args, price, what = s['prompt'], [], be['start_model'], be['start_args'], be['start_price'], 'start photo'
        else:
            base = os.path.join(run, steps[i - 1]['photo'])
            if s.get('crop'):
                c = s['crop']
                base2 = os.path.join(run, 'work', f'{i + 1:02d}_base.png')
                os.makedirs(os.path.dirname(base2), exist_ok=True)
                subprocess.run([sys.executable, os.path.join(HERE, 'zoom.py'), 'crop', base, '--out', base2,
                                '--cx', str(c.get('cx', .5)), '--top', str(c.get('top', .25)), '--width', str(c.get('width', .5))], check=True)
                base = base2
            if s.get('paste'):
                close_n, wide_n = re.findall(r'\d+', s['paste'])[:2]
                close, wide = os.path.join(run, steps[int(close_n) - 1]['photo']), os.path.join(run, steps[int(wide_n) - 1]['photo'])
                boxes = [f for f in os.listdir(os.path.join(run, 'work')) if f.endswith('.box.json')]
                if not boxes:
                    raise SystemExit('paste needs the .box.json from the crop step (work/)')
                base2 = os.path.join(run, 'work', f'{i + 1:02d}_base.png')
                subprocess.run([sys.executable, os.path.join(HERE, 'zoom.py'), 'paste', wide, close, '--box',
                                os.path.join(run, 'work', sorted(boxes)[-1]), '--out', base2], check=True)
                base = base2
            prompt, refs, model, args, price, what = EDIT.format(edit=s['edit'].strip()), [base], be['edit_model'], be['edit_args'], be['edit_price'], f'step {i + 1:02d} edit'
        print(f'[{what}] {model} ...', flush=True)
        if a.backend == 'hf':
            jid, url = hf(model, {'prompt': prompt, **args}, [('image-references', r) for r in refs])
            fetch(url, out)
            log(run, what, model, price[1], 'higgsfield', jid)
        else:
            inp = {'prompt': prompt, 'aspect_ratio': '9:16', **args}
            if refs:
                inp['images'] = [vl_upload(r) for r in refs]
            gid, usd = vl_run(model, inp, out, max_cost=0.2)
            log(run, what, model, usd or price[1], 'vidlab', gid)
        print('  ->', out)


def clips(a, plan, run):
    be = B[a.backend]
    steps = plan['steps']
    folder = 'preview' if a.preview else 'clips'
    os.makedirs(os.path.join(run, folder), exist_ok=True)
    total = 0.0
    for i, c in enumerate(plan['clips']):
        if a.only and i + 1 not in a.only:
            continue
        out = os.path.join(run, folder, f'{i + 1:02d}.mp4') if a.preview else os.path.join(run, c.get('file') or f'clips/{i + 1:02d}.mp4')
        if os.path.exists(out):
            continue
        secs = 3 if a.preview else int(c.get('seconds', 5))
        start, end = os.path.join(run, steps[c['from']]['photo']), os.path.join(run, steps[c['to']]['photo'])
        print(f'[clip {i + 1:02d}{" preview" if a.preview else ""}] {be["video_model"]} {secs}s ...', flush=True)
        if a.backend == 'hf':
            if a.quote:
                total += secs * be['video_price'][1]; continue
            jid, url = hf(be['video_model'], {'prompt': c['prompt'], 'duration': secs, **be['video_args']},
                          [('start-image', start), ('end-image', end)])
            fetch(url, out)
            log(run, f'clip {i + 1:02d} {"preview " if a.preview else ""}{secs}s', be['video_model'], secs * be['video_price'][1], 'higgsfield', jid)
        else:
            inp = {'prompt': c['prompt'], 'duration': secs, 'aspect_ratio': '9:16', 'image_mode': 'first_frame', **be['video_args']}
            if a.quote:
                q = vl_req('POST', '/generations/quote', {'model': be['video_model'], 'input': inp})
                total += float(q.get('price_usd', 0)); print('  quote', q); continue
            inp['images'] = [vl_upload(start)]
            inp['end_image'] = vl_upload(end)
            gid, usd = vl_run(be['video_model'], inp, out, max_cost=0.6)
            log(run, f'clip {i + 1:02d} {"preview " if a.preview else ""}{secs}s', be['video_model'], usd or secs * be['video_price'][1], 'vidlab', gid)
        print('  ->', out)
    if a.quote:
        unit = 'credits' if a.backend == 'hf' else 'USD'
        print(f'QUOTE: {total:.2f} {unit} for these clips')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['photos', 'clips'])
    ap.add_argument('plan')
    ap.add_argument('--backend', choices=list(B), default='hf')
    ap.add_argument('--only', help='comma separated step or clip numbers, 1-based')
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--quote', action='store_true')
    a = ap.parse_args()
    a.only = [int(x) for x in a.only.split(',')] if a.only else None
    run = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan))
    photos(a, plan, run) if a.what == 'photos' else clips(a, plan, run)


if __name__ == '__main__':
    main()
