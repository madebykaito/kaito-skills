#!/usr/bin/env python3
"""scribe.py: word timestamps + audio events (ElevenLabs Scribe) for takes or any audio/video file.

usage: python3 scribe.py <project>                         every raw/*.mp4 without a transcript -> tr/<take>.json
       python3 scribe.py <file> [<file> ...] --out <dir>   -> <dir>/<name>.json
       add --force to redo existing transcripts"""
import concurrent.futures as cf, glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import elevenlabs as EL  # noqa: E402


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    force = '--force' in a
    if len(a) >= 1 and os.path.isdir(a[0]) and '--out' not in a:
        d = os.path.abspath(a[0]); out = f'{d}/tr'
        files = sorted(glob.glob(f'{d}/raw/*.mp4'))
    else:
        out = a[a.index('--out') + 1] if '--out' in a else 'tr'
        files = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] != '--out')]
    os.makedirs(out, exist_ok=True)
    job = lambda f: EL.scribe(f, os.path.join(out, os.path.splitext(os.path.basename(f))[0] + '.json'), force)
    with cf.ThreadPoolExecutor(2) as ex:  # most plans allow 2 to 4 requests at a time
        for o in ex.map(job, files): print(o)


if __name__ == '__main__':
    main()
