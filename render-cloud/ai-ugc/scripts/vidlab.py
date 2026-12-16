#!/usr/bin/env python3
"""Small VidLab client (vidlab.ai): upload a file, quote, submit a generation, wait, download.

usage:  python3 vidlab.py balance
        python3 vidlab.py quote <model> <input.json>      price + time estimate, spends nothing
        python3 vidlab.py upload <file>                    prints the hosted URL

in code: import vidlab; url = vidlab.upload('start.jpg'); out, g = vidlab.run('gpt-image-2', {...}, 'out.png', max_cost=0.05)

The key comes from the VIDLAB_API_KEY environment variable. It is never printed."""
import json, os, sys, time, uuid, base64, mimetypes, urllib.request, urllib.error

API = 'https://vidlab.ai/v1'


class VidlabError(RuntimeError):
    pass


def _key():
    k = os.environ.get('VIDLAB_API_KEY', '').strip()
    if not k:
        raise SystemExit('Set VIDLAB_API_KEY first (export VIDLAB_API_KEY=...).')
    return k


def _req(method, path, body=None, headers=None, raw=None, timeout=120):
    h = {'Authorization': f'Bearer {_key()}', **(headers or {})}
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None:
        h['Content-Type'] = 'application/json'
    r = urllib.request.Request(f'{API}{path}', data=data, headers=h, method=method)
    try:
        return json.load(urllib.request.urlopen(r, timeout=timeout))
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get('error', {})
        except Exception:
            err = {}
        raise VidlabError(f"{e.code} {err.get('code')}: {err.get('message')}") from None


def balance():
    return _req('GET', '/balance')['data']['available_usd']


def upload(path):
    mime = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    with open(path, 'rb') as f:
        raw = f.read()
    return _req('POST', '/uploads', raw=raw, headers={'Content-Type': mime, 'X-File-Name': os.path.basename(path)})['data']['url']


def quote(model, inp):
    return _req('POST', '/generations/quote', {'model': model, 'input': inp})['data']


def submit(model, inp, max_cost=None, key=None):
    body = {'model': model, 'input': inp}
    if max_cost is not None:
        body['max_cost_usd'] = max_cost
    return _req('POST', '/generations', body, headers={'Idempotency-Key': key or str(uuid.uuid4())})['data']


def wait(gid):
    while True:
        try:
            g = _req('GET', f'/generations/{gid}?wait=60', timeout=120)['data']
        except (TimeoutError, OSError):
            time.sleep(3)
            continue  # the long poll can outlive the socket: ask again
        except VidlabError as e:
            if str(e)[:1] == '5':
                time.sleep(5)
                continue  # 5xx blips while the job keeps running
            raise
        if g['status'] in ('succeeded', 'failed'):
            return g
        time.sleep(1)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def download(gid, out):
    """/content answers with a redirect to signed storage. Follow it WITHOUT the key (storage refuses an Authorization header)."""
    r = urllib.request.Request(f'{API}/generations/{gid}/content', headers={'Authorization': f'Bearer {_key()}'})
    try:
        data = urllib.request.build_opener(_NoRedirect).open(r, timeout=300).read()
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 303, 307, 308):
            raise
        data = urllib.request.urlopen(urllib.request.Request(e.headers['Location'], headers={'User-Agent': 'curl/8.7.1'}), timeout=300).read()
    with open(out, 'wb') as f:
        f.write(data)
    return out


def run(model, inp, out, max_cost=None):
    """submit + wait + download. Returns (out_path, generation dict). Raises VidlabError on a failed job."""
    g = wait(submit(model, inp, max_cost)['id'])
    if g['status'] != 'succeeded':
        err = g.get('error') or {}
        raise VidlabError(f"{g['id']} failed: {err.get('code')} {err.get('message')}")
    return download(g['id'], out), g


def cost(g):
    for k in ('cost_usd', 'charged_usd', 'price_usd'):
        if isinstance(g, dict) and g.get(k) is not None:
            return float(g[k])
    return None


def data_url(path, mime=None):
    """A file as a data: URL, to send small images and clips inline (VidLab request bodies max about 1 MB)."""
    mime = mime or mimetypes.guess_type(path)[0] or 'application/octet-stream'
    with open(path, 'rb') as f:
        return f'data:{mime};base64,' + base64.b64encode(f.read()).decode()


def small_jpg(path, out, longest=1280, quality=88):
    """A resized JPEG copy (longest side in px), small enough to send inline."""
    from PIL import Image
    im = Image.open(path).convert('RGB')
    s = longest / max(im.size)
    if s < 1:
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im.save(out, quality=quality)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
    elif a[0] == 'balance':
        print('balance $', balance())
    elif a[0] == 'quote' and len(a) == 3:
        with open(a[2]) as f:
            print(json.dumps(quote(a[1], json.load(f)), indent=1))
    elif a[0] == 'upload' and len(a) == 2:
        print(upload(a[1]))
    else:
        print(__doc__)
        sys.exit(1)
