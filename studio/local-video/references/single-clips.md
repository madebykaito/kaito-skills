# Single clips (outside a project)

These commands came first and still work. They write into `--out-dir` with a sidecar `<name>.json` and print `video=<path>`.

```bash
S=<skill folder>/scripts/local_video.py
python3 $S i2v --image still.png --prompt "steam rises from the cup, slow push in" --license-ok --out-dir out
python3 $S t2v --prompt "a tea garden at dawn, mist, handheld" --aspect 9:16 --license-ok --out-dir out
python3 $S upscale --video out/clip.mp4 --mult 2 --out-dir out
python3 $S kenburns --image still.png --duration 4 --move push_in --out-dir out
python3 $S kenburns --shots shots.json --parts parts.json --out-dir out
```

- `i2v` and `t2v` run MiniMax H3 through ComfyUI and need `--license-ok`. Options: `--seconds 5`, `--megapixels 0.4` (about 480x864 in portrait), `--steps` (8; fewer than 6 is refused), `--lora`, `--lora-strength`, `--seed`, `--name`, `--dry-run`, `--start` (opens Comfy Desktop), `--url` or `COMFY_URL`, `--need-gb`.
- `i2v --engine ltx` runs the older LTX-Video 0.9.5 ComfyUI workflow (`workflows/ltx_i2v.json`, checkpoint `ltx-video-2b-v0.9.5.safetensors` or `--ltx-checkpoint`, plus `text_encoders/t5xxl_fp16.safetensors`). It has not been run on the author's Mac. For LTX use the `ltx-mlx` backend of `takes` instead.
- `upscale --video` runs SeedVR2 7B (`--model 3b` for the lighter one), `--chunk` 4n+1 frames, `--color lab|wavelet|adain|none`.
- Ken Burns moves: `push_in`, `pull_out`, `pan_left`, `pan_right`, `tilt_up`, `tilt_down`, `drift`. Size defaults to 1080x1920 at 24 fps. `shots.json` here is a plain list of `{"image": "a.png", "move": "pan_left", "duration": 3}`; a shot can take `"line": N` and `"share": 0.5` with `--parts`, a JSON list (or `{"parts": [...]}`) of seconds or of objects with `duration`, `seconds`, or `start` and `end`.
- `python3 scripts/comfy.py probe`, `free` and `run <template> --param k=v` talk to ComfyUI directly. The `music` skill uses the same client.
