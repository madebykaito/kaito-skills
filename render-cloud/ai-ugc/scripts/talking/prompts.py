#!/usr/bin/env python3
"""prompts.py: clips.json + the direction template -> prompt_<clip>.txt (one VidLab 1.5 prompt per clip).

usage: python3 prompts.py <project> [--template <file>]

<project>/clips.json = [{"id": "c1", "line": "...", "tone": "like ...", "ends": "\"bed\" and \"now\"",
                         "beats": "...", "small": "...", "round": "..."}, ...]
Slots in the template: {TONE} {ENDS} {BEATS} {SMALL} {ROUND} {LINE} (see references/talking-video.md, section 4).

Stops on: a prompt over VidLab's 2,000 characters, a positive "tilt"/"lean", any smile line (all measured to cause head tilts).
Warns on: a line under 22 or over 38 words, call-to-action words (they set off the AI head tilt), a book or Bible in the prompt
(VidLab adds one to the frame). If <project>/script.txt exists, it checks the clip lines word for word against it."""
import json, os, re, sys, difflib

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_T = os.path.join(HERE, '..', '..', 'prompts', 'talking-direction.txt')
CTA = ['like and share', 'hit like', 'algorithm', 'lock in', 'here we go', 'link in bio', 'comment below', 'smash', 'subscribe']
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def num_words(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' ' + num_words(n % 100))
    return str(n)


def norm(s):
    """lowercase words, numerals spelled out, punctuation dropped: so '3 books' == 'three books'"""
    s = s.lower().replace('’', "'")
    s = re.sub(r'\b\d{1,3}\b', lambda m: num_words(m.group(0)), s)
    toks, out, i = re.sub(r"[^a-z0-9' ]", ' ', s).split(), [], 0
    while i < len(toks):  # letters spelled for the voice ("U G C") == the word ("UGC"): merge runs of 2+ single letters
        j = i
        while j < len(toks) and len(toks[j]) == 1 and toks[j].isalpha(): j += 1
        if j - i >= 2: out.append(''.join(toks[i:j])); i = j
        else: out.append(toks[i]); i += 1
    return out


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    d = os.path.abspath(sys.argv[1])
    tpath = sys.argv[sys.argv.index('--template') + 1] if '--template' in sys.argv else DEFAULT_T
    T = open(tpath).read().strip()
    C = json.load(open(os.path.join(d, 'clips.json')))
    bad = False
    for c in C:
        p = T
        for k in ('TONE', 'ENDS', 'BEATS', 'SMALL', 'ROUND', 'LINE'):
            p = p.replace('{' + k + '}', str(c.get(k.lower(), '')).strip())
        problems, notes = [], []
        if re.search(r'\{[A-Z]+\}', p): problems.append('a slot is still empty')
        low = p.lower().replace('no tilting or leaning', '')
        if re.search(r'\btilt|\blean(s|ed|ing)?\b', low): problems.append('positive tilt/lean (comes out about 3x too big)')
        if re.search(r'\bsmil', low.replace('no smiling', '')): problems.append('a smile line (brings a head tilt on that word)')
        if len(p) > 2000: problems.append(f'{len(p)} characters, VidLab max is 2,000 (trim BEATS first)')
        n = len(c['line'].split())
        if not 22 <= n <= 38: notes.append(f'{n} words in the line (keep 22 to 38 per 10 s clip)')
        for w in CTA:
            if w in c['line'].lower(): notes.append(f'call-to-action words "{w}" (set off the AI head tilt; cut them)')
        if re.search(r'\b(bible|book)\b', low): notes.append('mentions a book or Bible: VidLab may ADD one to the frame')
        with open(os.path.join(d, f"prompt_{c['id']}.txt"), 'w') as f:
            f.write(p)
        print(f"{c['id']}: {len(p)} chars, {n} words" + ''.join(f'\n   STOP: {x}' for x in problems) + ''.join(f'\n   note: {x}' for x in notes))
        bad |= bool(problems)
    sp = os.path.join(d, 'script.txt')
    if os.path.exists(sp):
        diff = [x for x in difflib.ndiff(norm(open(sp).read()), norm(' '.join(c['line'] for c in C))) if x[0] in '+-']
        print('word check vs script.txt:', 'IDENTICAL' if not diff else ' '.join(diff))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
