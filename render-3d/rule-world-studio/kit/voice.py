"""voice.py: Free local narration + faster-whisper word timing for rule-world-studio.

Supports:
  1. Existing user recording (STORY/voice.wav) -> aligns exact word timestamps with faster-whisper.
  2. Free local TTS (kokoro / kokoro_onnx / piper) -> synthesizes voice.wav then aligns words.json.
Never requires ElevenLabs or any paid API key.
"""
import argparse
import json
import os
import re
import sys

KIT = os.path.dirname(os.path.abspath(__file__))


def extract_script_text(script_md_path):
    txt = open(script_md_path, encoding="utf-8").read()
    m = re.search(r"```text\s*(.*?)```", txt, re.S)
    if m:
        return m.group(1).strip()
    return txt.strip()


def align_whisper(audio_path, out_words_json, model_size="small.en"):
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio_path, word_timestamps=True)
    words = []
    for seg in segs:
        for w in seg.words or []:
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    with open(out_words_json, "w", encoding="utf-8") as fh:
        json.dump(words, fh, indent=1)
    print(f"Aligned {len(words)} words -> {out_words_json}")
    return words


def synthesize_kokoro(text, out_wav, voice="am_liam", speed=1.12):
    import soundfile as sf
    import numpy as np
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="a")
    chunks = []
    for _, _, audio in pipe(text, voice=voice, speed=speed):
        chunks.append(audio)
    if not chunks:
        sys.exit("Kokoro produced no audio chunks.")
    wav = np.concatenate(chunks)
    sf.write(out_wav, wav, 24000)
    print(f"Synthesized {len(wav)/24000:.2f} s -> {out_wav}")


def main():
    ap = argparse.ArgumentParser(description="Generate local free TTS or align existing voice.wav.")
    ap.add_argument("story", help="Story folder containing script.md (and optional voice.wav)")
    ap.add_argument("--voice", default="am_liam", help="Kokoro voice id (default am_liam)")
    ap.add_argument("--speed", type=float, default=1.12)
    args = ap.parse_args()

    story_dir = os.path.abspath(args.story)
    voice_wav = os.path.join(story_dir, "voice.wav")
    words_json = os.path.join(story_dir, "words.json")
    script_md = os.path.join(story_dir, "script.md")

    if not os.path.exists(voice_wav):
        if not os.path.exists(script_md):
            sys.exit(f"Missing {voice_wav} and {script_md}")
        text = extract_script_text(script_md)
        try:
            synthesize_kokoro(text, voice_wav, voice=args.voice, speed=args.speed)
        except Exception as e:
            sys.exit(
                f"Local TTS unavailable ({e}). Record script.md on your phone, save as {voice_wav}, and re-run."
            )

    if not os.path.exists(words_json):
        align_whisper(voice_wav, words_json)
    else:
        print(f"Using existing {words_json}")


if __name__ == "__main__":
    main()
