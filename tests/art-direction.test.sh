#!/bin/sh
. "$(dirname "$0")/lib.sh"
AD="$REPO/studio/art-direction/scripts/art_direction.py"
FIX="$REPO/tests/fixtures/reel"

need_py() { command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 1; }; }
ad() { python3 "$AD" "$@"; }
mk_project() { P="$(mktemp -d)/reel"; mkdir -p "$P"; cp "$FIX"/*.json "$P/"; }
edit() { python3 -c "import json,sys
f=sys.argv[1]; d=json.load(open(f,encoding='utf-8'))
exec(sys.argv[2])
open(f,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')" "$@"; }
json() { python3 -c "import json,sys;v=json.load(open(sys.argv[1],encoding='utf-8'))
for k in sys.argv[2].split('.'): v=v[int(k)] if k.isdigit() else v[k]
print(json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v)" "$@"; }
png() { printf 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==' | { base64 -d 2>/dev/null || base64 -D; } > "$1"; }

# fake_chrome <path>: writes a 1x1 PNG where --screenshot=<file> says and copies the page to $FAKE_PAGES.
fake_chrome() {
  mkdir -p "$(dirname "$1")"
  cat > "$1" <<'EOF'
#!/usr/bin/env python3
import base64, os, sys
png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
out = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--screenshot=")][0]
open(out, "wb").write(png)
page = sys.argv[-1]
d = os.environ.get("FAKE_PAGES")
if d and page.startswith("file://"):
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, os.path.basename(page[7:]) + ".txt"), "w", encoding="utf-8").write(open(page[7:], encoding="utf-8").read())
    open(os.path.join(d, "args.txt"), "w").write(" ".join(sys.argv[1:]))
EOF
  chmod +x "$1"
}

test_fixture_look_validates() {
  mk_home; need_py || return 0; mk_project
  ad validate --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "^look=ok" "$P/out" || exit 1
  grep -q "^contrast_accent_dominant=3.7" "$P/out" || { cat "$P/out"; exit 1; }
  grep -q "^warning=" "$P/out" && { cat "$P/out"; exit 1; }
  ad validate >/dev/null 2>&1; assert_eq "$?" 2 usage
}

test_validate_reports_each_broken_field() {
  mk_home; need_py || return 0
  for case in \
    "d['palette']['accent']='C8553D'|look.palette.accent" \
    "d['palette']['neutrals']=['#12345']|look.palette.neutrals" \
    "d['type']['caption_px']=40|two sizes only" \
    "d['type']['heading_px']=40|heading_px must be larger" \
    "d['grade']['grain']=1.5|look.grade.grain" \
    "d['style_text']='x'*901|at most 900" \
    "d['style_text']='A perfect cup on a desk'|banned word 'perfect'" \
    "d['safe_zone']['bottom']=2000|look.safe_zone" \
    "d['safe_zone']['side']=600|look.safe_zone.side" \
    "d['caption']['max_lines']=3|look.caption.max_lines" \
    "d['market']['local_truth']=[]|local_truth" \
    "d['banned']='perfect'|look.banned" \
    "d['camera']['line']=''|look.camera.line"; do
    code=${case%%|*}; want=${case#*|}
    mk_project; edit "$P/look.json" "$code"
    ad validate --project "$P" > "$P/out" 2>&1; rc=$?
    assert_eq "$rc" 1 "exit for $code"
    grep "^error: " "$P/out" | grep -qF "$want" || { echo "  no '$want' for $code"; cat "$P/out"; exit 1; }
  done
}

test_low_contrast_and_perfection_words_warn() {
  mk_home; need_py || return 0; mk_project
  edit "$P/look.json" "d['palette']['accent']='#E8DCCB'; d['style_text']='Stunning creamy bokeh on a desk'; d['banned']=['flawless']"
  ad validate --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "^warning=accent #E8DCCB on dominant #F3EDE2 is 1\.[0-9]*:1, under 3:1" "$P/out" || { cat "$P/out"; exit 1; }
  grep -q "^warning=style_text uses the perfection word 'stunning'" "$P/out" || { cat "$P/out"; exit 1; }
  grep -q "creamy bokeh" "$P/out" || exit 1
  # safe_zone.top and bottom bound faces and on-screen text; captions sit below bottom
  mk_project; edit "$P/look.json" "d['caption']['y']=1000"
  ad validate --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "^warning=caption y 1000 is above safe_zone.bottom 1248" "$P/out" || { cat "$P/out"; exit 1; }
}

test_prompts_per_shot() {
  mk_home; need_py || return 0; mk_project
  ad prompts --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  assert_eq "$(grep -c '^shot=' "$P/out")" 3 "one block per shot"
  grep -q "^camera=35mm lens, Kodak Portra 400, natural grain$" "$P/out" || exit 1
  grep -q "^block=Subject on the left third of the frame. Keep the top quarter of the frame clean" "$P/out" || { cat "$P/out"; exit 1; }
  grep -q "^block=Subject in the centre of the frame. Light: soft window light with a cast shadow, from the left." "$P/out" || { cat "$P/out"; exit 1; }
  grep -q "real desk clutter. No text, letters, logos or watermarks in the image.$" "$P/out" || exit 1
  ad prompts --project "$P" --shot s03 > "$P/out" || exit 1
  grep -q "^text_zone=bottom$" "$P/out" && grep -q "^subject_position=right_third$" "$P/out" || exit 1
  ad prompts --project "$P" --shot s09 >/dev/null 2>&1; assert_eq "$?" 1 "unknown shot"
  edit "$P/look.json" "d['grade']['grain']=2"
  ad prompts --project "$P" >/dev/null 2>&1; assert_eq "$?" 1 "invalid look"
}

test_sheet_registers_images() {
  mk_home; need_py || return 0; mk_project
  png "$HOME/front.png"; printf 'jpeg-bytes' > "$HOME/side.jpg"
  ad sheet --project "$P" --id c1 --images "$HOME/front.png" "$HOME/side.jpg" --roles front side \
    --traits "woman in her thirties, short black hair, green cotton kurta" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  assert_file "$P/sheets/c1.png"; assert_file "$P/sheets/c1-2.jpg"
  cmp -s "$HOME/front.png" "$P/sheets/c1.png" || exit 1
  assert_eq "$(json "$P/sheets/c1.json" primary)" sheets/c1.png primary
  assert_eq "$(json "$P/sheets/c1.json" images.1.role)" side role
  assert_eq "$(json "$P/sheets/c1.json" images.1.path)" sheets/c1-2.jpg path
  assert_eq "$(json "$P/sheets/c1.json" kind)" character kind
  want=$(python3 -c "import hashlib;print(hashlib.sha256(open('$HOME/front.png','rb').read()).hexdigest())")
  assert_eq "$(json "$P/sheets/c1.json" images.0.sha256)" "$want" hash
  grep -q "short black hair" "$P/sheets/c1.json" || exit 1
  # never overwritten
  ad sheet --project "$P" --id c1 --images "$HOME/front.png" --traits x > "$P/out" 2>&1; assert_eq "$?" 3 "exists"
  grep -q "already exists" "$P/out" || exit 1
  ad sheet --project "$P" --id packshot --kind product --images "$HOME/side.jpg" --traits "pack" >/dev/null 2>&1; assert_eq "$?" 1 "first not png"
  assert_no "$P/sheets/packshot.json"
  ad sheet --project "$P" --id ../x --images "$HOME/front.png" --traits x >/dev/null 2>&1; assert_eq "$?" 2 "unsafe id"
  ad sheet --project "$P" --id c2 --images "$HOME/front.png" --roles a b --traits x >/dev/null 2>&1; assert_eq "$?" 2 "roles count"
  ad sheet --project "$P" --id c3 --images "$HOME/nope.png" --traits x >/dev/null 2>&1; assert_eq "$?" 1 "missing image"
}

test_board_with_fake_chrome() {
  mk_home; need_py || return 0; mk_project
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; FAKE_PAGES="$HOME/pages"; export CHROME FAKE_PAGES
  png "$HOME/front.png"
  ad sheet --project "$P" --id c1 --images "$HOME/front.png" --traits "short black hair" >/dev/null || exit 1
  ad board --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  assert_file "$P/sheets/look-board.png"
  grep -q "^images=1$" "$P/out" || { cat "$P/out"; exit 1; }
  page="$HOME/pages/look-board.html.txt"
  for s in '#F3EDE2' '#2F4A3A' '#C8553D' '#1E1E1C' "Hind Siliguri" "font-size:96px" "font-size:56px" "Lumen Tea" "sheets/c1.png" "a Kolkata office desk"; do
    grep -qF "$s" "$page" || { echo "  page lacks $s"; exit 1; }
  done
  grep -q -- "--window-size=1080,1920" "$HOME/pages/args.txt" || exit 1
  ad board --project "$P" > "$P/out" 2>&1 || exit 1
  assert_file "$P/sheets/look-board-2.png"
  grep -q "^images=1$" "$P/out" || { echo "  board included an old board"; exit 1; }
}

test_board_chrome_missing_or_failing() {
  mk_home; need_py || return 0; mk_project
  CHROME="$HOME/nope/chrome" ad board --project "$P" > "$P/out" 2>&1; assert_eq "$?" 4 "no chrome"
  grep -q "CHROME" "$P/out" || exit 1
  mkdir -p "$HOME/bin"; printf '#!/bin/sh\nexit 1\n' > "$HOME/bin/chrome"; chmod +x "$HOME/bin/chrome"
  CHROME="$HOME/bin/chrome" ad board --project "$P" > "$P/out" 2>&1; assert_eq "$?" 1 "chrome failed"
  assert_no "$P/sheets/look-board.png"
}
