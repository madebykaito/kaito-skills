#!/usr/bin/env python3
"""check_takes.py: checks every raw take against the rules, ranks the takes of each clip, writes a contact sheet per take.

usage: python3 check_takes.py <project> [--face-model face_landmarker.task] [--write-picks]
       (without --face-model it uses a .task file in the project folder or in the skill folder)

Needs raw/<take>.mp4 and tr/<take>.json (scribe.py). Writes qa/check.json, qa/<take>_sheet.jpg (2 frames per second),
and with --write-picks <project>/picks.json (the best take of each clip; read it and the sheets before you build).

REJECT a take when:
  - a word is missing, added or wrong vs the clip line (numerals vs words are fine; check US/UK spelling by eye)
  - an audio event ([sighs], [laughs], [gasps]...) sits inside the speech
  - the last word ends after 9.9 s (cut off)
  - a sentence end sits more than +1 st above its own phrase (sounds like a question)      [needs praat-parselmouth]
  - the head tilts more than 15 deg, or more than 0.5 s past 8 deg, during the speech     [needs mediapipe + the model]
  - clip 1 only: head tilt over 8 deg or eyes wide over 0.35 in the first 1.2 s          [needs mediapipe + the model]
RANK the rest: sentence ends at or under -1 st first, then less tilt, then lower sentence ends.
The face model is free: https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"""
import difflib, glob, json, os, subprocess, sys
os.environ.setdefault('GLOG_minloglevel', '2'); os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')  # quiet MediaPipe

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from prompts import norm  # noqa: E402


def head(video, a, b, model):
    """head roll (eye-line angle vs its median in the speech), face size change, eyes wide, using MediaPipe"""
    import cv2, numpy as np, mediapipe as mp
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    fl = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpp.BaseOptions(model_asset_path=model), num_faces=1, output_face_blendshapes=True))
    cap = cv2.VideoCapture(video); fps = cap.get(cv2.CAP_PROP_FPS) or 24; i = 0; T, RO, SZ, WIDE = [], [], [], []
    while True:
        ok, fr = cap.read()
        if not ok: break
        t = i / fps; i += 1
        r = fl.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
        if not r.face_landmarks: continue
        L = r.face_landmarks[0]; h, w = fr.shape[:2]; p, q = L[33], L[263]
        bs = {c.category_name: c.score for c in r.face_blendshapes[0]}
        T.append(t); RO.append(float(np.degrees(np.arctan2((q.y - p.y) * h, (q.x - p.x) * w)))); SZ.append(abs(L[10].y - L[152].y))
        WIDE.append((bs['eyeWideLeft'] + bs['eyeWideRight']) / 2)
    if len(T) < 10:
        return {'face_frames': len(T)}
    T, RO, SZ, WIDE = map(np.array, (T, RO, SZ, WIDE)); m = (T >= a) & (T <= b)
    dev = np.abs(RO - np.median(RO[m])); dt = 1 / fps
    return dict(tilt_max=round(float(dev[m].max()), 1), tilt_over8_s=round(float((dev[m] > 8).sum() * dt), 2),
                size_change_max=round(float(np.abs(SZ[m] / SZ[0] - 1).max()), 3),
                first_1s_tilt=round(float(dev[T < 1.2].max()), 1), first_1s_wide=round(float(WIDE[T < 1.2].max()), 2))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); sys.exit(0)
    d = os.path.abspath(a[0]); os.makedirs(f'{d}/qa', exist_ok=True)
    model = a[a.index('--face-model') + 1] if '--face-model' in a else next(iter(glob.glob(f'{d}/*.task') + glob.glob(f'{HERE}/../../*.task')), None)
    try:
        import endpitch as EP
    except Exception:
        EP = None
    if EP is not None:
        try:
            import parselmouth  # noqa: F401
        except ImportError:
            EP = None
    if EP is None: print('note: praat-parselmouth not installed, sentence ends not checked')
    if not model: print('note: no face model given, head tilt not checked (see --help)')
    C = json.load(open(f'{d}/clips.json')); R = {}; picks = []
    for ci, c in enumerate(C):
        rows = {}
        for v in sorted(glob.glob(f"{d}/raw/{c['id']}_t*.mp4")):
            tag = os.path.basename(v)[:-4]; trp = f'{d}/tr/{tag}.json'
            if not os.path.exists(trp):
                print(tag, 'no transcript, run scribe.py first'); continue
            j = json.load(open(trp)); W = [w for w in j['words'] if w['type'] == 'word']
            if not W:
                rows[tag] = dict(reject=['no speech found']); continue
            rej, r = [], dict(first_word=round(W[0]['start'], 2), last_word_end=round(W[-1]['end'], 2), said=' '.join(w['text'] for w in W))
            diff = [x for x in difflib.ndiff(norm(c['line']), norm(r['said'])) if x[0] in '+-']
            if diff: rej.append('words ' + ' '.join(diff))
            ev = [(w['text'], round(w['start'], 2)) for w in j['words'] if w['type'] == 'audio_event' and W[0]['start'] - 0.05 < w['start'] < W[-1]['end'] - 0.02]
            if ev: rej.append(f'audio event inside the speech {ev}')
            if W[-1]['end'] > 9.9: rej.append(f"last word ends at {W[-1]['end']:.2f} s (cut off)")
            if EP:
                E, _ = EP.ends(v, [dict(text=w['text'], start=w['start'], end=w['end']) for w in W])
                runs_on = c['line'].rstrip()[-1:] == ','  # the sentence goes on in the next clip
                se = [e for e in E if e['kind'] in ('sentence', 'question', 'last') and not (e['kind'] == 'last' and runs_on)]
                vals = [e['end_vs_phrase_st'] for e in se if e.get('end_vs_phrase_st') is not None]
                r['sentence_ends_st'] = [(e['word'], e['end_vs_phrase_st']) for e in se]
                r['ends_mean_st'] = round(sum(vals) / len(vals), 2) if vals else None
                up = [(e['word'], e['end_vs_phrase_st']) for e in se if (e.get('end_vs_phrase_st') or -9) > 1.0]
                if up: rej.append(f'sentence end goes up like a question {up}')
            if model:
                h = head(v, W[0]['start'] - 0.1, W[-1]['end'] + 0.1, model); r.update(h)
                if h.get('tilt_max', 0) > 15: rej.append(f"head tilt {h['tilt_max']} deg")
                if h.get('tilt_over8_s', 0) > 0.5: rej.append(f"{h['tilt_over8_s']} s past 8 deg")
                if ci == 0 and h.get('first_1s_tilt', 0) > 8: rej.append(f"tilt {h['first_1s_tilt']} deg in the first 1.2 s of the hook")
                if ci == 0 and h.get('first_1s_wide', 0) > 0.35: rej.append(f"eyes wide {h['first_1s_wide']} in the first 1.2 s of the hook")
            r['reject'] = rej; rows[tag] = r
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-vf', 'fps=2,scale=180:320,tile=10x2', '-frames:v', '1', f'{d}/qa/{tag}_sheet.jpg'])

        def score(k):
            r = rows[k]; e = r.get('ends_mean_st')
            return (bool(r['reject']), 0 if (e is None or e <= -1) else 1, r.get('tilt_max', 0) / 10 + r.get('tilt_over8_s', 0) + (e or 0) / 2)
        order = sorted(rows, key=score)
        for k in order:
            r = rows[k]; R[k] = r
            print(k, 'REJECT: ' + '; '.join(r['reject']) if r['reject'] else 'ok',
                  '| ends', r.get('ends_mean_st'), 'st | tilt max', r.get('tilt_max'), 'over 8 deg', r.get('tilt_over8_s'), 's | last word', r.get('last_word_end'), 's')
        if order:
            picks.append(order[0])
            if rows[order[0]]['reject']: print(f"  {c['id']}: every take was rejected, re-roll it (gen.py {c['id']}_t3)")
    json.dump(R, open(f'{d}/qa/check.json', 'w'), indent=1)
    if '--write-picks' in a:
        json.dump(picks, open(f'{d}/picks.json', 'w'), indent=1); print('picks.json', picks)


if __name__ == '__main__':
    main()
