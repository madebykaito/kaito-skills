#!/bin/sh
# Test helpers. Source from a *.test.sh. Never touches the real home.
TESTS_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(dirname "$TESTS_DIR")"
IS_WIN=0
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) IS_WIN=1 ;; esac
# Fixtures made with ln -s must be real symlinks on Windows, not Git Bash's default copies.
[ "$IS_WIN" = 0 ] || { MSYS="${MSYS:-} winsymlinks:native"; export MSYS; }
# JSON arguments to node keep their /paths (setup sets the same).
[ "$IS_WIN" = 0 ] || { MSYS2_ARG_CONV_EXCL='";[;{'; export MSYS2_ARG_CONV_EXCL; }
# skip_on_win "<why>": end this test early on Windows, with the reason in the log.
skip_on_win() { [ "$IS_WIN" = 1 ] || return 1; echo "skip: $1 (Windows)"; }

mk_home() {
  HOME="$(mktemp -d)"
  KAITO_HOME="$HOME/.kaito"
  PATH="$TESTS_DIR/stubs:$PATH"
  export HOME KAITO_HOME PATH
  unset CODEX_HOME XDG_CONFIG_HOME KAITO_ANSWERS  # inherited values would point setup at real config
  unset TRELLO_KEY TRELLO_TOKEN PLANE_API_KEY PLANE_WORKSPACE PLANE_BASE_URL KAITO_TASKS_MANAGER KAITO_PLANE_PAGES
  unset LINEAR_API_KEY KAITO_LINEAR_PAGES
  # ~/.kaito/media.env exported in the shell would point tests at real engines
  unset JUDGE_PYTHON IDENTITY_PYTHON WHISPER_CPP WHISPER_MODEL MLX_AUDIO_PYTHON LTX_MLX_BIN LTX_MLX_MODEL
  KAITO_TRELLO_API=http://127.0.0.1:1; export KAITO_TRELLO_API  # fail closed: no test may reach real Trello
  KAITO_PLANE_API=http://127.0.0.1:1; export KAITO_PLANE_API    # nor real Plane
  KAITO_LINEAR_API=http://127.0.0.1:1; export KAITO_LINEAR_API  # nor real Linear
  OLLAMA_HOST=http://127.0.0.1:1; export OLLAMA_HOST          # nor real Ollama
}

fixture_approve() {
  KAITO_TEST_APPROVAL=1 node "$REPO/ops/business/scripts/kaito-approve.mjs" "$1" --digest "$2"
}

# mv_shim <dir>: put an mv in <dir> that fails on purpose, for rename-failure tests. Put <dir> first on PATH for the
# command under test. KAITO_MV_FAIL_NTH=<n> fails only the nth call (counted in <dir>/count); KAITO_MV_FAIL_TO=<glob>
# fails every rename whose target matches; with neither set every rename fails. Other calls run the real mv.
mv_shim() {
  mkdir -p "$1" || exit 1
  cat > "$1/mv" <<EOF
#!/bin/sh
for t; do :; done
n=\$(( \$(cat "$1/count" 2>/dev/null || echo 0) + 1 )); echo "\$n" > "$1/count"
if [ -n "\${KAITO_MV_FAIL_NTH:-}" ]; then [ "\$n" != "\$KAITO_MV_FAIL_NTH" ] || exit 1
elif [ -n "\${KAITO_MV_FAIL_TO:-}" ]; then case "\$t" in \$KAITO_MV_FAIL_TO) exit 1 ;; esac
else exit 1; fi
exec $(command -v mv) "\$@"
EOF
  chmod +x "$1/mv"
}

assert_eq() { [ "$1" = "$2" ] || { echo "  not equal: '$1' vs '$2' ($3)"; exit 1; }; }
assert_file() { [ -e "$1" ] || { echo "  missing: $1"; exit 1; }; }
assert_no() { [ ! -e "$1" ] && [ ! -L "$1" ] || { echo "  should not exist: $1"; exit 1; }; }

# wait_for_server <port-file> <pid> <name> <log-file>
wait_for_server() {
  local deadline
  deadline=$(($(date +%s) + 30))
  while [ ! -s "$1" ]; do
    if ! kill -0 "$2" 2>/dev/null || [ "$(date +%s)" -ge "$deadline" ]; then
      echo "  $3 did not start" >&2
      cat "$4" >&2
      exit 1
    fi
    sleep 0.1
  done
}

assert_link() {
  [ -L "$1" ] || { echo "  not a symlink: $1"; exit 1; }
  case "$(readlink "$1")" in "$2"*) ;; *) echo "  link $1 -> $(readlink "$1"), want prefix $2"; exit 1;; esac
}
