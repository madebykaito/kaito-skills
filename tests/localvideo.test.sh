#!/bin/sh
# local-video: the ComfyUI client and local_video.py, against a fake ComfyUI. No GPU, no models, no real lock.
. "$(dirname "$0")/lib.sh"
. "$TESTS_DIR/stubs/fake-comfy.sh"
LV="$REPO/local-video/scripts/local_video.py"
WF="$REPO/local-video/workflows"
H3_TEMPLATES="$WF/h3_t2v.json,$WF/h3_i2v.json,$WF/seedvr2_upscale.json,$WF/seedvr2_3b_upscale.json"

test_lv_templates_are_valid() {
  have_py || return 0
  for f in "$WF"/*.json "$REPO"/music/workflows/*.json; do
    python3 - "$f" <<'E' || { echo "  bad template: $f"; exit 1; }
import json, sys
t = json.load(open(sys.argv[1]))
g = t["graph"]
assert t["meta"]["need_gb"] > 0 and t["meta"]["models"], "meta"
for nid, n in g.items():
    assert "class_type" in n and "inputs" in n, nid
    for v in n["inputs"].values():
        if isinstance(v, list) and len(v) == 2 and isinstance(v[1], int):
            assert v[0] in g, "dangling link %s -> %s" % (nid, v[0])
E
  done
}

test_lv_t2v_frees_before_and_after_and_downloads() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  out="$HOME/out"
  python3 "$LV" t2v --prompt "a kettle on a stove" --license-ok --settle 0 --out-dir "$out" --name clip > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_file "$out/clip.mp4"
  assert_file "$out/clip.json"
  grep -q "^video=$out/clip.mp4$" "$HOME/res" || { echo "  no video= line"; cat "$HOME/res"; exit 1; }
  assert_eq "$(python3 -c "import json;print(json.load(open('$out/clip.json'))['engine'])")" h3 sidecar
  [ "$(log_count /prompt)" = 1 ] || { echo "  want one prompt"; exit 1; }
  f1=$(log_first /free); p1=$(log_first /prompt); fl=$(log_last /free)
  [ -n "$f1" ] && [ "$f1" -lt "$p1" ] || { echo "  /free did not come before /prompt"; cat "$FAKELOG"; exit 1; }
  [ "$fl" -gt "$p1" ] || { echo "  no /free after the run"; exit 1; }
  grep -q 'a kettle on a stove' "$FAKELOG" || { echo "  prompt text not substituted"; exit 1; }
  assert_no "$HOME/heavy.lock"
}

test_lv_free_between_two_models() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  out="$HOME/out"
  printf 'fake' > "$HOME/in.mp4"
  python3 "$LV" t2v --prompt one --license-ok --settle 0 --out-dir "$out" --name a > /dev/null 2>&1 || exit 1
  python3 "$LV" upscale --video "$HOME/in.mp4" --settle 0 --out-dir "$out" --name b > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  # two prompts, and a /free between them and one before each
  [ "$(log_count /prompt)" = 2 ] || { echo "  want two prompts"; exit 1; }
  [ "$(log_count /free)" = 4 ] || { echo "  want four /free calls, got $(log_count /free)"; cat "$FAKELOG"; exit 1; }
  awk -F: '/"p": "\/prompt"/ {n++; if (n == 2) exit} /"p": "\/free"/ {if (n == 1) between++} END {exit between ? 0 : 1}' "$FAKELOG" || { echo "  no /free between the two models"; exit 1; }
  grep -q '"name": "in.mp4"' "$FAKELOG" || { echo "  video was not uploaded"; exit 1; }
}

test_lv_h3_needs_license_ok() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  python3 "$LV" t2v --prompt x --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "MiniMax H3 Community License" "$HOME/err" || { echo "  licence text not printed"; cat "$HOME/err"; exit 1; }
  grep -q -- "--license-ok" "$HOME/err" || { echo "  does not say what to pass"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] || { echo "  ran without --license-ok"; exit 1; }
}

test_lv_low_memory_refuses_with_numbers() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --ram-free-gb 4 --ram-total-gb 48
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "4.0 GB free of 48.0 GB" "$HOME/err" || { echo "  numbers missing"; cat "$HOME/err"; exit 1; }
  grep -q "needs 26.0 GB" "$HOME/err" || { echo "  need missing"; cat "$HOME/err"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] || { echo "  started anyway"; exit 1; }
  assert_no "$HOME/heavy.lock"
}

test_lv_high_need_override_simulates_low_memory() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --ram-free-gb 40
  python3 "$LV" t2v --prompt x --license-ok --need-gb 999 --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "needs 999.0 GB" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] || exit 1
}

test_lv_missing_ltx_weights_is_a_clean_error() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  ffmpeg -v error -y -f lavfi -i color=c=red:s=64x64 -frames:v 1 "$HOME/s.png" 2>/dev/null || printf 'png' > "$HOME/s.png"
  python3 "$LV" i2v --engine ltx --image "$HOME/s.png" --prompt x --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 4 exit
  grep -q "missing engine" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q "ltx-video" "$HOME/err" || { echo "  does not name the file"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] || exit 1
  [ "$(log_count /free)" = 0 ] || { echo "  freed models for an engine that cannot run"; exit 1; }
}

test_lv_missing_node_pack_is_a_clean_error() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --missing-node UnetLoaderGGUF
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 4 exit
  grep -q "UnetLoaderGGUF" "$HOME/err" || { cat "$HOME/err"; exit 1; }
}

test_lv_ltx_runs_when_weights_exist() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --have ltx-video-2b-v0.9.5.safetensors --have t5xxl_fp16.safetensors
  printf 'png' > "$HOME/s.png"
  python3 "$LV" i2v --engine ltx --image "$HOME/s.png" --prompt "slow pan" --seconds 4 --settle 0 --out-dir "$HOME/out" --name l > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_file "$HOME/out/l.mp4"
  grep -q '"frames": 97\|"length": 97' "$FAKELOG" || { echo "  frame count wrong"; exit 1; }
}

test_lv_i2v_uploads_the_still() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  printf 'png' > "$HOME/still.png"
  python3 "$LV" i2v --image "$HOME/still.png" --prompt "steam rises" --license-ok --seconds 3 --seed 5 --settle 0 --out-dir "$HOME/out" --name v > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '"name": "still.png"' "$FAKELOG" || { echo "  still not uploaded"; exit 1; }
  python3 - "$FAKELOG" <<'E' || exit 1
import json, sys
p = [json.loads(l) for l in open(sys.argv[1]) if '"/prompt"' in l][0]["prompt"]
assert p["still"]["inputs"]["image"] == "still.png", p["still"]
assert p["seconds"]["inputs"]["value"] == 3.0
assert p["noise"]["inputs"]["noise_seed"] == 5
assert p["sigmas"]["inputs"]["steps"] == 8 and p["sampler"]["inputs"]["sampler_name"] == "er_sde"
E
}

test_lv_waits_for_the_heavy_lock() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  mkdir "$KAITO_HEAVY_LOCK"
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --lock-timeout 1 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "waiting for the heavy-model lock" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ -d "$KAITO_HEAVY_LOCK" ] || { echo "  removed a lock it does not own"; exit 1; }
  # released while we wait: the run goes through
  ( sleep 1; rmdir "$KAITO_HEAVY_LOCK" ) &
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --lock-timeout 20 --out-dir "$HOME/out" --name w > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_file "$HOME/out/w.mp4"
  assert_no "$KAITO_HEAVY_LOCK"
}

test_lv_busy_comfy_is_not_loaded_twice() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --busy
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  [ "$(log_count /free)" = 0 ] || { echo "  freed models under a running job"; exit 1; }
}

test_lv_failed_job_exits_1_and_still_frees() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --fail-job
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 1 exit
  grep -q boom "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ "$(log_last /free)" -gt "$(log_last /prompt)" ] || { echo "  no /free after the failure"; exit 1; }
  assert_no "$KAITO_HEAVY_LOCK"
}

test_lv_no_comfy_is_exit_4() {
  have_py || return 0
  mk_home; comfy_env
  COMFY_URL=http://127.0.0.1:1; export COMFY_URL
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 4 exit
  assert_no "$KAITO_HEAVY_LOCK"
}

test_lv_comfy_cli_probe_reports_memory() {
  have_py || return 0
  mk_home; start_fake --ram-free-gb 12 --ram-total-gb 48
  out=$(python3 "$REPO/local-video/scripts/comfy.py" probe) || exit 1
  case "$out" in *'"free_gb": 12.0'*) ;; *) echo "  $out"; exit 1;; esac
}

test_lv_kenburns_plan_from_parts() {
  have_py || return 0
  mk_home
  printf 'png' > "$HOME/a.png"; printf 'png' > "$HOME/b.png"
  printf '{"parts":[{"duration":2.5},{"start":10,"end":13.25}]}' > "$HOME/parts.json"
  printf '[{"image":"a.png","move":"pan_left","line":0},{"image":"b.png","line":1,"share":0.5}]' > "$HOME/shots.json"
  python3 "$LV" kenburns --shots "$HOME/shots.json" --parts "$HOME/parts.json" --dry-run > "$HOME/plan" || exit 1
  python3 - "$HOME/plan" <<'E' || exit 1
import json, sys
p = json.load(open(sys.argv[1]))["shots"]
assert [s["seconds"] for s in p] == [2.5, 1.625], p
assert [s["move"] for s in p] == ["pan_left", "push_in"], p
E
  python3 "$LV" kenburns --image "$HOME/a.png" --dry-run > /dev/null 2>&1; assert_eq "$?" 2 "needs a duration"
}

test_lv_kenburns_renders_with_ffmpeg() {
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "skip: ffmpeg is not installed"; return 0; }
  have_py || return 0
  mk_home
  ffmpeg -v error -y -f lavfi -i testsrc2=size=640x640:rate=1 -frames:v 1 "$HOME/s.png" || exit 1
  python3 "$LV" kenburns --image "$HOME/s.png" --duration 2 --move push_in --size 270x480 --fps 24 --out-dir "$HOME/out" --name k > "$HOME/res" || exit 1
  assert_file "$HOME/out/k.mp4"
  assert_eq "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames -of csv=p=0 "$HOME/out/k.mp4")" "270,480,48" probe
  assert_eq "$(python3 -c "import json;print(json.load(open('$HOME/out/k.json'))['seconds'])")" 2.0 sidecar
}

test_lv_comfy_cli_run_also_needs_license_ok() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES"
  python3 "$REPO/local-video/scripts/comfy.py" run "$WF/h3_t2v.json" --out-dir "$HOME/out" --param prompt=x > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  [ "$(log_count /prompt)" = 0 ] || exit 1
}

test_lv_no_secrets_or_private_names_in_the_skill() {
  node "$REPO/tools/privacy-scan.mjs" "$REPO/local-video" &&
    node "$REPO/tools/privacy-scan.mjs" "$REPO/music"
}


test_lv_rejects_paths_and_remote_urls() {
  have_py || return 0
  mk_home; comfy_env
  python3 "$LV" t2v --prompt x --name ../escape --dry-run > /dev/null 2>&1; assert_eq "$?" 2 name
  python3 "$REPO/local-video/scripts/comfy.py" probe --url 'http://example.com' > /dev/null 2>&1; assert_eq "$?" 2 url
}

test_lv_timeout_interrupts_before_unlock() {
  have_py || return 0
  mk_home; start_fake --have-from "$H3_TEMPLATES" --hang-job
  python3 "$LV" t2v --prompt x --license-ok --settle 0 --timeout 0 --out-dir "$HOME/out" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 1 timeout
  [ "$(log_count /interrupt)" = 1 ] || { echo "  no interrupt"; exit 1; }
  [ "$(log_last /free)" -gt "$(log_last /interrupt)" ] || exit 1
  assert_no "$KAITO_HEAVY_LOCK"
}

# ---------------------------------------------------------------- project flow (takes, trim, lipsync, sound, upscale)
# Every backend points at the fake engine or at nothing, so no test can start a real model.
ENGINE="$TESTS_DIR/stubs/fake-video-engine"

lv_env() {
  comfy_env
  COMFY_URL=http://127.0.0.1:1; KAITO_FREE_COMFY=0; KAITO_CAFFEINATE=0; TIME_BIN=/nonexistent
  KAITO_MEM_FREE_GB=40; KAITO_MEM_TOTAL_GB=48; FAKE_ENGINE_LOG="$HOME/engine.log"
  LTX_MLX_BIN=/nonexistent/ltx-2-mlx; MUSETALK_BIN=/nonexistent/musetalk; DEPTHFLOW_PYTHON=
  export COMFY_URL KAITO_FREE_COMFY KAITO_CAFFEINATE TIME_BIN KAITO_MEM_FREE_GB KAITO_MEM_TOTAL_GB FAKE_ENGINE_LOG
  export LTX_MLX_BIN MUSETALK_BIN DEPTHFLOW_PYTHON
  unset H3_MLX_BIN H3_MLX_DIR H3_METAL_BIN H3_METAL_MODEL H3_METAL_SSD MMAUDIO_DIR MMAUDIO_PYTHON KAITO_VIDEO_BACKEND
  unset KAITO_VIDEO_ORDER LTX_MLX_MODEL LTX_MLX_MODE LTX_MLX_LOW_RAM LTX_MLX_NEED_GB H3_NEED_GB FFMPEG_BIN FFPROBE_BIN
  unset MINIMAX_H3_CHECKPOINT MINIMAX_H3_TURBO_LORA FAKE_ENGINE_FFMPEG FAKE_ENGINE_AUDIO FAKE_ENGINE_FAIL
  : > "$FAKE_ENGINE_LOG"
}

# mk_project [stills]: the reel fixture in $HOME/proj; with "stills", s01 and s02 get approved stills.
# s01 also carries an unknown key and Bengali text, to prove takes leaves them alone.
mk_project() {
  PROJ="$HOME/proj"; mkdir -p "$PROJ/takes/s01" "$PROJ/takes/s02"
  cp "$TESTS_DIR"/fixtures/reel/*.json "$PROJ/"
  if command -v ffmpeg >/dev/null 2>&1; then
    ffmpeg -v error -y -f lavfi -i testsrc2=size=108x192:rate=1 -frames:v 1 "$PROJ/takes/s01/still-1.png" || exit 1
  else
    printf 'png' > "$PROJ/takes/s01/still-1.png"
  fi
  cp "$PROJ/takes/s01/still-1.png" "$PROJ/takes/s02/still-2.png"
  cp "$PROJ/takes/s01/still-1.png" "$PROJ/takes/s01/still-3.png"
  python3 - "$PROJ/shots.json" "${1:-}" <<'E' || exit 1
import json, sys
p, stills = sys.argv[1], sys.argv[2] == "stills"
d = json.load(open(p))
d["shots"][0]["x_custom"] = {"note": "বাংলা থাকবে", "n": [1, 2]}
if stills:
    for s, path in (("s01", "takes/s01/still-1.png"), ("s02", "takes/s02/still-2.png")):
        sh = next(x for x in d["shots"] if x["id"] == s)
        sh["status"]["still"] = path
        sh["status"]["takes"]["still"] = [path]
        sh["status"]["stage"] = "still"
json.dump(d, open(p, "w"), ensure_ascii=False, indent=2)
E
}

shot_field() {  # shot_field <shot> <python expression on s>
  python3 - "$PROJ/shots.json" "$1" "$2" <<'E'
import json, sys
d = json.load(open(sys.argv[1]))
s = next(x for x in d["shots"] if x["id"] == sys.argv[2])
print(eval(sys.argv[3]))
E
}

test_lv_takes_refuses_a_shot_without_an_approved_still() {
  have_py || return 0
  mk_home; lv_env; mk_project
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  cp "$PROJ/shots.json" "$HOME/before.json"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx > "$HOME/res" 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "no approved still" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ ! -s "$FAKE_ENGINE_LOG" ] || { echo "  engine ran"; exit 1; }
  cmp -s "$PROJ/shots.json" "$HOME/before.json" || { echo "  shots.json changed"; exit 1; }
  assert_no "$PROJ/takes/s01/clip-1.mp4"
  # the whole project: one shot without a still refuses the run before anything starts
  python3 "$LV" takes --project "$PROJ" > /dev/null 2>&1; assert_eq "$?" 3 "whole project"
}

test_lv_takes_writes_takes_sidecars_and_status_only() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  cp "$PROJ/shots.json" "$HOME/before.json"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 2 --seed 100 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_file "$PROJ/takes/s01/clip-1.mp4"; assert_file "$PROJ/takes/s01/clip-2.mp4"
  assert_file "$PROJ/takes/s01/clip-1.json"; assert_file "$PROJ/takes/s01/clip-2.json"
  grep -q '^s01.take=takes/s01/clip-2.mp4$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q '^takes=2$' "$HOME/res" || exit 1
  python3 - "$PROJ" "$HOME/before.json" "$FAKE_ENGINE_LOG" <<'E' || exit 1
import json, sys, os
proj, before, log = sys.argv[1:]
side = json.load(open(os.path.join(proj, "takes/s01/clip-1.json")))
for k in ("shot_id", "kind", "model", "prompt", "seed", "size", "fps", "frames", "seconds", "ai_generated", "trim"):
    assert k in side, k
assert side["shot_id"] == "s01" and side["kind"] == "clip" and side["ai_generated"] is True and side["trim"] is None
assert side["seed"] == 100 and json.load(open(os.path.join(proj, "takes/s01/clip-2.json")))["seed"] == 101
assert side["size"] == [512, 896] and side["fps"] == 24 and side["frames"] == 121, side
assert "ltx-2.3-mlx-q8" in side["model"] and side["backend"] == "ltx-mlx"
assert side["first_frame"] == "takes/s01/still-1.png"
assert "lifts the tea bag" in side["prompt"]
assert all(not str(x).startswith(proj) for x in side["engine_call"]), "absolute project path in sidecar"
old, new = json.load(open(before)), json.load(open(os.path.join(proj, "shots.json")))
s_old, s_new = old["shots"][0], new["shots"][0]
assert s_new["status"]["takes"]["clip"] == ["takes/s01/clip-1.mp4", "takes/s01/clip-2.mp4"]
assert s_new["status"]["stage"] == "clip"
assert s_new["x_custom"] == {"note": "বাংলা থাকবে", "n": [1, 2]}
for k in set(s_old) | set(s_new):
    if k != "status":
        assert s_old.get(k) == s_new.get(k), k
for k in set(s_old["status"]) | set(s_new["status"]):
    if k not in ("takes", "stage"):
        assert s_old["status"].get(k) == s_new["status"].get(k), k
assert s_new["status"]["takes"]["still"] == s_old["status"]["takes"]["still"]
assert old["shots"][1:] == new["shots"][1:]
assert {k: v for k, v in old.items() if k != "shots"} == {k: v for k, v in new.items() if k != "shots"}
assert "বাংলা থাকবে" in open(os.path.join(proj, "shots.json"), encoding="utf-8").read()
args = open(log).read().split("----\n")[0].split("\n")
assert args[0] == "generate", args
i = args.index("--image"); assert args[i + 1].endswith("takes/s01/still-1.png") and args[i + 2:i + 4] == ["0", "1.0"]
for flag, val in (("--frames", "121"), ("--frame-rate", "24"), ("--height", "896"), ("--width", "512"), ("--seed", "100"),
                  ("--model", "dgrauet/ltx-2.3-mlx-q8")):
    assert args[args.index(flag) + 1] == val, flag
assert "--distilled" in args and "--no-audio" in args
E
}

test_lv_takes_never_overwrite() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 > /dev/null 2>&1 || exit 1
  printf 'mine' > "$PROJ/takes/s01/clip-2.mp4"
  cp "$PROJ/takes/s01/clip-1.mp4" "$HOME/c1"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 > "$HOME/res" 2>&1 || { cat "$HOME/res"; exit 1; }
  assert_eq "$(cat "$PROJ/takes/s01/clip-2.mp4")" mine "hand-made file kept"
  cmp -s "$HOME/c1" "$PROJ/takes/s01/clip-1.mp4" || { echo "  take 1 changed"; exit 1; }
  assert_file "$PROJ/takes/s01/clip-3.mp4"
  assert_eq "$(shot_field s01 's["status"]["takes"]["clip"]')" "['takes/s01/clip-1.mp4', 'takes/s01/clip-3.mp4']" takes
  ls "$PROJ/takes/s01" | grep -q partial && { echo "  partial file left behind"; exit 1; } || :
}

test_lv_backend_argument_lists() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  mkdir "$HOME/h3model"
  LTX_MLX_BIN="$ENGINE"; H3_MLX_BIN="$ENGINE"; H3_METAL_BIN="$ENGINE"; H3_METAL_MODEL="$HOME/h3model"; DEPTHFLOW_PYTHON="$ENGINE"
  export LTX_MLX_BIN H3_MLX_BIN H3_METAL_BIN H3_METAL_MODEL DEPTHFLOW_PYTHON
  for b in ltx-mlx h3-mlx h3-metal; do
    python3 "$LV" takes --project "$PROJ" --shot s01 --backend $b --n 1 --seed 7 --dry-run > "$HOME/$b.json" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  done
  python3 "$LV" takes --project "$PROJ" --shot s02 --backend parallax --dry-run > "$HOME/parallax.json" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  python3 "$LV" takes --project "$PROJ" --shot s02 --backend kenburns --dry-run > "$HOME/kenburns.json" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ ! -s "$FAKE_ENGINE_LOG" ] || { echo "  dry run started an engine"; exit 1; }
  python3 - "$HOME" <<'E' || exit 1
import json, sys
h = sys.argv[1]
def take(name):
    return json.load(open(f"{h}/{name}.json"))["takes"][0]
def val(cmd, flag, n=1):
    i = cmd.index(flag)
    return cmd[i + 1] if n == 1 else cmd[i + 1:i + 1 + n]
t = take("h3-mlx"); c = t["engine"]["cmd"]
assert val(c, "--resolution") == "480x864" and val(c, "--steps") == "9" and val(c, "--duration") == "5"
assert val(c, "--image").endswith("still-1.png") and val(c, "--anchor") == "first" and val(c, "--seed") == "7"
assert "--no-low-memory" in c and "--low-memory" not in c and "--stream-blocks" in c and c[-2] == "--" and "lifts the tea bag" in c[-1], c
assert t["need_gb"] == 80, t["need_gb"]
t = take("h3-metal"); c = t["engine"]["cmd"]
assert val(c, "-d").endswith("h3model") and val(c, "--first-frame").endswith("still-1.png")
assert val(c, "--steps") == "20" and val(c, "--width") == "480" and val(c, "--height") == "864" and val(c, "--seconds") == "5"
assert "--ssd-streaming" in c and "lifts the tea bag" in val(c, "-p")
assert t["need_gb"] == 14
t = take("ltx-mlx"); c = t["engine"]["cmd"]
assert c[1] == "generate" and val(c, "--frames") == "121" and t["engine"]["frames"] == 121 and t["need_gb"] == 30
t = take("parallax"); c = t["engine"]["cmd"]
assert c[1].endswith("depthflow_move.py") and val(c, "--move") == "push_in"
assert c[c.index("--") + 1:c.index("--") + 3] == ["input", "--image"]
assert val(c, "--width") == "1080" and val(c, "--height") == "1920" and val(c, "--time") == "3.600" and val(c, "--fps") == "24"
assert t["prompt"] == "" and t["fallback"] is None
t = take("kenburns"); c = t["engine"]["cmd"]
vf = val(c, "-vf"); assert "zoompan" in vf and "1080x1920" in vf and val(c, "-frames:v") == "86", c
E
}

# Real runs on the 48 GB M5 Max: h3 compiles h3_shaders.metal from the current folder, and Argus refuses
# --low-memory with a first frame, so h3-mlx needs its 62 GB text encoder resident.
test_lv_h3_engines_real_run_rules() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  mkdir -p "$HOME/h3c" "$HOME/m"; : > "$HOME/h3c/h3_shaders.metal"
  printf '#!/bin/sh\n[ -f h3_shaders.metal ] || { echo "h3: cannot compile h3_shaders.metal" >&2; exit 1; }\nexec "%s" "$@"\n' "$ENGINE" > "$HOME/h3c/h3"
  chmod +x "$HOME/h3c/h3"
  H3_METAL_BIN="$HOME/h3c/h3"; H3_METAL_MODEL="$HOME/m"; export H3_METAL_BIN H3_METAL_MODEL
  ( cd "$HOME" && python3 "$LV" takes --project proj --shot s01 --backend h3-metal --n 1 --seed 3 ) > "$HOME/out" 2> "$HOME/err" \
    || { cat "$HOME/err"; exit 1; }
  assert_file "$PROJ/takes/s01/clip-1.mp4"
  grep -A1 -x -- '--first-frame' "$FAKE_ENGINE_LOG" | tail -n 1 | grep -q '^/' || { echo "  first frame not absolute"; cat "$FAKE_ENGINE_LOG"; exit 1; }
  # a failing engine shows its own last lines in the error
  rm "$HOME/h3c/h3_shaders.metal"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3-metal --n 1 --seed 4 > /dev/null 2> "$HOME/err"; assert_eq "$?" 1 "h3 fails"
  grep -q 'h3-metal failed (exit 1): h3: cannot compile h3_shaders.metal' "$HOME/err" || { cat "$HOME/err"; exit 1; }
  # h3-mlx on 48 GB: refused before anything loads
  H3_MLX_BIN="$ENGINE"; export H3_MLX_BIN; : > "$FAKE_ENGINE_LOG"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3-mlx --n 1 > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "h3-mlx refused"
  grep -q 'h3-mlx needs 80.0 GB' "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ ! -s "$FAKE_ENGINE_LOG" ] || { echo "  h3-mlx started"; exit 1; }
  # auto skips an engine that cannot fit this Mac: with h3-metal gone, h3-mlx is passed over for ltx-mlx
  unset H3_METAL_BIN; LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  python3 "$LV" takes --project "$PROJ" --shot s01 --dry-run 2> "$HOME/err" | python3 -c "import json,sys;assert json.load(sys.stdin)['takes'][0]['backend']=='ltx-mlx'" \
    || { cat "$HOME/err"; exit 1; }
  KAITO_MEM_TOTAL_GB=128 python3 "$LV" takes --project "$PROJ" --shot s01 --dry-run 2> "$HOME/err" | python3 -c "import json,sys;assert json.load(sys.stdin)['takes'][0]['backend']=='h3-mlx'" \
    || { cat "$HOME/err"; exit 1; }
}

test_lv_backend_selection() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  pick() { python3 "$LV" takes --project "$PROJ" "$@" --dry-run 2> "$HOME/err" | python3 -c "import json,sys;t=json.load(sys.stdin)['takes'];print(t[0]['backend'], t[0]['fallback'] is not None)"; }
  python3 "$LV" takes --project "$PROJ" --shot s01 --dry-run > /dev/null 2>&1; assert_eq "$?" 4 "nothing installed"
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  assert_eq "$(pick --shot s01)" "ltx-mlx False" "only ltx"
  mkdir "$HOME/m"; H3_METAL_BIN="$ENGINE"; H3_METAL_MODEL="$HOME/m"; export H3_METAL_BIN H3_METAL_MODEL
  assert_eq "$(pick --shot s01)" "h3-metal False" "hero first"
  assert_eq "$(pick --shot s01 --draft)" "ltx-mlx False" draft
  assert_eq "$(KAITO_VIDEO_ORDER=ltx-mlx,h3-metal pick --shot s01)" "ltx-mlx False" order
  assert_eq "$(KAITO_VIDEO_BACKEND=h3-metal pick --shot s01)" "h3-metal False" "env backend"
  assert_eq "$(pick --shot s02)" "kenburns True" "parallax without DepthFlow"
  DEPTHFLOW_PYTHON="$ENGINE"; export DEPTHFLOW_PYTHON
  assert_eq "$(pick --shot s02)" "parallax False" "parallax with DepthFlow"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend parallax --dry-run > /dev/null 2>&1; assert_eq "$?" 2 "parallax for a video shot"
  python3 "$LV" takes --project "$PROJ" --shot s03 --dry-run > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "generated_image shot"
  # first and last frame: needs the second still, prefers ltx-mlx and passes it as a guide at the last frame
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["visual"]["last_frame"] = "she sets the cup down, bag on the saucer"
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" takes --project "$PROJ" --shot s01 --dry-run > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "no last still"
  grep -q -- "--last-still" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  python3 "$LV" takes --project "$PROJ" --shot s01 --last-still takes/s01/still-3.png --dry-run > "$HOME/fl.json" || exit 1
  python3 - "$HOME/fl.json" <<'E' || exit 1
import json, sys
t = json.load(open(sys.argv[1]))["takes"][0]
c = t["engine"]["cmd"]
assert t["backend"] == "ltx-mlx", t["backend"]
i = len(c) - 1 - c[::-1].index("--image")
assert c[i + 1].endswith("still-3.png") and c[i + 2:i + 5] == ["last", "1.0", "guide"], c
E
  # status.last_still stands in for --last-still
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["status"]["last_still"] = "takes/s01/still-3.png"
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" takes --project "$PROJ" --shot s01 --dry-run > "$HOME/fl2.json" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  python3 - "$HOME/fl2.json" <<'E' || exit 1
import json, sys
t = json.load(open(sys.argv[1]))["takes"][0]
c = t["engine"]["cmd"]
i = len(c) - 1 - c[::-1].index("--image")
assert t["backend"] == "ltx-mlx" and c[i + 1].endswith("still-3.png") and c[i + 2] == "last", c
E
}

test_lv_parallax_falls_back_to_kenburns_when_depthflow_is_missing() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  FFMPEG_BIN="$ENGINE"; FFPROBE_BIN=/nonexistent/ffprobe; export FFMPEG_BIN FFPROBE_BIN
  python3 "$LV" takes --project "$PROJ" --shot s02 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^s02.fallback=kenburns$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q "DepthFlow is not installed" "$HOME/err" || exit 1
  grep -q zoompan "$FAKE_ENGINE_LOG" || { echo "  ffmpeg zoompan not called"; exit 1; }
  python3 - "$PROJ/takes/s02/clip-1.json" <<'E' || exit 1
import json, sys
s = json.load(open(sys.argv[1]))
assert s["backend"] == "kenburns" and "DepthFlow" in s["fallback"] and s["move"] == "push_in" and s["frames"] == 86 and s["engine_call"][-1] == "<out>", s
E
  assert_eq "$(shot_field s02 's["status"]["takes"]["clip"]')" "['takes/s02/clip-1.mp4']" status
}

test_lv_motion_prompt_builder_and_lint() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  python3 "$LV" prompt --project "$PROJ" > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  p=$(sed -n 's/^s01.prompt=//p' "$HOME/res")
  case "$p" in *"She lifts the tea bag out and drops it on a saucer."*) ;; *) echo "  motion missing: $p"; exit 1;; esac
  case "$p" in *"locked-off camera"*) ;; *) echo "  camera missing: $p"; exit 1;; esac
  case "$p" in *"not slow motion"*"energy"*) ;; *) echo "  speed and energy missing: $p"; exit 1;; esac
  case "$p" in *office*|*woman*|*night*|*wall*) echo "  scene re-described: $p"; exit 1;; esac
  grep -q '^s01.lint=ok$' "$HOME/res" || exit 1
  grep -q '^s02' "$HOME/res" && { echo "  parallax shot got a prompt"; exit 1; } || :
  python3 "$LV" prompt --project "$PROJ" --shot s01 --speed brisk --energy lively | grep -q "brisk real-time speed" || exit 1
  chk() { python3 "$LV" prompt --project "$PROJ" --shot s01 --check "$1" > "$HOME/chk" 2>&1; echo $?; }
  assert_eq "$(chk 'She lifts the tea bag out and drops it on a saucer. Static camera, no text.')" 0 "good prompt"
  assert_eq "$(chk 'A woman at an office desk at night holds a tea bag just above a white cup, clean wall above her, subject on the left, she lifts it')" 3 scene
  grep -q "re-describes the scene" "$HOME/chk" || { cat "$HOME/chk"; exit 1; }
  assert_eq "$(chk 'She lifts the tea bag. The camera pans left, then tilts up.')" 3 "two moves"
  grep -q "more than one camera move" "$HOME/chk" || exit 1
  assert_eq "$(chk 'She lifts the tea bag while a caption reads three minutes.')" 3 text
  grep -q "on-screen text" "$HOME/chk" || exit 1
  assert_eq "$(chk 'She lifts the tea bag. ৩০ সেকেন্ড? না।')" 3 "the shot's own text"
  # takes lints a hand-written prompt and refuses before the engine starts
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --prompt 'She lifts it, the camera pans left and pushes in' > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 "takes lint"
  [ ! -s "$FAKE_ENGINE_LOG" ] || { echo "  engine ran"; exit 1; }
  # non-ASCII motion goes through unchanged
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["visual"]["motion"] = "subject: সে টি-ব্যাগ তুলে প্লেটে রাখে"
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" prompt --project "$PROJ" --shot s01 | grep -q "সে টি-ব্যাগ তুলে প্লেটে রাখে" || { echo "  Bengali changed"; exit 1; }
}

test_lv_trim_maths_and_window_pick() {
  have_py || return 0
  mk_home
  PYTHONPATH="$REPO/local-video/scripts" python3 - <<'E' || exit 1
import lv_media as M
# explicit windows are cut to the shot's length and must fit the take
assert M.trim_window(5.0, 2.4, 1.0, 3.4) == (1.0, 3.4)
assert M.trim_window(5.0, 2.4, 1.0, 4.0) == (1.0, 3.4)
assert M.trim_window(5.0, 2.4, 1.0) == (1.0, 3.4)
for args in ((5.0, 2.4, 1.0, 2.0), (5.0, 2.4, 3.0, 5.5), (2.0, 2.4, 0.0, None), (5.0, 2.4, -1.0, None)):
    try:
        M.trim_window(*args); raise SystemExit(f"accepted {args}")
    except ValueError:
        pass
# frame statistics from ffmpeg's metadata print
text = "frame:0    pts:1     pts_time:0.0417\nlavfi.signalstats.YAVG=9.5\nframe:1    pts:2     pts_time:0.0833\nlavfi.signalstats.YAVG=3.25\n"
assert M.parse_diff_stats(text) == [(0.0417, 9.5), (0.0833, 3.25)]
assert M.parse_diff_stats(text, 0.05) == [(0.0833, 3.25)]
# unsettled start, a steady stretch, a jumpy stretch, a near-static tail
fps = 24
vals = [30, 2, 40, 1, 25, 3, 35, 2, 20, 9, 30, 4] + [5.0, 5.2, 4.9, 5.1] * 12 + [1, 12, 2, 15, 3, 14] * 4 + [0.3] * 60
diffs = [((i + 1) / fps, v) for i, v in enumerate(vals)]
w = M.pick_window(diffs, 1.5, fps, 0.5)
assert 0.45 <= w["start"] <= 0.55 and w["mean_diff"] > 4.5 and w["spread"] < 0.2, w
# the still tail is steadiest but means the model made a still: it is only picked when nothing moves
w2 = M.pick_window([((i + 1) / fps, 0.3) for i in range(120)], 1.5, fps, 0.5)
assert w2["mean_diff"] < M.STILL_DIFF
assert M.pick_window(diffs[:20], 1.5, fps, 0.5) is None
assert M.parse_peak(["  2147483648  maximum resident set size", "  4294967296  peak memory footprint"]) == 4.0
assert M.parse_peak(["  1073741824  maximum resident set size"]) == 1.0
E
}

test_lv_trim_cuts_records_and_sets_the_clip() {
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "skip: ffmpeg is not installed"; return 0; }
  have_py || return 0
  mk_home; lv_env; mk_project stills
  LTX_MLX_BIN="$ENGINE"; FAKE_ENGINE_FFMPEG=1; export LTX_MLX_BIN FAKE_ENGINE_FFMPEG
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_eq "$(python3 -c "import json;print(json.load(open('$PROJ/takes/s01/clip-1.json'))['frames'])")" 120 "probed frames"
  python3 "$LV" trim --project "$PROJ" --shot s01 --take 1 --start 1 --end 3.4 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^clip=takes/s01/kept-1.mp4$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  frames=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$PROJ/takes/s01/kept-1.mp4")
  [ "$frames" -ge 57 ] && [ "$frames" -le 58 ] || { echo "  kept $frames frames, want 57 or 58"; exit 1; }
  [ -z "$(ffprobe -v error -select_streams a -show_entries stream=codec_type -of csv=p=0 "$PROJ/takes/s01/kept-1.mp4")" ] || { echo "  audio kept"; exit 1; }
  python3 - "$PROJ" <<'E' || exit 1
import json, sys
p = sys.argv[1]
s = json.load(open(p + "/takes/s01/clip-1.json"))
assert s["trim"]["start"] == 1.0 and s["trim"]["end"] == 3.4 and s["trim"]["path"] == "takes/s01/kept-1.mp4", s["trim"]
k = json.load(open(p + "/takes/s01/kept-1.json"))
assert k["source"] == "takes/s01/clip-1.mp4" and k["seconds"] == 2.4 and k["trim"]["start"] == 1.0
d = json.load(open(p + "/shots.json"))
assert d["shots"][0]["status"]["clip"] == "takes/s01/kept-1.mp4"
assert d["shots"][0]["status"]["takes"]["clip"] == ["takes/s01/clip-1.mp4"]
E
  python3 "$LV" trim --project "$PROJ" --shot s01 --take 1 --start 4 > /dev/null 2>&1; assert_eq "$?" 2 "window past the end"
  python3 "$LV" trim --project "$PROJ" --shot s01 --take 1 --start 1 --end 2 > /dev/null 2>&1; assert_eq "$?" 2 "window too short"
  python3 "$LV" trim --project "$PROJ" --shot s01 --take 9 --auto > /dev/null 2>&1; assert_eq "$?" 2 "no such take"
  python3 "$LV" trim --project "$PROJ" --shot s01 --take 1 --auto > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^clip=takes/s01/kept-1-2.mp4$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  # without --take, trim uses the take shot-judge chose (status.clip = clip-<n>); a kept clip there is no take
  python3 "$LV" trim --project "$PROJ" --shot s01 --auto > /dev/null 2> "$HOME/err"; assert_eq "$?" 2 "status.clip is a kept clip"
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["status"]["clip"] = "takes/s01/clip-1.mp4"
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" trim --project "$PROJ" --shot s01 --start 1 --end 3.4 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^clip=takes/s01/kept-1-3.mp4$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  start=$(sed -n 's/^start=//p' "$HOME/res")
  python3 -c "import sys; s=float('$start'); sys.exit(0 if 0.45 <= s <= 2.6 else 1)" || { echo "  auto start $start"; exit 1; }
  assert_file "$PROJ/takes/s01/kept-1.mp4"
}

test_lv_doctor_reports_every_backend() {
  have_py || return 0
  mk_home; lv_env
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  python3 "$LV" doctor > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  for b in ltx-mlx h3 h3-mlx h3-metal parallax kenburns seedvr2 musetalk mmaudio; do
    grep -q "^$b.found=" "$HOME/res" || { echo "  no line for $b"; cat "$HOME/res"; exit 1; }
    grep -q "^$b.refuse_below_gb=" "$HOME/res" || exit 1
  done
  grep -q '^ltx-mlx.found=yes$' "$HOME/res" && grep -q '^ltx-mlx.ok=yes$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q '^ltx-mlx.need_gb=30$' "$HOME/res" || exit 1
  grep -q '^h3-mlx.found=no$' "$HOME/res" && grep -q '^h3.found=no$' "$HOME/res" || exit 1
  grep -q '^parallax.note=Ken Burns is used instead$' "$HOME/res" || exit 1
  grep -q '^memory.free_gb=40.0$' "$HOME/res" || exit 1
  KAITO_MEM_FREE_GB=12 python3 "$LV" doctor --json --backend ltx-mlx > "$HOME/j" || exit 1
  python3 - "$HOME/j" <<'E' || exit 1
import json, sys
d = json.load(open(sys.argv[1]))
assert d["memory"]["free_gb"] == 12.0 and len(d["backends"]) == 1
b = d["backends"][0]
assert b["name"] == "ltx-mlx" and b["found"] is True and b["ok"] is False and b["refuse_below_gb"] == 30.0
E
  LTX_MLX_LOW_RAM=1 python3 "$LV" doctor --backend ltx-mlx | grep -q '^ltx-mlx.need_gb=14$' || { echo "  low-ram need"; exit 1; }
}

test_lv_doctor_checks_comfy_h3_files() {
  have_py || return 0
  mk_home; lv_env; start_fake --have-from "$H3_TEMPLATES" --ram-free-gb 30
  KAITO_FREE_COMFY=0; export KAITO_FREE_COMFY
  python3 "$LV" doctor --backend h3 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^h3.found=yes$' "$HOME/res" && grep -q '^h3.free_gb=30.0$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] && [ "$(log_count /free)" = 0 ] || { echo "  doctor ran or freed something"; exit 1; }
}

test_lv_mps_attention_cap_refuses_big_jobs() {
  have_py || return 0
  mk_home; lv_env; mk_project stills; start_fake --have-from "$H3_TEMPLATES"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3 --size 1536x2752 --seconds 10 --settle 0 > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "corrupts silently" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] || { echo "  submitted anyway"; exit 1; }
  python3 "$LV" i2v --image "$PROJ/takes/s01/still-1.png" --prompt x --license-ok --megapixels 4 --seconds 15 --settle 0 --out-dir "$HOME/o" > /dev/null 2>&1
  assert_eq "$?" 3 "i2v cap"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3 --dry-run > "$HOME/plan" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  python3 -c "import json;t=json.load(open('$HOME/plan'))['takes'][0]['engine']['attention'];assert t['tokens']==37*15*27, t" || exit 1
}

test_lv_takes_with_h3_in_comfy() {
  have_py || return 0
  mk_home; lv_env; mk_project stills; start_fake --have-from "$H3_TEMPLATES"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3 --n 1 --seed 9 --settle 0 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_file "$PROJ/takes/s01/clip-1.mp4"
  grep -q "fake-mp4-bytes" "$PROJ/takes/s01/clip-1.mp4" || exit 1
  grep -q '"name": "still-1.png"' "$FAKELOG" || { echo "  still not uploaded"; exit 1; }
  python3 - "$FAKELOG" "$PROJ" <<'E' || exit 1
import json, sys
p = [json.loads(l) for l in open(sys.argv[1]) if '"/prompt"' in l][0]["prompt"]
assert "lifts the tea bag" in p["cond"]["inputs"]["prompt"], p["cond"]
assert abs(p["fit"]["inputs"]["megapixels"] - 0.3955) < 0.001, p["fit"]
assert p["lora"]["inputs"]["lora_name"] == "H3-PK-Parasyte-Turbo.safetensors" and p["lora"]["inputs"]["strength_model"] == 1.5
assert p["noise"]["inputs"]["noise_seed"] == 9 and p["sigmas"]["inputs"]["steps"] == 8
assert "last_frame" not in p["cond"]["inputs"]
s = json.load(open(sys.argv[2] + "/takes/s01/clip-1.json"))
assert s["backend"] == "h3" and s["license"] == "minimax-h3" and s["steps"] == 8
E
  assert_no "$KAITO_HEAVY_LOCK"
  # first and last frame go to the node's last_frame input; a LoRA ComfyUI does not list is caught before /prompt
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["visual"]["last_frame"] = "bag on the saucer"
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3 --n 1 --last-still takes/s01/still-3.png --settle 0 > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  python3 - "$FAKELOG" <<'E' || exit 1
import json, sys
p = [json.loads(l) for l in open(sys.argv[1]) if '"/prompt"' in l][-1]["prompt"]
assert p["cond"]["inputs"]["last_frame"] == ["last", 0] and p["last"]["inputs"]["image"] == "still-3.png", p.get("last")
E
  n=$(log_count /prompt)
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3 --n 1 --last-still takes/s01/still-3.png --lora other.safetensors --settle 0 > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 4 "unknown LoRA"
  grep -q "other.safetensors" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_eq "$(log_count /prompt)" "$n" "no new prompt"
}

test_lv_h3_step_floor_and_fp8_refusal() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  H3_MLX_BIN="$ENGINE"; export H3_MLX_BIN
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend h3-mlx --steps 4 --dry-run > /dev/null 2> "$HOME/err"; assert_eq "$?" 2 "4 steps"
  grep -q "at least 6 steps" "$HOME/err" || exit 1
  python3 "$LV" i2v --image "$PROJ/takes/s01/still-1.png" --prompt x --steps 4 --license-ok --dry-run > /dev/null 2>&1; assert_eq "$?" 2 "i2v 4 steps"
  start_fake --have-from "$H3_TEMPLATES" --have ltx-fp8.safetensors --have t5xxl_fp16.safetensors
  python3 "$LV" i2v --engine ltx --ltx-checkpoint ltx-fp8.safetensors --image "$PROJ/takes/s01/still-1.png" --prompt x --settle 0 --out-dir "$HOME/o" > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 fp8
  grep -q "fp8" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ "$(log_count /prompt)" = 0 ] || exit 1
}

test_lv_mlx_runs_refuse_low_memory_and_hold_the_lock() {
  have_py || return 0
  mk_home; lv_env; mk_project stills
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  KAITO_MEM_FREE_GB=4 python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 > /dev/null 2> "$HOME/err"; rc=$?
  assert_eq "$rc" 3 exit
  grep -q "4.0 GB free of 48.0 GB" "$HOME/err" && grep -q "needs 30.0 GB" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  [ ! -s "$FAKE_ENGINE_LOG" ] || { echo "  engine ran"; exit 1; }
  assert_no "$KAITO_HEAVY_LOCK"
  # a held lock makes it wait, then give up
  mkdir "$KAITO_HEAVY_LOCK"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 --lock-timeout 1 > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "lock timeout"
  [ -d "$KAITO_HEAVY_LOCK" ] || { echo "  removed a lock it does not own"; exit 1; }
  # a lock left by a dead process is taken over; one marked check-comfy is not
  sh -c 'exit 0' & dead=$!; wait $dead
  echo "$dead" > "$KAITO_HEAVY_LOCK/pid"
  : > "$KAITO_HEAVY_LOCK/check-comfy"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 --lock-timeout 1 > /dev/null 2>&1; assert_eq "$?" 3 "check-comfy kept"
  rm "$KAITO_HEAVY_LOCK/check-comfy"
  python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 --lock-timeout 5 > /dev/null 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q "stale heavy-model lock" "$HOME/err" || exit 1
  assert_no "$KAITO_HEAVY_LOCK"
  assert_file "$PROJ/takes/s01/clip-1.mp4"
  # an engine that fails: exit 1, no take, no status change, lock released
  FAKE_ENGINE_FAIL=1 python3 "$LV" takes --project "$PROJ" --shot s01 --backend ltx-mlx --n 1 > /dev/null 2> "$HOME/err"; assert_eq "$?" 1 "engine failure"
  assert_no "$PROJ/takes/s01/clip-2.mp4"
  assert_no "$KAITO_HEAVY_LOCK"
  assert_eq "$(shot_field s01 'len(s["status"]["takes"]["clip"])')" 1 "status after failure"
}

test_lv_lipsync_with_ltx_audio_to_video() {
  command -v ffmpeg >/dev/null 2>&1 || { echo "skip: ffmpeg is not installed"; return 0; }
  have_py || return 0
  mk_home; lv_env; mk_project stills
  mkdir -p "$PROJ/voice"
  ffmpeg -v error -y -f lavfi -i "sine=frequency=220:duration=10" "$PROJ/voice/voice.wav" || exit 1
  python3 "$LV" lipsync --project "$PROJ" --shot s01 > /dev/null 2>&1; assert_eq "$?" 4 "ltx not installed"
  python3 "$LV" lipsync --project "$PROJ" --shot s01 --engine musetalk > /dev/null 2>&1; assert_eq "$?" 4 "musetalk not installed"
  LTX_MLX_BIN="$ENGINE"; export LTX_MLX_BIN
  python3 "$LV" lipsync --project "$PROJ" --shot s02 --seed 3 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^s02.take=takes/s02/clip-1.mp4$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  python3 - "$FAKE_ENGINE_LOG" "$PROJ" <<'E' || exit 1
import json, sys
args = open(sys.argv[1]).read().split("----\n")[0].split("\n")
assert args[0] == "a2v" and args[args.index("--frames") + 1] == "89" and "--distilled" in args, args
assert args[args.index("--audio") + 1].endswith("voice-slice.wav")
s = json.load(open(sys.argv[2] + "/takes/s02/clip-1.json"))
assert s["lipsync"]["start"] == 2.4 and s["lipsync"]["end"] == 6.0 and s["lipsync"]["engine"] == "ltx-mlx", s["lipsync"]
d = json.load(open(sys.argv[2] + "/shots.json"))
assert d["shots"][1]["status"]["takes"]["clip"] == ["takes/s02/clip-1.mp4"]
E
  # LTX refuses audio shorter than its 8k+1 frame grid (a real run failed on 4.9 s for 121 frames), so the
  # 3.6 s slice is padded with silence to cover 89 frames (3.708 s) plus slack, and the speech is not stretched.
  python3 - "$TESTS_DIR/../local-video/scripts" "$PROJ/voice/voice.wav" "$HOME/slice.wav" <<'E' || exit 1
import subprocess, sys
sys.path.insert(0, sys.argv[1]); import lv_media
lv_media.extract_wav(sys.argv[2], sys.argv[3], 2.4, 3.6, pad_to=89 / 24 + 0.2)
d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", sys.argv[3]],
                         capture_output=True, text=True).stdout)
assert abs(d - (89 / 24 + 0.2)) < 0.02, d
v = subprocess.run(["ffmpeg", "-v", "info", "-ss", "3.7", "-i", sys.argv[3], "-af", "volumedetect", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
assert "max_volume: -91" in v or "max_volume: -inf" in v, v[-300:]  # the tail is silence
E
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["line_id"] = None
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" lipsync --project "$PROJ" --shot s01 > /dev/null 2>&1; assert_eq "$?" 3 "no speech"
}

test_lv_sound_keeps_or_strips_clip_audio() {
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "skip: ffmpeg is not installed"; return 0; }
  have_py || return 0
  mk_home; lv_env; mk_project stills
  ffmpeg -v error -y -f lavfi -i "testsrc2=size=64x112:rate=24:duration=2" -f lavfi -i "sine=frequency=440:duration=2" \
    -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$PROJ/takes/s01/kept-1.mp4" || exit 1
  ffmpeg -v error -y -f lavfi -i "testsrc2=size=64x112:rate=24:duration=2" -c:v libx264 -pix_fmt yuv420p "$PROJ/takes/s02/kept-1.mp4" || exit 1
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1]))
d["shots"][0]["audio"]["keep_clip_audio"] = True; d["shots"][0]["status"]["clip"] = "takes/s01/kept-1.mp4"
d["shots"][1]["audio"]["keep_clip_audio"] = True; d["shots"][1]["status"]["clip"] = "takes/s02/kept-1.mp4"
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" sound --project "$PROJ" > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^s01.sound=clip$' "$HOME/res" && grep -q '^s01.audio=audio/s01.wav$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q '^s02.sound=none$' "$HOME/res" || exit 1
  assert_eq "$(ffprobe -v error -show_entries stream=codec_name,sample_rate -of csv=p=0 "$PROJ/audio/s01.wav")" "pcm_s16le,48000" wav
  cp "$PROJ/audio/s01.wav" "$HOME/a1"
  # MMAudio fills the silent clip; the kept file is never replaced
  mkdir "$HOME/mma"; : > "$HOME/mma/demo.py"
  MMAUDIO_DIR="$HOME/mma"; MMAUDIO_PYTHON="$ENGINE"; export MMAUDIO_DIR MMAUDIO_PYTHON
  python3 "$LV" sound --project "$PROJ" --mmaudio > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^s01.sound=exists$' "$HOME/res" && grep -q '^s02.sound=mmaudio$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  cmp -s "$HOME/a1" "$PROJ/audio/s01.wav" || { echo "  s01.wav replaced"; exit 1; }
  assert_file "$PROJ/audio/s02.wav"
  grep -q -- "--skip_video_composite" "$FAKE_ENGINE_LOG" && grep -q "quiet office" "$FAKE_ENGINE_LOG" || { cat "$FAKE_ENGINE_LOG"; exit 1; }
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1])); d["shots"][0]["audio"]["keep_clip_audio"] = False
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" sound --project "$PROJ" --shot s01 | grep -q '^s01.sound=stripped$' || exit 1
}

test_lv_upscale_project_only_judged_clips() {
  have_py || return 0
  mk_home; lv_env; mk_project stills; start_fake --have-from "$H3_TEMPLATES"
  FFPROBE_BIN=/nonexistent/ffprobe; export FFPROBE_BIN
  printf 'clip' > "$PROJ/takes/s01/kept-1.mp4"; printf 'clip' > "$PROJ/takes/s02/kept-1.mp4"
  printf '{"shot_id": "s01", "kind": "clip", "model": "m", "seconds": 2.4, "frames": 58, "trim": {"start": 1, "end": 3.4}}\n' > "$PROJ/takes/s01/kept-1.json"
  python3 - "$PROJ/shots.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1]))
d["shots"][0]["status"].update({"clip": "takes/s01/kept-1.mp4", "verdict": "ship", "stage": "judged"})
d["shots"][1]["status"].update({"clip": "takes/s02/kept-1.mp4", "verdict": "hold", "stage": "judged"})
json.dump(d, open(sys.argv[1], "w"), ensure_ascii=False, indent=2)
E
  python3 "$LV" upscale --project "$PROJ" --shot s02 --settle 0 > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "hold verdict"
  python3 "$LV" upscale --project "$PROJ" --chunk 8 --settle 0 > /dev/null 2>&1; assert_eq "$?" 2 "chunk rule"
  python3 "$LV" upscale --project "$PROJ" --settle 0 > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^s01.clip=takes/s01/up-1.mp4$' "$HOME/res" && grep -q '^s02.skipped=verdict hold$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  python3 - "$FAKELOG" "$PROJ" <<'E' || exit 1
import json, sys
p = [json.loads(l) for l in open(sys.argv[1]) if '"/prompt"' in l]
assert len(p) == 1
g = p[0]["prompt"]
assert g["unet"]["inputs"]["unet_name"] == "seedvr2_3b_int8_convrot.safetensors"  # 3B is the default
assert g["post"]["inputs"]["color_correction_method"] == "lab"
c = g["chunk"]["inputs"]["chunking_mode.frames_per_chunk"]; assert c >= 5 and (c - 1) % 4 == 0, c
d = json.load(open(sys.argv[2] + "/shots.json"))
assert d["shots"][0]["status"]["clip"] == "takes/s01/up-1.mp4" and d["shots"][0]["status"]["stage"] == "judged"
assert d["shots"][1]["status"]["clip"] == "takes/s02/kept-1.mp4"
s = json.load(open(sys.argv[2] + "/takes/s01/up-1.json"))
assert s["upscale"]["model"] == "seedvr2-3b" and s["source"] == "takes/s01/kept-1.mp4" and s["trim"]["start"] == 1
E
  python3 "$LV" upscale --video "$PROJ/takes/s01/kept-1.mp4" --chunk 8 --dry-run > /dev/null 2>&1; assert_eq "$?" 2 "chunk rule, one clip"
  python3 "$LV" upscale --video "$PROJ/takes/s01/kept-1.mp4" --model 3b --color wavelet --dry-run > "$HOME/plan" || exit 1
  grep -q '"template": "seedvr2_3b_upscale.json"' "$HOME/plan" && grep -q '"color": "wavelet"' "$HOME/plan" || { cat "$HOME/plan"; exit 1; }
}

test_lv_bench_writes_a_table() {
  have_py || return 0
  mk_home; lv_env
  LTX_MLX_BIN="$ENGINE"; FFMPEG_BIN="$ENGINE"; FFPROBE_BIN=/nonexistent/ffprobe; export LTX_MLX_BIN FFMPEG_BIN FFPROBE_BIN
  printf 'png' > "$HOME/still.png"
  python3 "$LV" bench --still "$HOME/still.png" --backends ltx-mlx,kenburns,h3-mlx --out-dir "$HOME/bench" > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q "^bench=$HOME/bench/bench.json$" "$HOME/res" || { cat "$HOME/res"; exit 1; }
  python3 - "$HOME/bench/bench.json" <<'E' || exit 1
import json, sys
t = json.load(open(sys.argv[1]))
r = {x["backend"]: x for x in t["results"]}
assert r["ltx-mlx"]["ok"] is True and isinstance(r["ltx-mlx"]["seconds"], float) and r["ltx-mlx"]["size"] == [512, 896]
assert r["kenburns"]["ok"] is True and r["h3-mlx"]["installed"] is False
assert t["machine"]["total_gb"] == 48.0 and "peak_gb" in r["ltx-mlx"]
E
  python3 "$LV" bench --still "$HOME/still.png" --backends ltx-mlx --out "$HOME/bench/bench.json" --out-dir "$HOME/bench2" > /dev/null 2>&1; assert_eq "$?" 3 "never overwrite the table"
  assert_no "$HOME/bench2"
}
