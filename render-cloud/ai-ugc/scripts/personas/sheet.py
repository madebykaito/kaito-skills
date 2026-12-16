#!/usr/bin/env python3
"""sheet.py: a character sheet (six views on gray) of a persona, so the same face holds in every later image and video.

usage: python3 sheet.py <persona.jpg> <out.png> [--prompt prompts/character-sheet.txt] [--quote]

Model gpt-image-2 on VidLab, about $0.03 (prices seen Dec 2026). Attach the sheet as the reference for every later image
(start frames, profile pictures) and for image-to-video models, together with the shot itself.
Then: look at it at full size. Re-roll if the face changes between views, a view is missing, or text appears."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    import vidlab
    pf = a[a.index('--prompt') + 1] if '--prompt' in a else os.path.join(HERE, '..', '..', 'prompts', 'character-sheet.txt')
    inp = {'prompt': open(pf).read().strip(), 'images': [vidlab.upload(a[0])], 'aspect_ratio': '3:2', 'resolution': '2k'}
    if '--quote' in a:
        q = vidlab.quote('gpt-image-2', inp); print({k: q.get(k) for k in ('quoted_usd', 'estimated_seconds', 'warnings')}); return
    _, g = vidlab.run('gpt-image-2', inp, a[1], max_cost=0.08)
    print(a[1], vidlab.cost(g))


if __name__ == '__main__':
    main()
