#!/usr/bin/env python3
"""json_method.py: a persona from a look JSON (the JSON method, prompts/persona-json-method.txt).

usage: python3 json_method.py A <look.json> <out.png> [--man] [--quote]
       python3 json_method.py B <look.json> <out.png> --ref A_pick.png --lock "the dimple on her left cheek, small gold studs" [--man]

A = the identity image: text only, the person is invented in the JSON's "subject".
B = the same person somewhere else: attaches your picked A image as the face reference; the JSON gives only the scene,
    camera, light, colour, outfit and pose (its "subject" says "The person from the attached reference image...").
Model nano-banana-pro on VidLab, 9:16, 2k, about $0.04 per image (prices seen Dec 2026)."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))

COMMON = ("It must look like a real unedited phone front-camera selfie, with the exact colour cast and palette in the JSON: "
          "slightly soft like a phone front camera, not sharp like a DSLR (sensor noise, imperfect focus). "
          "A naturally good-looking real person photographed on their own phone, rested and faintly friendly, not a model shoot and not an ID photo: "
          "healthy bare skin, no blush, no lip gloss, no eyeliner; only the marks named, no added blemishes. "
          "No readable text, letters or signage anywhere. No text or captions anywhere. ")


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ('A', 'B'):
        print(__doc__); sys.exit(0)
    import vidlab
    which, look, out = a[:3]; who = 'man' if '--man' in a else 'woman'
    j = open(look).read()
    if which == 'A':
        prompt = (f"Using this JSON as the full specification, generate one phone front-camera selfie of the invented {who} described in 'subject'. "
                  "There is no reference image: build the face from the description and keep every listed mark and hair detail and add no others. "
                  "Scene, camera, lighting and colour grading come from the JSON. " + COMMON +
                  "Face clearly visible and evenly readable, eyes on the lens, mouth closed, nothing covering the face, no hands in frame.\n\n" + j)
        inp = {'prompt': prompt, 'aspect_ratio': '9:16', 'resolution': '2k', 'n': 1}
    else:
        if '--ref' not in a: raise SystemExit('B needs --ref <your picked A image>')
        lock = a[a.index('--lock') + 1] if '--lock' in a else 'the marks and hair of the person in the attached image'
        ref = vidlab.small_jpg(a[a.index('--ref') + 1], out[:-4] + '_ref.jpg', 1536, 95)
        prompt = (f"Using this JSON as the reference for scene, lighting, colour grading, outfit and pose, generate a new phone selfie of the {who} in the attached image. "
                  f"It must be recognisably the same person: keep the exact face shape, eyes, brows, nose, lips, jaw, skin tone, age and hair, and these marks: {lock}. "
                  "Take ONLY the identity from the attached image, not its room, light, colour, outfit or framing. " + COMMON +
                  "Mouth closed, eyes on the lens, hands anatomically correct with five fingers, nothing covering the mouth or eyes.\n\n" + j)
        inp = {'prompt': prompt, 'images': [vidlab.upload(ref) if '--quote' not in a else 'https://example.com/ref.jpg'], 'aspect_ratio': '9:16', 'resolution': '2k', 'n': 1}
    if '--quote' in a:
        q = vidlab.quote('nano-banana-pro', inp); print({k: q.get(k) for k in ('quoted_usd', 'estimated_seconds', 'warnings')}); return
    _, g = vidlab.run('nano-banana-pro', inp, out, max_cost=0.10)
    print(out, '$', vidlab.cost(g))


if __name__ == '__main__':
    main()
