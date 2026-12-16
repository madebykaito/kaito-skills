#!/usr/bin/env python3
"""paragraph.py: a persona from one paragraph of words (the paragraph method, prompts/persona-paragraph.txt).

usage: python3 paragraph.py <prompt.txt> <out.png> [--n 2] [--ref same_person.jpg] [--quote]

Model ugc-image-1 on VidLab, 9:16, 4K, about $0.09 and 4 minutes per image (prices seen Dec 2026). Prompt max 2,000 characters.
--ref attaches an image of the same person for a second shot of them. --n makes several rolls (out_1.png, out_2.png...).
Then: look at every image at full size (text, hands, plastic skin, skin tone even), pick one, and for a talking video shrink it
to the 720x1280 start frame:  python3 -c "from PIL import Image; Image.open('pick.png').convert('RGB').resize((720,1280)).save('start.jpg', quality=92)\""""
import concurrent.futures as cf, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    import vidlab
    prompt = open(a[0]).read().strip(); out = a[1]
    if len(prompt) > 2000:
        raise SystemExit(f'prompt is {len(prompt)} characters, ugc-image-1 takes 2,000 at most')
    n = int(a[a.index('--n') + 1]) if '--n' in a else 1
    inp = {'prompt': prompt, 'aspect_ratio': '9:16'}
    if '--ref' in a:
        inp['images'] = [vidlab.upload(a[a.index('--ref') + 1])]
    if '--quote' in a:
        q = vidlab.quote('ugc-image-1', inp); print({k: q.get(k) for k in ('quoted_usd', 'estimated_seconds', 'warnings')}, 'x', n); return
    outs = [out] if n == 1 else [f'{out[:-4]}_{i}.png' for i in range(1, n + 1)]

    def go(o):
        try:
            _, g = vidlab.run('ugc-image-1', inp, o, max_cost=0.12); return o, vidlab.cost(g)
        except Exception as e:
            return o, 'ERR ' + str(e)[:160]
    with cf.ThreadPoolExecutor(4) as ex:
        for r in ex.map(go, outs): print(*r)


if __name__ == '__main__':
    main()
