#!/bin/sh
. "$(dirname "$0")/lib.sh"
KF="$REPO/studio/keyframes/scripts/keyframes.py"

# Fake engines: write a 1x1 PNG to --output and log their arguments.
# Returns 1 (test skipped) when python3 is missing.
mk_engines() {
  command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 1; }
  E="$(mktemp -d)"; B="$E/bin"; mkdir "$B"
  for t in mflux-generate-z-image-turbo mflux-generate-flux2-edit; do
    cat > "$B/$t" <<SH
#!/bin/sh
[ -d /tmp/kaito-heavy.lock ] || { echo "heavy lock missing" >&2; exit 9; }
line="\$0"; out=
for a; do line="\$line [\$a]"; done
echo "\$line" >> "$E/calls.log"
while [ \$# -gt 0 ]; do [ "\$1" = --output ] && out=\$2; shift; done
[ ! -e "\$out" ] || { echo "engine met an existing output" >&2; exit 9; }
printf 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==' | { base64 -d 2>/dev/null || base64 -D; } > "\$out"
SH
    chmod +x "$B/$t"
  done
  cat > "$E/ffmpeg" <<SH
#!/bin/sh
echo "ffmpeg \$*" >> "$E/calls.log"
for a; do last=\$a; done
cp "\$5" "\$last"
SH
  chmod +x "$E/ffmpeg"
  MFLUX_BIN_DIR="$B"; FFMPEG_BIN="$E/ffmpeg"; export MFLUX_BIN_DIR FFMPEG_BIN
  OUT="$E/out"
}
kf() { python3 "$KF" "$@"; }
# json <file> <dotted.path>: prints one value from a JSON file.
json() { python3 -c "import json,sys;v=json.load(open(sys.argv[1]))
for k in sys.argv[2].split('.'): v=v[int(k)] if k.isdigit() else v[k]
print(json.dumps(v) if isinstance(v,(list,dict)) else v)" "$@"; }

test_still_arguments_and_sidecar() {
  mk_home; mk_engines || return 0
  printf '# Brand\n\n## Image style\n\nWarm light, muted greens.\n\n## Voice\n\nPlain.\n' > "$E/brand.md"
  kf still --prompt "a cup of tea" --style-file "$E/brand.md" --seed 42 --out-dir "$OUT" --name tea > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  assert_file "$OUT/tea.png"; assert_file "$OUT/tea.native.png"; assert_file "$OUT/tea.json"
  c=$(grep mflux-generate-z-image-turbo "$E/calls.log")
  case "$c" in *"[--prompt=a cup of tea Warm light, muted greens.] [--width] [864] [--height] [1536] [--seed] [42]"*) ;; *) echo "bad args: $c"; exit 1;; esac
  case "$c" in *Plain*) echo "other section leaked: $c"; exit 1;; esac
  assert_eq "$(json "$OUT/tea.json" seed)" 42 seed
  assert_eq "$(json "$OUT/tea.json" model)" z-image-turbo model
  assert_eq "$(json "$OUT/tea.json" weight_license)" apache-2.0 license
  assert_eq "$(json "$OUT/tea.json" commercial)" True commercial
  assert_eq "$(json "$OUT/tea.json" final_size)" "[1080, 1920]" size
  grep -q "weights: Tongyi-MAI/Z-Image-Turbo" "$E/log" || { echo "license not printed"; exit 1; }
}

test_random_seed_recorded() {
  mk_home; mk_engines || return 0
  kf still --prompt "a lamp" --native --out-dir "$OUT" --name a >/dev/null || exit 1
  s=$(json "$OUT/a.json" seed)
  case "$s" in ''|*[!0-9]*) echo "seed not a number: $s"; exit 1;; esac
  grep -q -- "\[--seed\] \[$s\]" "$E/calls.log" || { echo "seed not passed"; exit 1; }
}

test_same_face_arguments() {
  mk_home; mk_engines || return 0
  printf x > "$E/r1.png"; printf y > "$E/r2.png"
  kf same-face --ref "$E/r1.png" "$E/r2.png" --prompt "reading in a cafe" --seed 7 --size square --out-dir "$OUT" --name sf >/dev/null || exit 1
  c=$(grep flux2-edit "$E/calls.log")
  case "$c" in *"[--model] [flux2-klein-4b] [--image-paths] [$E/r1.png] [$E/r2.png] [--prompt=The same person as in the reference image. reading in a cafe] [--width] [1024] [--height] [1024] [--seed] [7] [--steps] [4]"*) ;; *) echo "bad args: $c"; exit 1;; esac
  assert_eq "$(json "$OUT/sf.json" refs.1.path)" "$E/r2.png" ref
  assert_eq "$(json "$OUT/sf.json" refs.0.sha256 | wc -c | tr -d ' ')" 65 sha
  assert_eq "$(json "$OUT/sf.json" weights_repo)" black-forest-labs/FLUX.2-klein-4B repo
  grep -q "^ffmpeg" "$E/calls.log" || exit 1
}

test_noncommercial_refused_unless_flag() {
  mk_home; mk_engines || return 0
  printf x > "$E/r1.png"
  kf same-face --model flux2-klein-9b --ref "$E/r1.png" --prompt "p" --native --out-dir "$OUT" > "$E/log" 2>&1; rc=$?
  assert_eq "$rc" 3 "exit code"
  grep -q "refused" "$E/log" || exit 1
  assert_no "$E/calls.log"; assert_no "$OUT"
  kf same-face --model flux2-klein-9b --noncommercial-ok --ref "$E/r1.png" --prompt "p" --native --out-dir "$OUT" --name nc >/dev/null || exit 1
  assert_eq "$(json "$OUT/nc.json" commercial)" False commercial
  assert_eq "$(json "$OUT/nc.json" noncommercial_ok_flag)" True flag
}

test_sizes() {
  mk_home; mk_engines || return 0
  kf still --prompt p --size square --out-dir "$OUT" --name sq >/dev/null || exit 1
  grep -q -- "\[--width\] \[1024\] \[--height\] \[1024\]" "$E/calls.log" || exit 1
  grep -q "scale=1080:1080" "$E/calls.log" || exit 1
  kf still --prompt p --size 1000x700 --native --out-dir "$OUT" --name cu >/dev/null || exit 1
  grep -q -- "\[--width\] \[1008\] \[--height\] \[704\]" "$E/calls.log" || { cat "$E/calls.log"; exit 1; }
  assert_eq "$(json "$OUT/cu.json" final_size)" "[1008, 704]" native
  assert_no "$OUT/cu.native.png"
  kf still --prompt p --size 1008x704 --out-dir "$OUT" --name ex >/dev/null || exit 1
  assert_no "$OUT/ex.native.png"
  kf still --prompt p --size huge --out-dir "$OUT" >/dev/null 2>&1; assert_eq "$?" 2 "bad size"
  kf still --prompt p --size reel --out-dir "$OUT" --name r >/dev/null || exit 1
  grep -q "scale=1080:1920:force_original_aspect_ratio=increase" "$E/calls.log" || exit 1
}

test_missing_engine_and_ffmpeg() {
  mk_home; mk_engines || return 0
  MFLUX_BIN_DIR="$E/nowhere" kf still --prompt p --out-dir "$OUT" > "$E/log" 2>&1; rc=$?
  assert_eq "$rc" 4 "no engine"
  grep -q "mflux-generate-z-image-turbo" "$E/log" || exit 1
  grep -q "MFLUX_BIN_DIR" "$E/log" || exit 1
  FFMPEG_BIN="$E/nope" kf still --prompt p --out-dir "$OUT" > "$E/log" 2>&1; assert_eq "$?" 4 "no ffmpeg"
  kf still --out-dir "$OUT" >/dev/null 2>&1; assert_eq "$?" 2 "no prompt"
}

test_no_overwrite_without_flag() {
  mk_home; mk_engines || return 0
  kf still --prompt p --native --seed 1 --out-dir "$OUT" --name x >/dev/null || exit 1
  kf still --prompt p --native --seed 1 --out-dir "$OUT" --name x >/dev/null 2>&1; assert_eq "$?" 1 "exists"
  kf still --prompt p --native --seed 1 --out-dir "$OUT" --name x --overwrite >/dev/null || exit 1
}

test_owner_out_dir() {
  mk_home; mk_engines || return 0
  kf still --prompt p --native --seed 1 --owner lumen-tea --name x > "$E/log" || exit 1
  assert_file "$KAITO_HOME/owners/lumen-tea/studio/keyframes/x.png"
}

test_licenses_listed() {
  mk_home
  command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 0; }
  kf licenses | grep -q "Tongyi-MAI/Z-Image-Turbo.*apache-2.0.*commercial=yes" || exit 1
  kf licenses | grep -q "FLUX.2-klein-9B.*commercial=no" || exit 1
}

test_score_without_dlib_exits_4() {
  mk_home; mk_engines || return 0
  printf x > "$E/a.png"
  printf '#!/bin/sh\nexit 1\n' > "$E/nodlib"; chmod +x "$E/nodlib"
  LIKENESS_PYTHON="$E/nodlib" kf score --ref "$E/a.png" --candidate "$E/a.png" > "$E/log" 2>&1; rc=$?
  assert_eq "$rc" 4 "exit"
  grep -q "dlib" "$E/log" && grep -q "LIKENESS_PYTHON" "$E/log" || { cat "$E/log"; exit 1; }
  LIKENESS_PYTHON="$E/missing" kf score --ref "$E/a.png" --candidate "$E/a.png" >/dev/null 2>&1; assert_eq "$?" 4 "no python"
}

test_score_with_fake_python() {
  mk_home; mk_engines || return 0
  printf x > "$E/a.png"; printf y > "$E/b.png"
  cat > "$E/fakepy" <<SH
#!/bin/sh
case "\$*" in *"import dlib"*) echo keyframes-likeness-ok; exit 0;; esac
echo "\$*" >> "$E/py.log"
echo '{"refs_used": ["a"], "refs_noface": [], "mean": 0.21, "min": 0.18}'
SH
  chmod +x "$E/fakepy"
  LIKENESS_PYTHON="$E/fakepy" kf score --ref "$E/a.png" --candidate "$E/b.png" > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  grep -q "mean 0.210.*min 0.180.*same person" "$E/log" || { cat "$E/log"; exit 1; }
  grep -q -- "$E/a.png --candidate $E/b.png" "$E/py.log" || { cat "$E/py.log"; exit 1; }
  cat > "$E/fakeno" <<SH
#!/bin/sh
case "\$*" in *"import dlib"*) echo keyframes-likeness-ok; exit 0;; esac
echo '{"refs_used": [], "refs_noface": ["a"], "noface": true}'
SH
  chmod +x "$E/fakeno"
  LIKENESS_PYTHON="$E/fakeno" kf score --ref "$E/a.png" --candidate "$E/b.png" >/dev/null 2>&1; assert_eq "$?" 1 "noface"
}

test_score_probe_needs_marker() {
  mk_home; mk_engines || return 0
  printf x > "$E/a.png"
  # an import that "succeeds" without importing (face_recognition quits quietly when its models are missing)
  printf '#!/bin/sh\nexit 0\n' > "$E/quiet"; chmod +x "$E/quiet"
  LIKENESS_PYTHON="$E/quiet" kf score --ref "$E/a.png" --candidate "$E/a.png" >/dev/null 2>&1; assert_eq "$?" 4 "no marker"
}

test_overwrite_replaces_and_engine_never_sees_existing_file() {
  mk_home; mk_engines || return 0
  kf still --prompt p --native --seed 1 --out-dir "$OUT" --name x >/dev/null || exit 1
  kf still --prompt p --native --seed 2 --out-dir "$OUT" --name x --overwrite >/dev/null || exit 1
  assert_eq "$(json "$OUT/x.json" seed)" 2 "sidecar matches the new run"
}

test_failed_run_leaves_nothing() {
  mk_home; mk_engines || return 0
  printf '#!/bin/sh\nexit 7\n' > "$MFLUX_BIN_DIR/mflux-generate-z-image-turbo"
  kf still --prompt p --seed 1 --out-dir "$OUT" --name x > "$E/log" 2>&1; assert_eq "$?" 1 "engine failed"
  assert_no "$OUT/x.png"; assert_no "$OUT/x.json"; assert_no "$OUT/x.native.png"
}

test_unsafe_names_refused() {
  mk_home; mk_engines || return 0
  kf still --prompt p --native --out-dir "$OUT" --name ../evil >/dev/null 2>&1; assert_eq "$?" 2 "name"
  kf still --prompt p --native --owner lumen-tea --job /tmp/x >/dev/null 2>&1; assert_eq "$?" 2 "job"
  kf still --prompt p --native --owner ../x >/dev/null 2>&1; assert_eq "$?" 2 "owner"
  kf still --prompt p --size 0x700 --out-dir "$OUT" >/dev/null 2>&1; assert_eq "$?" 2 "zero size"
  kf still --prompt - --native --out-dir "$OUT" >/dev/null 2>&1; assert_eq "$?" 2 "stdin prompt"
  assert_no "$E/calls.log"
}

test_prompt_with_dashes_stays_one_argument() {
  mk_home; mk_engines || return 0
  kf still --prompt "--help me" --native --seed 3 --out-dir "$OUT" --name d >/dev/null || exit 1
  grep -q -F "[--prompt=--help me]" "$E/calls.log" || { cat "$E/calls.log"; exit 1; }
}

# ---------- project flow: takes, finish, prompt, doctor, train-lora ----------

# Python fakes for every mflux command and ffmpeg. They log "name [arg] [arg]" to $E/calls.log, need the heavy
# lock at $KAITO_HEAVY_LOCK (a per-test path), write one PNG per --seed ({seed} in --output) and never meet an
# existing output. mflux-capabilities reports FAKE_MFLUX_VERSION; FAKE_DROP_FLAG hides one flag.
mk_fakes() {
  command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 1; }
  E="$(mktemp -d)"; B="$E/bin"; mkdir "$B"
  KAITO_HEAVY_LOCK="$E/heavy.lock"; FAKE_LOG="$E/calls.log"; export KAITO_HEAVY_LOCK FAKE_LOG
  cat > "$E/fake.py" <<'PY'
import base64, json, os, sys, zipfile
name = os.environ.pop("FAKE_NAME", None) or os.path.basename(sys.argv[0]); args = sys.argv[1:]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as f:
    f.write(name + "".join(f" [{a}]" for a in args) + "\n")
def val(flag, many=False):
    if flag not in args: return [] if many else None
    i = args.index(flag) + 1; out = []
    while i < len(args) and not args[i].startswith("--"):
        out.append(args[i]); i += 1
    return out if many else (out[0] if out else None)
def write(path):
    if os.path.exists(path): sys.exit("engine met an existing output")
    with open(path, "wb") as f: f.write(PNG)
if name == "ffmpeg":
    write(args[-1]); sys.exit(0)
if name == "mflux-capabilities":
    common = ["--model", "--prompt", "--width", "--height", "--seed", "--steps", "--output", "--quantize", "--low-ram",
              "--vae-tiling", "--lora", "--compute-precision", "--image-paths", "--negative-prompt"]
    drop = os.environ.get("FAKE_DROP_FLAG")
    cmds = [{"command": c, "coverage": "full", "options": [{"flag": o, "status": "honored"} for o in common if o != drop]}
            for c in ["mflux-generate-z-image-turbo", "mflux-generate-flux3", "mflux-generate-flux3-edit", "mflux-generate-qwen-2.1",
                      "mflux-generate-krea2", "mflux-generate-flux2", "mflux-generate-flux2-edit", "mflux-upscale-seedvr2"]]
    print(json.dumps({"schema_version": 1, "mflux_version": os.environ.get("FAKE_MFLUX_VERSION", "0.25.0"), "commands": cmds}))
    sys.exit(0)
if "--dry-run" not in args and not os.path.isdir(os.environ.get("KAITO_HEAVY_LOCK", "/tmp/kaito-heavy.lock")):
    sys.exit("heavy lock missing")
if name == "mflux-train":
    cfg = json.load(open(val("--config"), encoding="utf-8"))
    if "--dry-run" in args: print("Training config validated."); sys.exit(0)
    ck = os.path.join(cfg["checkpoint"]["output_path"], "checkpoints"); os.makedirs(ck)
    with zipfile.ZipFile(os.path.join(ck, "0000015_checkpoint.zip"), "w") as z:
        z.writestr("0000015_adapter.safetensors", b"lora"); z.writestr("0000015_optimizer.safetensors", b"opt")
    sys.exit(0)
out = val("--output"); seeds = val("--seed", True) or ["42"]
if len(seeds) > 1:  # mflux 0.25 appends _seed_{seed} to the stem for a multi-seed run
    stem, ext = os.path.splitext(out); out = stem + "_seed_{seed}" + ext
for s in seeds:
    write(out.format(seed=s) if "{seed}" in out else out)
print("Peak MLX memory: 12.50 GB")
PY
  # Each fake is a small launcher that passes its command name in FAKE_NAME (run_path resets argv[0]).
  for t in mflux-generate-z-image-turbo mflux-generate-flux3 mflux-generate-flux3-edit mflux-generate-qwen-2.1 \
           mflux-generate-krea2 mflux-generate-flux2 mflux-generate-flux2-edit mflux-upscale-seedvr2 mflux-train mflux-capabilities ffmpeg; do
    printf '#!/usr/bin/env python3\nimport os, runpy\nos.environ["FAKE_NAME"] = "%s"\nrunpy.run_path("%s", run_name="__main__")\n' "$t" "$E/fake.py" > "$B/$t"
    chmod +x "$B/$t"
  done
  MFLUX_BIN_DIR="$B"; FFMPEG_BIN="$B/ffmpeg"; HF_HUB_CACHE="$E/hf"; export MFLUX_BIN_DIR FFMPEG_BIN HF_HUB_CACHE
  P="$E/proj"; cp -R "$REPO/tests/fixtures/reel" "$P"; mkdir "$P/sheets"
  printf c1 > "$P/sheets/c1.png"; printf pack > "$P/sheets/packshot.png"
}
# calls <name>: the logged lines of one fake command.
calls() { grep "^$1 " "$E/calls.log"; }
# has <line> <text>: the call line holds the exact text.
has() { case "$1" in *"$2"*) ;; *) echo "  missing '$2' in: $1"; exit 1;; esac; }
# set_shot <shots.json> <python statement on d>: edits the project file the way another skill would.
set_shot() { python3 -c "import json,sys;p=sys.argv[1];d=json.load(open(p,encoding='utf-8'));$2;open(p,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')" "$1"; }

test_models_routing_and_override() {
  mk_home; mk_fakes || return 0
  kf models --json > "$E/m.json" || exit 1
  assert_eq "$(json "$E/m.json" jobs.people)" z-image-turbo people
  # the owner keeps Z-Image Turbo and FLUX.2 klein 4B; nothing routes to FLUX 3, Qwen-Image-2.1 or Krea 2
  for j in hero layout same-face product edit; do assert_eq "$(json "$E/m.json" jobs.$j)" flux2-klein-4b $j; done
  assert_eq "$(json "$E/m.json" jobs.editorial)" z-image-turbo editorial
  assert_eq "$(json "$E/m.json" models.flux3-image-klein.edit_bin)" mflux-generate-flux3-edit "edit bin"
  assert_eq "$(json "$E/m.json" models.z-image-turbo.negative)" False negative
  assert_eq "$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['models']['qwen-image-2.1']['sizes']['9:16'])" "$E/m.json")" "[928, 1664]" "qwen size"
  mkdir -p "$KAITO_HOME/keyframes"
  printf '{"models": {"z-image-turbo": {"steps": 7, "quantize": 4}}, "jobs": {"hero": "krea-2"}}\n' > "$KAITO_HOME/keyframes/models.json"
  kf models --json > "$E/m2.json" || exit 1
  assert_eq "$(json "$E/m2.json" models.z-image-turbo.steps)" 7 "override steps"
  assert_eq "$(json "$E/m2.json" jobs.hero)" krea-2 "override job"
  kf takes --project "$P" --shot s02 --n 1 --seed 5 --job people --no-contact >/dev/null 2>&1 || exit 1
  has "$(calls mflux-generate-z-image-turbo)" "[--steps] [7] [--quantize] [4]"
  kf takes --project "$P" --shot s02 --n 1 --seed 5 --job layout --no-contact >/dev/null 2>&1 || exit 1
  has "$(calls mflux-generate-flux2)" "[--model] [flux2-klein-4b]"; has "$(calls mflux-generate-flux2)" "[--steps] [4] [--quantize] [8]"
  printf '{"models": {"z-image-turbo": {"colour": 1}}}\n' > "$KAITO_HOME/keyframes/models.json"
  kf models > /dev/null 2>&1; assert_eq "$?" 1 "bad override"
}

test_takes_honour_visual_job() {
  mk_home; mk_fakes || return 0
  # visual.job routes a shot without references; --job still wins
  set_shot "$P/shots.json" "d['shots'][1]['visual']['job']='layout'"
  kf takes --project "$P" --shot s02 --n 1 --seed 5 --no-contact > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  grep -q "^shot=s02 takes=1 model=flux2-klein-4b job=layout" "$E/out" || { cat "$E/out"; exit 1; }
  assert_eq "$(json "$P/takes/s02/still-1.json" job)" layout job
  kf takes --project "$P" --shot s02 --n 1 --seed 6 --job editorial --no-contact > "$E/out" 2>&1 || exit 1
  grep -q "job=editorial" "$E/out" || { cat "$E/out"; exit 1; }
  # a character sheet keeps same-face whatever the hint says
  set_shot "$P/shots.json" "d['shots'][0]['visual']['job']='editorial'"
  kf takes --project "$P" --shot s01 --n 1 --seed 7 --no-contact > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  grep -q "job=same-face" "$E/out" || { cat "$E/out"; exit 1; }
}

test_takes_argument_lists_per_model() {
  mk_home; mk_fakes || return 0
  # rows nothing routes to still build the right call when an override or --model picks them
  for m in z-image-turbo flux3-image-klein qwen-image-2.1 krea-2; do
    kf takes --project "$P" --shot s02 --n 2 --seed 100 --model $m --no-contact > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  done
  c=$(calls mflux-generate-z-image-turbo)
  has "$c" "[--model] [z-image-turbo] [--prompt=Top-down shot in a vertical 9:16 frame"
  has "$c" "[--width] [864] [--height] [1536] [--seed] [100] [101] [--steps] [9] [--quantize] [8] [--output] ["
  has "$c" "still-{seed}.png]"
  c=$(calls mflux-generate-flux3)
  has "$c" "[--model] [flux3-image-klein]"; has "$c" "[--width] [864] [--height] [1536] [--seed] [100] [101] [--steps] [16] [--quantize] [8]"
  c=$(calls mflux-generate-qwen-2.1)
  has "$c" "[--model] [qwen-image-2.1]"; has "$c" "[--width] [928] [--height] [1664] [--seed] [100] [101] [--steps] [40] [--quantize] [8]"
  c=$(calls mflux-generate-krea2)
  has "$c" "[--model] [krea-2]"; has "$c" "[--steps] [8] [--quantize] [8]"
  case "$(cat "$E/calls.log")" in *negative-prompt*|*compute-precision*|*--guidance*) echo "unasked flag passed"; exit 1;; esac
  assert_file "$P/takes/s02/still-8.png"; assert_no "$P/takes/s02/still-9.png"
  assert_eq "$(json "$P/takes/s02/still-7.json" model)" krea-2 model
  assert_eq "$(json "$P/takes/s02/still-7.json" seed)" 100 seed
  assert_eq "$(json "$P/takes/s02/still-8.json" peak_gb)" 12.5 peak
}

test_prompt_builder_order_and_lint() {
  mk_home; mk_fakes || return 0
  pos() { python3 -c "import sys; t=sys.argv[1]; print(*[t.find(x) for x in sys.argv[2:]])" "$@"; }
  kf prompt --json --model flux3-image-klein --subject "a woman pours tea into a steel cup" --place "at a cluttered office desk" \
    --light "hard side light from the left with a cast shadow" --camera "35mm lens, Kodak Portra 400" \
    --style "muted greens" --shot-size medium --position left_third --text-zone top > "$E/h.json" || exit 1
  p=$(json "$E/h.json" prompt)
  set -- $(pos "$p" "Medium shot" "A woman pours" "visible pores" "At a cluttered" "Hard side light" "Shot on 35mm" "Muted greens")
  [ "$1" -eq 0 ] && [ "$1" -lt "$2" ] && [ "$2" -lt "$3" ] && [ "$3" -lt "$4" ] && [ "$4" -lt "$5" ] && [ "$5" -lt "$6" ] && [ "$6" -lt "$7" ] || { echo "flux3 order: $* :: $p"; exit 1; }
  assert_eq "$(json "$E/h.json" warnings)" "[]" "clean prompt has no warnings"
  kf prompt --json --model flux2-klein-4b --subject "a woman pours tea" --camera "35mm lens" --place "in a kitchen" --light "window light" > "$E/f2.json" || exit 1
  case "$(json "$E/f2.json" prompt)" in "A woman pours tea."*) ;; *) echo "flux2 starts with the subject"; exit 1;; esac
  printf '{"banned": ["glossy"], "light": {"direction": "left", "quality": "soft window light"}, "camera": {"line": "50mm lens"}, "style_text": "Warm paper tones."}\n' > "$E/look.json"
  kf prompt --job people --look "$E/look.json" --subject "a stunning, glossy woman posing" > "$E/out" || exit 1
  grep -q "^warning=stripped: stunning" "$E/out" && grep -q "^warning=stripped: glossy" "$E/out" || { cat "$E/out"; exit 1; }
  grep -q "^warning=staged-pose" "$E/out" && grep -q "^warning=no-place" "$E/out" || { cat "$E/out"; exit 1; }
  grep -q "^prompt=.*Soft window light, coming from the left.*Shot on 50mm lens" "$E/out" || { cat "$E/out"; exit 1; }
  grep -i "^prompt=.*\(stunning\|glossy\)" "$E/out" && { echo "banned word kept"; exit 1; }
  kf prompt --job people --look "$E/look.json" --subject "a stunning woman" --strict > /dev/null 2>&1; assert_eq "$?" 3 strict
  kf prompt --model krea-2 --subject "a teapot" > "$E/out" || exit 1
  grep -q "^warning=no-light" "$E/out" && grep -q "^warning=no-action" "$E/out" && grep -q "^style=krea" "$E/out" || { cat "$E/out"; exit 1; }
  kf prompt --job people --subject "a man reading at a desk" --ref a.png "his face" > "$E/out" || exit 1
  grep -q "^warning=refs-ignored" "$E/out" || { cat "$E/out"; exit 1; }
  kf prompt --job people --subject "x" --negative "blur" > "$E/out" || exit 1
  grep -q "^warning=negative-ignored" "$E/out" || { cat "$E/out"; exit 1; }
  # the preview of a shot is the prompt takes writes
  kf prompt --project "$P" --shot s02 --json > "$E/s.json" || exit 1
  kf takes --project "$P" --shot s02 --n 1 --no-contact >/dev/null 2>&1 || exit 1
  assert_eq "$(json "$P/shots.json" shots.1.visual.prompt)" "$(json "$E/s.json" prompt)" "preview matches"
}

test_takes_write_files_and_only_their_status_fields() {
  mk_home; mk_fakes || return 0
  kf takes --project "$P" --shot s01 --n 3 > "$E/out" 2> "$E/err" || { cat "$E/err"; exit 1; }
  for n in 1 2 3; do assert_file "$P/takes/s01/still-$n.png"; assert_file "$P/takes/s01/still-$n.json"; done
  assert_no "$P/takes/s01/still-4.png"
  assert_file "$P/takes/s01/contact-3.png"
  grep -q "^contact=takes/s01/contact-3.png" "$E/out" || { cat "$E/out"; exit 1; }
  grep -q "tile=3x1" "$E/calls.log" || exit 1
  [ "$(calls mflux-generate-flux2-edit | wc -l | tr -d ' ')" = 1 ] || { echo "one engine call for all seeds"; exit 1; }
  python3 - "$REPO/tests/fixtures/reel/shots.json" "$P/shots.json" "$P/takes/s01/still-2.json" <<'PY' || exit 1
import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8")); b = json.load(open(sys.argv[2], encoding="utf-8"))
side = json.load(open(sys.argv[3], encoding="utf-8"))
s = b["shots"][0]
assert s["visual"]["model"] == "flux2-klein-4b", s["visual"]["model"]
assert s["visual"]["prompt"] == side["prompt"] and "Image 1 is the same person (c1)" in side["prompt"]
assert s["status"]["takes"]["still"] == ["takes/s01/still-1.png", "takes/s01/still-2.png", "takes/s01/still-3.png"]
assert s["status"]["stage"] == "still"
assert side["shot_id"] == "s01" and side["kind"] == "still" and side["ai_generated"] is True and side["size"] == [864, 1536]
assert isinstance(side["seed"], int) and side["take"] == 2 and side["refs"][0]["path"] == "sheets/c1.png"
for k in ("prompt", "model"): s["visual"][k] = None
s["status"]["takes"]["still"] = []; s["status"]["stage"] = "planned"
assert a == b, "a key keyframes does not own changed"
PY
  # Bengali is written as letters, not escapes, and the file keeps the house format
  grep -q 'তিরিশ সেকেন্ডে চা হয় না।' "$P/shots.json" || { echo "Bengali escaped or lost"; exit 1; }
  grep -q '"text": "৩০ সেকেন্ড? না।"' "$P/shots.json" || { echo "Bengali digits lost"; exit 1; }
  grep -q '"share": 1.0,' "$P/shots.json" || exit 1
  [ "$(tail -c 1 "$P/shots.json" | od -An -c | tr -d ' ')" = '\n' ] || { echo "no final newline"; exit 1; }
  # a shot that needs no still is refused by name and skipped by default
  set_shot "$P/shots.json" "d['shots'][1]['visual']['type']='footage'"
  kf takes --project "$P" --shot s02 --n 1 >/dev/null 2>&1; assert_eq "$?" 2 footage
  kf takes --project "$P" --n 1 --no-contact > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  assert_no "$P/takes/s02"; assert_file "$P/takes/s03/still-1.png"; assert_file "$P/takes/s01/still-4.png"
}

test_takes_never_overwrite() {
  mk_home; mk_fakes || return 0
  kf takes --project "$P" --shot s02 --n 2 --no-contact >/dev/null 2>&1 || exit 1
  kf takes --project "$P" --shot s02 --n 2 --no-contact >/dev/null 2>&1 || exit 1
  for n in 1 2 3 4; do assert_file "$P/takes/s02/still-$n.png"; done
  printf '{}' > "$P/takes/s02/still-5.json"
  kf takes --project "$P" --shot s02 --n 1 --no-contact >/dev/null 2>&1 || exit 1
  assert_file "$P/takes/s02/still-6.png"; assert_no "$P/takes/s02/still-5.png"
  assert_eq "$(json "$P/shots.json" shots.1.status.takes.still | tr -d ' ')" \
    '["takes/s02/still-1.png","takes/s02/still-2.png","takes/s02/still-3.png","takes/s02/still-4.png","takes/s02/still-6.png"]' takes
  # a failed engine run leaves no take and no status change
  before=$(cat "$P/shots.json")
  printf '#!/bin/sh\nexit 7\n' > "$MFLUX_BIN_DIR/mflux-generate-flux2"
  kf takes --project "$P" --shot s02 --n 1 --no-contact >/dev/null 2>&1; assert_eq "$?" 1 "engine failed"
  assert_no "$P/takes/s02/still-7.png"; assert_eq "$(cat "$P/shots.json")" "$before" unchanged
}

test_finish_reuses_seed_and_sets_status() {
  mk_home; mk_fakes || return 0
  kf takes --project "$P" --shot s02 --n 2 --seed 500 --no-contact >/dev/null 2>&1 || exit 1
  kf finish --project "$P" --shot s02 --take 2 --rerender > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  c=$(calls mflux-generate-flux2 | tail -n 1)
  has "$c" "[--width] [864] [--height] [1536] [--seed] [501] [--steps] [4] [--output]"
  p=$(json "$P/takes/s02/still-2.json" prompt); has "$c" "[--prompt=$p]"
  grep -q "^ffmpeg .*scale=1080:1920:force_original_aspect_ratio=increase" "$E/calls.log" || exit 1
  grep -q "curves=" "$E/calls.log" && { echo "grade must be off by default"; exit 1; }
  assert_file "$P/takes/s02/final-1.png"
  assert_eq "$(json "$P/shots.json" shots.1.status.still)" takes/s02/final-1.png still
  assert_eq "$(json "$P/shots.json" shots.1.visual.seed)" 501 seed
  assert_eq "$(json "$P/takes/s02/final-1.json" from_take)" takes/s02/still-2.png from
  assert_eq "$(json "$P/takes/s02/final-1.json" method)" rerender method
  assert_eq "$(json "$P/takes/s02/final-1.json" size)" "[1080, 1920]" size
  # --all: the finished shot and the shot with no choice are skipped, the judged one is finished
  kf takes --project "$P" --shot s03 --n 1 --seed 9 --no-contact >/dev/null 2>&1 || exit 1
  set_shot "$P/shots.json" "d['shots'][2]['status']['still']='takes/s03/still-1.png'"
  kf finish --project "$P" --all > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  grep -q "^skip=s01 no chosen take" "$E/out" && grep -q "^skip=s02 already finished" "$E/out" || { cat "$E/out"; exit 1; }
  grep -q "^still=takes/s03/final-1.png" "$E/out" || { cat "$E/out"; exit 1; }
  assert_eq "$(json "$P/shots.json" shots.2.visual.seed)" 9 "judged take seed"
  kf finish --project "$P" --shot s02 > /dev/null 2>&1; assert_eq "$?" 2 "already finished"
  kf finish --project "$P" > /dev/null 2>&1; assert_eq "$?" 2 "no target"
}

test_finish_upscale_and_grade() {
  mk_home; mk_fakes || return 0
  kf takes --project "$P" --shot s02 --n 1 --seed 77 --no-contact >/dev/null 2>&1 || exit 1
  kf finish --project "$P" --shot s02 --take 1 --upscale --grade > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  c=$(calls mflux-upscale-seedvr2)
  has "$c" "[--model] [seedvr2-3b] [--image-path] [$P/takes/s02/still-1.png] [--resolution] [1080] [--seed] [77]"
  f=$(calls ffmpeg | tail -n 1)
  has "$f" "crop=1080:1920,curves=master="; has "$f" "noise=c0s=6:c0f=u"
  assert_eq "$(json "$P/takes/s02/final-1.json" method)" upscale method
  assert_eq "$(json "$P/takes/s02/final-1.json" grade.grain)" 0.06 grain
  # a second finish of the same take gets the next number
  kf finish --project "$P" --shot s02 --take 1 >/dev/null 2>&1 || exit 1
  assert_file "$P/takes/s02/final-2.png"
}

test_references_carry_roles() {
  mk_home; mk_fakes || return 0
  kf takes --project "$P" --shot s03 --n 1 --no-contact >/dev/null 2>&1 || exit 1
  c=$(calls mflux-generate-flux2-edit)
  has "$c" "[--model] [flux2-klein-4b] [--image-paths] [$P/sheets/packshot.png] [--prompt="
  has "$c" "Image 1 is the product (packshot): keep its shape, label, printed text and colours."
  assert_eq "$(json "$P/takes/s03/still-1.json" refs.0.role)" "the product (packshot): keep its shape, label, printed text and colours" role
  mv "$P/sheets/c1.png" "$E/c1-moved.png"
  kf takes --project "$P" --shot s01 --n 1 --no-contact > "$E/out" 2>&1; assert_eq "$?" 1 "missing sheet"
  grep -q "sheets/c1.png" "$E/out" || exit 1
  kf takes --project "$P" --shot s01 --n 1 --no-contact --allow-missing-refs > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  has "$(calls mflux-generate-z-image-turbo)" "[--model] [z-image-turbo]"
  # single-image commands: edit with roles, same-face with roles, same-face on FLUX 3
  printf a > "$E/face.png"; printf b > "$E/scarf.png"
  kf edit --ref "$E/face.png" "the woman's face and hair" --ref "$E/scarf.png" "the green scarf she wears" \
    --prompt "She ties the scarf at a bus stop" --seed 3 --native --out-dir "$E/o" --name e >/dev/null || exit 1
  has "$(calls mflux-generate-flux2-edit | tail -n 1)" "[--image-paths] [$E/face.png] [$E/scarf.png] [--prompt=She ties the scarf at a bus stop Image 1 is the woman's face and hair. Image 2 is the green scarf she wears.]"
  assert_eq "$(json "$E/o/e.json" refs.1.role)" "the green scarf she wears" role
  kf same-face --model flux3-image-klein --ref "$E/face.png" --ref-role "her face" --prompt "reading" --seed 4 --native --out-dir "$E/o" --name sf >/dev/null || exit 1
  has "$(calls mflux-generate-flux3-edit | tail -n 1)" "[--prompt=The same person as in the reference image. reading Image 1 is her face.] [--width] [864] [--height] [1536] [--seed] [4] [--steps] [16]"
  kf same-face --ref "$E/face.png" --ref-role a --ref-role b --prompt p --native --out-dir "$E/o" >/dev/null 2>&1; assert_eq "$?" 2 "role count"
}

test_doctor_output() {
  mk_home; mk_fakes || return 0
  mkdir -p "$HF_HUB_CACHE/models--Tongyi-MAI--Z-Image-Turbo/snapshots/abc"; printf w > "$HF_HUB_CACHE/models--Tongyi-MAI--Z-Image-Turbo/snapshots/abc/model.safetensors"
  # a refused gated download leaves only README.md: that is not cached
  mkdir -p "$HF_HUB_CACHE/models--Qwen--Qwen-Image-2.1/snapshots/def"; printf r > "$HF_HUB_CACHE/models--Qwen--Qwen-Image-2.1/snapshots/def/README.md"
  kf doctor > "$E/out" 2> "$E/err" || { cat "$E/out" "$E/err"; exit 1; }
  for l in mflux_pin=0.25.0 mflux_version=0.25.0 mflux_version_ok=yes bin.mflux-generate-flux3=found bin.mflux-train=found \
           flags.mflux-generate-z-image-turbo=ok flags.mflux-generate-flux3-edit=ok weights.Tongyi-MAI/Z-Image-Turbo=cached \
           weights.Qwen/Qwen-Image-2.1=missing lock=free override=none job.people=z-image-turbo "ffmpeg=$FFMPEG_BIN"; do
    grep -qx "$l" "$E/out" || { echo "missing line $l"; cat "$E/out"; exit 1; }
  done
  grep -q "^free_gb=" "$E/out" || exit 1
  kf doctor --json > "$E/d.json" || exit 1
  assert_eq "$(json "$E/d.json" weights.Tongyi-MAI/Z-Image-Turbo)" True json
  FAKE_MFLUX_VERSION=0.26.0 FAKE_DROP_FLAG=--quantize kf doctor > "$E/out" 2> "$E/err" || exit 1
  grep -qx "mflux_version_ok=no" "$E/out" && grep -q "pinned to 0.25.0" "$E/err" || { cat "$E/out" "$E/err"; exit 1; }
  grep -qx "flags.mflux-generate-krea2=missing:--quantize" "$E/out" || { cat "$E/out"; exit 1; }
  mkdir "$KAITO_HEAVY_LOCK"; kf doctor | grep -qx "lock=held" || exit 1; rmdir "$KAITO_HEAVY_LOCK"
  # a missing engine that no job uses is reported but not fatal; one a job needs is exit 4
  mv "$MFLUX_BIN_DIR/mflux-generate-krea2" "$E/krea2-moved"
  kf doctor > "$E/out" 2>&1; assert_eq "$?" 0 "unrouted engine missing"
  grep -qx "bin.mflux-generate-krea2=missing" "$E/out" || exit 1
  mv "$MFLUX_BIN_DIR/mflux-generate-flux2" "$E/flux2-moved"
  kf doctor > "$E/out" 2>&1; assert_eq "$?" 4 "missing engine"
  grep -qx "bin.mflux-generate-flux2=missing" "$E/out" || exit 1
}

test_lock_wait_times_out() {
  mk_home; mk_fakes || return 0
  mkdir "$KAITO_HEAVY_LOCK"
  before=$(cat "$P/shots.json"); t0=$(date +%s)
  kf takes --project "$P" --shot s02 --n 1 --no-contact --lock-timeout 1 > "$E/out" 2>&1; rc=$?
  assert_eq "$rc" 3 "timeout exit"
  [ $(( $(date +%s) - t0 )) -lt 20 ] || { echo "waited too long"; exit 1; }
  grep -q "heavy lock busy" "$E/out" || { cat "$E/out"; exit 1; }
  [ -d "$KAITO_HEAVY_LOCK" ] || { echo "removed a lock it did not hold"; exit 1; }
  assert_no "$P/takes/s02/still-1.png"; assert_eq "$(cat "$P/shots.json")" "$before" unchanged
  KAITO_LOCK_TIMEOUT=1 kf still --prompt p --native --out-dir "$E/o" > /dev/null 2>&1; assert_eq "$?" 3 "still times out"
  assert_no "$E/calls.log"
  rmdir "$KAITO_HEAVY_LOCK"
  kf takes --project "$P" --shot s02 --n 1 --no-contact >/dev/null 2>&1 || exit 1
  assert_no "$KAITO_HEAVY_LOCK"
}

test_train_lora_and_use_it() {
  mk_home; mk_fakes || return 0
  mkdir "$P/sheets/c1"
  for i in 1 2; do printf "$i" > "$P/sheets/c1/p$i.jpg"; done
  kf train-lora --project "$P" --character c1 --dry-run > /dev/null 2>&1; assert_eq "$?" 2 "too few images"
  printf 3 > "$P/sheets/c1/p3.png"; printf 'c1_person, laughing at a market stall\n' > "$P/sheets/c1/p3.txt"
  kf train-lora --project "$P" --character c1 --rank 8 --epochs 20 --save-every 5 --dry-run > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  has "$(calls mflux-train)" "[--config] [$P/lora/c1/run-1/train.json] [--dry-run]"
  cfg="$P/lora/c1/run-1/train.json"
  assert_eq "$(json "$cfg" model)" z-image-turbo model
  assert_eq "$(json "$cfg" lora_layers.targets.0.rank)" 8 rank
  assert_eq "$(json "$cfg" training_loop.num_epochs)" 20 epochs
  assert_eq "$(json "$cfg" checkpoint.save_frequency)" 5 cadence
  assert_eq "$(cat "$P/lora/c1/run-1/data/004.txt")" "c1_person, laughing at a market stall" "own caption kept"
  assert_eq "$(cat "$P/lora/c1/run-1/data/001.txt")" "c1_person, a photo of the person" "sheet caption"
  assert_file "$P/lora/c1/run-1/data/preview.txt"
  kf train-lora --project "$P" --character c1 > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  assert_file "$P/lora/c1/c1-2.safetensors"; assert_eq "$(cat "$P/lora/c1/c1-2.safetensors")" lora adapter
  grep -q "^lora=lora/c1/c1-2.safetensors" "$E/out" || exit 1
  kf train-lora --project "$P" --character c1 --model krea-2 --dry-run > /dev/null 2>&1; assert_eq "$?" 2 "untrainable model"
  kf takes --project "$P" --shot s01 --n 1 --job people --lora "$P/lora/c1/c1-2.safetensors" 0.8 --no-contact > "$E/out" 2>&1 || { cat "$E/out"; exit 1; }
  has "$(calls mflux-generate-z-image-turbo)" "[--lora] [$P/lora/c1/c1-2.safetensors] [0.8] [--output]"
  assert_eq "$(json "$P/takes/s01/still-1.json" loras.0.scale)" 0.8 scale
}
