#!/usr/bin/env python3
"""ElevenLabs helpers: Audio Isolation, speech-to-speech (voice changer), Scribe word timestamps.

usage:  python3 elevenlabs.py isolate <in.wav> <out.mp3>
        python3 elevenlabs.py sts <in.wav> <out.mp3> --voice <voice_id> [--keep-noise]
        python3 elevenlabs.py scribe <audio_or_video> <out.json>

The key comes from the ELEVENLABS_API_KEY environment variable. It is never printed.
Speech-to-speech keeps the timing of the input, so lips cut from the same clip stay in sync."""
import json, os, subprocess, sys, time, uuid, urllib.request, urllib.error

API = 'https://api.elevenlabs.io/v1'
STS_MODEL = 'eleven_multilingual_sts_v2'
# The settings that kept the most expression (measured): stability 0, similarity 0.75, style 1.0, speaker boost on.
# Expression comes from the source clip, not from these settings: they moved the pitch range by about 1 semitone at most.
STS_SETTINGS = {'stability': 0.0, 'similarity_boost': 0.75, 'style': 1.0, 'use_speaker_boost': True}


def _key():
    k = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not k:
        raise SystemExit('Set ELEVENLABS_API_KEY first (export ELEVENLABS_API_KEY=...).')
    return k


def _multipart(fields, files):
    b = uuid.uuid4().hex
    out = b''
    for name, val in fields.items():
        out += f'--{b}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode()
    for name, path in files.items():
        with open(path, 'rb') as f:
            data = f.read()
        out += (f'--{b}\r\nContent-Disposition: form-data; name="{name}"; filename="{os.path.basename(path)}"\r\n'
                f'Content-Type: application/octet-stream\r\n\r\n').encode() + data + b'\r\n'
    return out + f'--{b}--\r\n'.encode(), f'multipart/form-data; boundary={b}'


def _post(path, fields, files, tries=6, timeout=300):
    body, ctype = _multipart(fields, files)
    err = ''
    for attempt in range(tries):
        r = urllib.request.Request(f'{API}{path}', data=body, headers={'xi-api-key': _key(), 'Content-Type': ctype}, method='POST')
        try:
            return urllib.request.urlopen(r, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            err = f'{e.code} {e.read()[:200]!r}'
            if e.code in (400, 401, 403, 404, 422):
                break  # a real error, not a busy server
        except (TimeoutError, OSError) as e:
            err = str(e)
        print('ElevenLabs retry', attempt + 1, err[:120], flush=True)
        time.sleep(4 + 4 * attempt)  # plans allow only a few requests at a time
    raise SystemExit(f'ElevenLabs failed: {err}')


def to_mp3(src, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', '44100', '-b:a', '192k', out], check=True)
    return out


def isolate(in_path, out):
    """Audio Isolation: removes room sound and noise. Only use it on takes that have room sound (see voice.py)."""
    if not os.path.exists(out):
        with open(out, 'wb') as f:
            f.write(_post('/audio-isolation', {}, {'audio': in_path}))
    return out


def sts(in_path, out, voice, settings=None, denoise=True):
    """Speech-to-speech into `voice`. denoise=True when the input was NOT isolated first."""
    if not os.path.exists(out):
        fields = {'model_id': STS_MODEL, 'remove_background_noise': 'true' if denoise else 'false',
                  'voice_settings': json.dumps(settings or STS_SETTINGS)}
        with open(out, 'wb') as f:
            f.write(_post(f'/speech-to-speech/{voice}?output_format=mp3_44100_192', fields, {'audio': in_path}))
    return out


def scribe(path, out_json, force=False):
    """Scribe speech-to-text with word timestamps and audio events ([sighs], [laughs]...). Writes and returns out_json."""
    if os.path.exists(out_json) and not force:
        return out_json
    os.makedirs(os.path.dirname(os.path.abspath(out_json)), exist_ok=True)
    mp3 = out_json[:-5] + '.mp3'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vn', '-ac', '1', '-ar', '44100', '-b:a', '128k', mp3], check=True)
    j = json.loads(_post('/speech-to-text', {'model_id': 'scribe_v1', 'timestamps_granularity': 'word', 'language_code': 'en',
                                             'tag_audio_events': 'true', 'diarize': 'false'}, {'file': mp3}))
    if 'words' not in j:
        raise SystemExit(f'Scribe failed for {path}: {str(j)[:200]}')
    with open(out_json, 'w') as f:
        json.dump(j, f)
    return out_json


def words(tr_json):
    """Only the spoken words of a Scribe file: [{text, start, end}]."""
    with open(tr_json) as f:
        return [w for w in json.load(f)['words'] if w['type'] == 'word']


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'isolate':
        print(isolate(a[1], a[2]))
    elif len(a) >= 3 and a[0] == 'sts' and '--voice' in a:
        print(sts(a[1], a[2], a[a.index('--voice') + 1], denoise='--keep-noise' not in a))
    elif len(a) >= 3 and a[0] == 'scribe':
        print(scribe(a[1], a[2]))
    else:
        print(__doc__)
        sys.exit(0 if a[:1] in ([], ['-h'], ['--help']) else 1)
