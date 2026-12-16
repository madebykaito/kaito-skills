#!/usr/bin/env python3
"""gen.py: VidLab 1.5 talking takes (model vidlab-video-flash), start frame + prompt -> raw/<clip>_t<N>.mp4

usage: python3 gen.py <project> --quote                 price + time for one take, spends nothing
       python3 gen.py <project> [--takes 2] [--min-balance 5]   every missing take of every clip in clips.json
       python3 gen.py <project> c3_t3 c5_t3             only these takes (re-rolls)

Needs <project>/start.jpg (720x1280 start frame) and prompt_<clip>.txt (prompts.py). A take may also have its own
prompt_<clip>_t<N>.txt. About $0.40 per 10 s take (720x1280, 24 fps, with its own audio; prices seen Dec 2026).
VidLab allows about 20 starts per 10 s: takes start 0.8 s apart and 429s are retried (not charged)."""
import concurrent.futures as cf, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import vidlab  # noqa: E402

MODEL, MAX_COST = 'vidlab-video-flash', 0.45


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    d = os.path.abspath(a[0]); os.makedirs(f'{d}/raw', exist_ok=True)
    takes = int(a[a.index('--takes') + 1]) if '--takes' in a else 2
    floor = float(a[a.index('--min-balance') + 1]) if '--min-balance' in a else 5.0
    opts = {'--takes', '--min-balance'}
    named = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and a[i - 1] not in opts]
    clips = [c['id'] for c in json.load(open(f'{d}/clips.json'))]
    want = named or [f'{c}_t{t}' for c in clips for t in range(1, takes + 1) if not os.path.exists(f'{d}/raw/{c}_t{t}.mp4')]
    if not want:
        print('nothing to make: every take is on disk'); return

    def prompt(job):
        own = f'{d}/prompt_{job}.txt'
        return open(own if os.path.exists(own) else f"{d}/prompt_{job.split('_')[0]}.txt").read().strip()

    if not os.path.exists(f'{d}/url.txt'):
        if '--quote' in a:
            url = 'https://example.com/start.jpg'  # a quote does not need the real upload
        else:
            url = vidlab.upload(f'{d}/start.jpg'); open(f'{d}/url.txt', 'w').write(url)
    else:
        url = open(f'{d}/url.txt').read().strip()
    inp = lambda job: {'prompt': prompt(job), 'accent': 'American', 'aspect_ratio': '9:16', 'images': [url]}

    if '--quote' in a:
        q = vidlab.quote(MODEL, inp(want[0]))
        print({k: q.get(k) for k in ('quoted_usd', 'estimated_seconds', 'warnings')}, '| takes to make:', len(want)); return

    bal = vidlab.balance(); need = len(want) * 0.40
    print(f'balance ${bal}, {len(want)} takes need about ${need:.2f}', flush=True)
    if bal - need < floor:
        raise SystemExit(f'not enough balance (keeps ${floor} spare; change with --min-balance)')

    def one(job):
        for attempt in range(8):
            try:
                g = vidlab.submit(MODEL, inp(job), MAX_COST)
                open(f'{d}/raw/{job}.id', 'w').write(g['id']); print(job, 'submitted', g['id'], flush=True)
                g = vidlab.wait(g['id'])
                if g['status'] != 'succeeded':
                    print(job, 'FAILED', g.get('error'), flush=True); continue
                vidlab.download(g['id'], f'{d}/raw/{job}.mp4'); json.dump(g, open(f'{d}/raw/{job}.json', 'w'), indent=1)
                print(job, 'ok', vidlab.cost(g), flush=True); return
            except Exception as e:
                print(job, 'error', str(e)[:160], flush=True); time.sleep(3 + 3 * attempt)

    with cf.ThreadPoolExecutor(10) as ex:
        fs = []
        for j in want:
            fs.append(ex.submit(one, j)); time.sleep(0.8)
        for f in fs: f.result()
    print('balance now $', vidlab.balance())


if __name__ == '__main__':
    main()
