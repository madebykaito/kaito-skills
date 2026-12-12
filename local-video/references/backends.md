# Backends

Each backend is an external program. The skill finds it through an environment variable, checks it with `doctor`, and builds its argument list in `scripts/lv_backends.py`. `takes --dry-run` prints the exact call without running it.

Every flag below was read from the upstream source on 12 Dec 2026, at the commit named. When upstream changes a flag, the call breaks loudly (the engine exits non-zero and the error is shown); fix the argument list in `lv_backends.py`.

## ltx-mlx: LTX-2 on MLX

- Upstream: `dgrauet/ltx-2-mlx`, MIT code. Verified in `packages/ltx-pipelines-mlx/src/ltx_pipelines_mlx/cli.py` at commit `fb838fb` (3 Dec 2026). The console script is `ltx-2-mlx`.
- Install: `git clone https://github.com/dgrauet/ltx-2-mlx && cd ltx-2-mlx && uv sync --all-extras`. Point `LTX_MLX_BIN` at `.venv/bin/ltx-2-mlx`.
- Model: `LTX_MLX_MODEL`, default `dgrauet/ltx-2.3-mlx-q8` (about 26 GB, upstream asks 32 GB+ of RAM). The repo itself is 87.5 GB because it holds every variant. For `distilled` takes and lip sync, download only `transformer-distilled.safetensors`, `connector`, `vae_encoder`, `vae_decoder`, `audio_vae`, `vocoder`, `spatial_upscaler_x2_v1_1` (with its config) and the four small JSON files into one folder (about 30 GB) and point `LTX_MLX_MODEL` at it. The text encoder, `mlx-community/gemma-3-12b-it-4bit` (8.1 GB), comes from the Hugging Face cache. A real lip sync take from this pack on the 48 GB M5 Max: a 2.4 s shot in 46 s, 29.9 GB peak. Other packs: `-q4` (12 GB), bf16 (42 GB, needs `--low-ram` under 64 GB), and the LTX-2.5 packs (`dgrauet/ltx-2.5-mlx-q8`, 75 GB download).
- Pipeline: `LTX_MLX_MODE` or `--ltx-mode`: `distilled` (default, fastest), `two-stage` (upstream's production default), `two-stages-hq`, `one-stage`. Upstream labels pipelines Stable, Beta or Experimental; `a2v` is Beta, `a2v --distilled` is Experimental.
- `LTX_MLX_LOW_RAM=1` adds `--low-ram` (block streaming) and lowers the need from 30 GB to 14 GB.
- Call for a take: `ltx-2-mlx generate --prompt P --output O --model M --seed S --height H --width W --frames F --frame-rate 24 --distilled --image STILL 0 1.0 [--image LAST last 1.0 guide] [--no-audio]`. Frames sit on the 8k+1 grid (121 for 5 s). Width and height must be multiples of 64; the default is 512x896.
- Lip sync: `ltx-2-mlx a2v ... --audio SLICE.wav --image STILL 0 1.0 [--distilled]`. a2v refuses audio shorter than the clip, and the frame count rounds up to 8k+1 (5 s is 121 frames, 5.04 s), so `lipsync` pads the shot's slice with silence to cover every frame. Real run on the 48 GB M5 Max: 121 frames at 512x896 with Bengali speech in 74 s, 30.3 GB peak.
- Not wired: `retake`, `extend`, `ic-lora`, `lipdub`, prompt relay. `info` is not used by doctor because it downloads the model when the name is a Hugging Face repo.

## h3: MiniMax H3 FL2VA GGUF in ComfyUI

- The route this skill had before. Template `workflows/h3_i2v.json`. The `MiniMaxH3ImageToVideo` node takes `first_frame` and `last_frame` (verified in `comfy_extras/nodes_minimax_h3.py` in Comfy-Org/ComfyUI). The node stretches the first frame to the canvas and cover-crops the last.
- Needs the ComfyUI-GGUF, ComfyUI-AppleSilicon-FP8 and ComfyUI-PlagueKind-Nodes packs and these files: `diffusion_models/MiniMax-H3-FL2VA-Pruned-Q5_K_M.gguf`, `loras/H3-PK-Parasyte-Turbo.safetensors`, `text_encoders/qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf`, `vae/minimax_h3_video_vae_fp16.safetensors`, `vae/minimax_h3_audio_vae_fp32.safetensors` (about 37 GB).
- Defaults: 480x864 (0.4 MP of the still's aspect), 8 steps, Turbo LoRA at 1.5. `--lora` picks another LoRA file; it is checked against ComfyUI's list before anything loads.
- Need: 26 GB. The 2^31 attention guard applies here.
- Use FL2VA with the still as the first frame. Ref2VA is not wired: its Turbo LoRA makes motion rigid.
- Known issues reported by users: slow motion unless the prompt states speed and energy (the builder always does); ghosting in the upper half of 9:16 frames with one LoRA. If you see ghosting, try another Turbo LoRA with `--lora`.

## h3-mlx: MiniMax H3 on MLX

- Upstream: `Argus-AiTeam/minimax-h3-mac`. Verified in `minimax_h3_mlx/generate_cli.py` at commit `3fcc9f8` (12 Aug 2026), called through `scripts/generate.py`.
- Install: clone it, make `.venv`, `pip install -r requirements.txt`, download the FL2VA assets and either the BF16 transformer or the Argus INT8 transformer as its README says. Set `H3_MLX_DIR` to the checkout (the skill runs `.venv/bin/python scripts/generate.py`) or `H3_MLX_BIN` to a wrapper.
- Its own variables: `MINIMAX_H3_CHECKPOINT` (the FL2VA folder), `MINIMAX_H3_TRANSFORMER`, `MINIMAX_H3_TEXT_ENCODER`, `MINIMAX_H3_TURBO_LORA`. Doctor warns when the checkpoint or the Turbo LoRA is not set.
- Call: `generate.py --output O --resolution 480x864 --duration 5 --steps 9 --seed S --no-low-memory --stream-blocks --require-muxed-mp4 --memory-limit-gb 24 --image STILL --anchor first [--image LAST --anchor last] [--turbo-lora L] [--turbo-lora-scale X] -- PROMPT`. Upstream counts `--steps` as sigma grid points, so 8 denoising steps is `--steps 9`. Duration is 5 to 15 s.
- Need: 80 GB (estimate). Upstream's `--low-memory` path streams the text encoder, but at `3fcc9f8` it refuses any `--image` ("low-memory mode currently supports text-to-video only", `pipeline.py`), and every take here starts from a still. The resident path keeps the 62 GB BF16 text encoder loaded, so the 48 GB M5 Max cannot run it: the real run there failed on 12 Dec 2026. Upstream's 12 GB figure is for text-to-video only. Use `h3-metal` or `h3` on a 48 GB Mac.
- `H3_MLX_MEMORY_LIMIT_GB` sets `--memory-limit-gb` (default 24).

## h3-metal: MiniMax H3 in C and Metal

- Upstream: `antirez/h3.c`. Verified in the getopt table of `main.c` at commit `8974cc0` (11 Aug 2026). Tuned for M3 Max and M5 Max.
- Install: clone, `make -j8`, download the MiniMax-H3 snapshot (`hf download MiniMaxAI/MiniMax-H3 --include "FL2VA/**"`, 144 GB). Set `H3_METAL_BIN` to the `h3` binary and `H3_METAL_MODEL` to the snapshot folder. `h3` compiles `h3_shaders.metal` from the current folder and has no flag for it, so the skill runs it inside the folder that holds the binary. Doctor runs `h3 --info -d MODEL`, which checks the layout without mapping the weights.
- Call: `h3 -d MODEL -p PROMPT -o O --width 480 --height 864 --seconds 5 --steps 20 --seed S --first-frame STILL [--last-frame LAST] --ssd-streaming`.
- No LoRA support, so the default is upstream's 20 steps. `H3_METAL_SSD=0` drops `--ssd-streaming` (faster, needs about 44 GB; upstream measured about 40 GB peak on a 128 GB M5 Max). With streaming the need is 14 GB: a real take on the 48 GB M5 Max (480x864, 5 s, 20 steps, first frame) took 817 s and peaked at 10.5 GB, with audio.

## parallax: DepthFlow

- Upstream: `BrokenSource/DepthFlow` 1.0.1 (AGPL-3.0), with ShaderFlow. Verified in `depthflow/scene.py`, `depthflow/state.py` and ShaderFlow's `ShaderScene.main` at commit `4d002b4` (13 Nov 2026). Depth comes from Depth Anything V2, DepthFlow's default estimator.
- DepthFlow 1.0 has no built-in animation presets: a scene with no `update` method renders a still. So the skill ships `scripts/depthflow_move.py`, a small driver run by DepthFlow's own Python that animates one move (push in, pull out, pan, tilt, drift), the way DepthFlow's `examples/presets.py` does.
- Install: `uv tool install depthflow` or `pipx install depthflow`. The skill reads the interpreter from the `depthflow` script's first line, or uses `DEPTHFLOW_PYTHON`.
- Call: `PYTHON depthflow_move.py --move push_in --intensity 1 -- input --image STILL main --output O --width 1080 --height 1920 --fps 24 --time 3.6 --ssaa 1.5`.
- Need: 3 GB (bench on the 48 GB M5 Max: 2.1 GB peak on the first run, 0.5 GB warm). Missing DepthFlow means Ken Burns, noted in the sidecar as `fallback`.

## kenburns: ffmpeg zoompan

The same moves as the older `kenburns` command, at the project size. Seconds, no lock (bench on the 48 GB M5 Max: 0.8 s and 1.05 GB for 5 s at 1080x1920).

## seedvr2: SeedVR2 in ComfyUI

- Native ComfyUI nodes (`comfy_extras/nodes_seedvr.py`): `SeedVR2TemporalChunk` takes `frames_per_chunk` in steps of 4 (4n+1), `SeedVR2PostProcessing` takes `lab`, `wavelet`, `adain` or `none`.
- Files: `diffusion_models/seedvr2_7b_int8_convrot.safetensors` (the default, from Comfy-Org's workflow templates) or `seedvr2_3b_int8_convrot.safetensors` with `--model 3b`, and `vae/seedvr2_ema_vae_fp16.safetensors`.
- Need: 24 GB for 7B (estimate), 14 GB for 3B.

## musetalk: MuseTalk 1.5 on MLX

- Upstream: `dahai80/musetalk-mlx` (Apache-2.0), which needs `dahai80/fusion-mlx`. Verified in `musetalk_mlx/tools/offline_infer.py` (pushed 26 Nov 2026). The console script is `musetalk-mlx-offline`.
- Set `MUSETALK_BIN` and either `MUSETALK_MLX_DIR` (weights converted with `musetalk-mlx-convert`) or `MUSETALK_WEIGHTS` (the PyTorch layout). Whether `mlx-community/MuseTalk-1.5-fp16` loads as `--mlx-dir` is not verified.
- Call: `musetalk-mlx-offline --mlx-dir D --audio SLICE.wav --video CLIP --out O --fps 24`. It loops the base video under the audio and muxes the audio in.
- A young project (a handful of stars). Prefer `ltx-mlx` lip sync; use MuseTalk to dub a clip you already like.
- Not working on 12 Dec 2026 (real run on the 48 GB M5 Max): `musetalk-mlx-download` returns 401; weights made with `musetalk-mlx-convert` fail to load (VAE key mismatch); the PyTorch layout (`MUSETALK_WEIGHTS`, needs torch in its venv) loads but also wants DWPose and face-parsing weights converted by hand, then `offline_infer.py` stops with `'tuple' object has no attribute 'shape'`. Use `ltx-mlx` lip sync until upstream fixes these.

## mmaudio: sound for a silent clip

- Upstream: `hkchengrex/MMAudio` (`demo.py`). It runs on MPS when CUDA is missing.
- Set `MMAUDIO_DIR` to the checkout and `MMAUDIO_PYTHON` to its Python. Call: `python demo.py --duration=S --video=CLIP --prompt TEXT --output DIR --seed S --skip_video_composite`, which writes `DIR/<clip>.flac`. The prompt comes from the shot's `audio.sfx` and `audio.room_tone`.

## Memory needs

| Backend | Need (GB) | Source |
|---|---|---|
| ltx-mlx | 30, or 14 with `LTX_MLX_LOW_RAM=1` | bench, 48 GB M5 Max: 28.2 GB peak, 386 s for 5 s at 512x896 (q8, distilled) |
| h3 | 26 | the template; bench, 48 GB M5 Max: 551 s for 5 s at 480x864, 11.5 GB ComfyUI RSS (ps, misses Metal memory) |
| h3-mlx | 80 | estimate: first-frame runs need the 62 GB text encoder resident |
| h3-metal | 14 with SSD streaming, 44 without | bench, 48 GB M5 Max: 10.5 GB peak, 817 s for 5 s |
| parallax | 3 | bench, 48 GB M5 Max: 2.1 GB first run, 0.5 GB warm |
| seedvr2 | 24 (7B), 14 (3B) | estimate; bench, 48 GB M5 Max: 2x of a 3 s 480x864 clip took 393 s (7B) and 373 s (3B) |
| musetalk | 6 | upstream targets 4 GB |
| mmaudio | 20 | real run, 48 GB M5 Max: 18.7 GB peak, 815 s for 5 s of sound (first run, weights downloaded) |

Override any of them with `--need-gb` or `<BACKEND>_NEED_GB` (for example `H3_MLX_NEED_GB=16`). Replace the estimates with `bench` numbers from the 48 GB M5 Max.

## Variables for tests and owners

`KAITO_MEM_FREE_GB` and `KAITO_MEM_TOTAL_GB` replace the measured memory. `KAITO_FREE_COMFY=0` stops the skill from telling ComfyUI to free memory before an MLX or Metal engine. `KAITO_CAFFEINATE=0` turns off `caffeinate`. `TIME_BIN` names the `time` program used for peak memory. `KAITO_MPS_ATTN_CAP` changes the attention limit. `KAITO_HEAVY_SESSION_S` changes how long one ComfyUI session may run (default 1750 s).
