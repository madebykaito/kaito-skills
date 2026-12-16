#!/usr/bin/env python3
"""The dialogue: one ElevenLabs take per line, each in its character's voice, trimmed tight. Writes vo/<shot>.mp3 + vo/lines.json.

  python3 voice.py runs/x/plan.json [--only s04,s06] [--model eleven_v3]
  python3 voice.py runs/x/plan.json --silent        # no voices: the lines stay as subtitles only (no key needed)

plan["voices"] maps a character to {"voice": "<ElevenLabs voice id>", "tags": "[softly]"}; tags go in front of every line
of that character (eleven_v3 reads them as acting notes and does not say them). A line can add its own: "line": {"tags": "[whispers]"}.
Key: ELEVENLABS_API_KEY (elevenlabs.io, Profile, API keys). The free plan covers it: a film's dialogue is 100-300 characters.
The originals put the line on a LISTENER's face, a hand or a wide shot, never on a talking mouth: our clips have no lip sync.
"""
import argparse, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request


def key():
    k = os.environ.get('ELEVENLABS_API_KEY')
    if not k:
        sys.exit('Set ELEVENLABS_API_KEY first, or run with --silent for subtitles only.')
    return k


def tts(text, voice, model, out):
    body = {'text': text, 'model_id': model}
    if model == 'eleven_v3':
        body['voice_settings'] = {'stability': 0.5}   # v3 takes 0.0 (creative), 0.5 (natural) or 1.0 (robust)
    else:
        body['voice_settings'] = {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.35}
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128',
                                 data=json.dumps(body).encode(), headers={'xi-api-key': key(), 'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            open(out, 'wb').write(urllib.request.urlopen(req, timeout=120).read())
            return
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(4); continue
            sys.exit(f'ElevenLabs {e.code}: {e.read()[:300].decode(errors="ignore")}')


def trim(src, dst):
    """cut the silence before and after the line, keep a 60 ms tail"""
    af = ('silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,'
          'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', af, '-ar', '44100', '-ac', '1', dst], check=True)
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dst],
                                capture_output=True, text=True).stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('--only')
    ap.add_argument('--model', default='eleven_v3')
    ap.add_argument('--silent', action='store_true')
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    run = os.path.dirname(os.path.abspath(a.plan))
    vo = os.path.join(run, 'vo')
    os.makedirs(vo, exist_ok=True)
    lf = os.path.join(vo, 'lines.json')
    lines = json.load(open(lf)) if os.path.exists(lf) else {}
    tmp = tempfile.mkdtemp()
    for s in plan['shots']:
        ln = s.get('line')
        if not ln or (a.only and s['id'] not in a.only.split(',')):
            continue
        if a.silent:
            lines[s['id']] = {'who': ln['who'], 'text': ln['text'], 'file': None, 'dur': round(0.32 * len(ln['text'].split()) + 0.6, 2)}
            continue
        v = plan['voices'][ln['who']]
        tags = (v.get('tags', '') + ' ' + ln.get('tags', '')).strip() if a.model == 'eleven_v3' else ''
        raw = os.path.join(tmp, s['id'] + '.mp3')
        tts((tags + ' ' + ln['text']).strip(), v['voice'], a.model, raw)
        out = os.path.join(vo, s['id'] + '.wav')
        d = trim(raw, out)
        lines[s['id']] = {'who': ln['who'], 'text': ln['text'], 'file': f'vo/{s["id"]}.wav', 'dur': round(d, 3)}
        print(f'{s["id"]} {ln["who"]:<11} {d:4.2f} s  "{ln["text"]}"')
    json.dump(lines, open(lf, 'w'), indent=1)
    print(f'-> {lf}  ({sum(len(x["text"]) for x in lines.values())} characters)')


if __name__ == '__main__':
    main()
