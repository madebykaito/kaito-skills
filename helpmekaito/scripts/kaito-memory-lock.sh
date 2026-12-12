# Sourced by writers of the memory files. memory_lock <folder> takes "<folder>/.lock" (a mkdir lock) and records
# "<pid> <host> <epoch seconds> <token>" in its owner file. Returns 73 when the folder is not writable, 74 when busy.
# memory_lock_held checks that the lock still carries this writer's token: call it right before each rename, and stop
# with 74 when it fails, so a writer whose lock was broken never overwrites a later write.
# A lock is broken, with a notice on stderr, only when it is left over: on this host when its pid has exited (never
# while the pid runs, however old), from another host or with no host (an older kaito) when it is older than
# KAITO_LOCK_STALE seconds (default 300: a write takes well under a second, a synced folder can lag for minutes).
# KAITO_LOCK_HOST names this host instead of uname -n (tests that act as two machines).
memory_lock_token=""

memory_unlock() {
  memory_lock_held || return 0
  rm "$memory_lock_dir/owner" && rmdir "$memory_lock_dir"
}

memory_lock_host() { if [ -n "${KAITO_LOCK_HOST:-}" ]; then printf %s "$KAITO_LOCK_HOST"; else uname -n 2>/dev/null | tr ' ' '-'; fi; }

# memory_lock_held: the lock's owner file still names this writer's token.
memory_lock_held() {
  [ -n "$memory_lock_token" ] || return 1
  ml_l=""; { IFS= read -r ml_l < "$memory_lock_dir/owner"; } 2>/dev/null || :
  [ "${ml_l##* }" = "$memory_lock_token" ]
}

# memory_lock_stale <lock dir>: prints why the lock may be broken, or fails when it is live.
memory_lock_stale() {
  ml_o=$(sed -n 1p "$1/owner" 2>/dev/null) || ml_o=""
  ml_pid=${ml_o%% *}; ml_r=${ml_o#"$ml_pid"}; ml_r=${ml_r# }; ml_host=${ml_r%% *}; ml_at=${ml_r#"$ml_host"}; ml_at=${ml_at# }; ml_at=${ml_at%% *}
  ml_max=${KAITO_LOCK_STALE:-300}
  case "$ml_pid" in *[!0-9]*) ml_pid="" ;; esac
  if [ -n "$ml_pid" ] && [ -n "$ml_host" ] && [ "$ml_host" = "$(memory_lock_host)" ]; then
    ! kill -0 "$ml_pid" 2>/dev/null || return 1  # a running writer on this host keeps its lock
    echo "pid $ml_pid on $ml_host has exited"; return 0
  fi
  case "$ml_at" in ""|*[!0-9]*)
    # no time recorded: the owner file's age, or the folder's when the owner file was never written
    [ -n "$(find "$1" -prune -mmin +$(( (ml_max + 59) / 60 )) 2>/dev/null)" ] || [ -n "$(find "$1/owner" -mmin +$(( (ml_max + 59) / 60 )) 2>/dev/null)" ] || return 1
    echo "pid ${ml_pid:-unknown}, older than ${ml_max}s"; return 0 ;;
  esac
  ml_age=$(( $(date +%s) - ml_at ))
  [ "$ml_age" -gt "$ml_max" ] || return 1
  echo "pid ${ml_pid:-unknown} on ${ml_host:-an unknown host}, ${ml_age}s old"
}

memory_lock() {
  [ -w "$1" ] || return 73
  memory_lock_dir="$1/.lock"
  memory_lock_wait=0
  until mkdir "$memory_lock_dir" 2>/dev/null; do
    [ -w "$1" ] || return 73
    [ -e "$memory_lock_dir" ] || [ -d "$1" ] || return 1
    ml_seen=$(sed -n 1p "$memory_lock_dir/owner" 2>/dev/null) || ml_seen=""
    if memory_lock_why=$(memory_lock_stale "$memory_lock_dir"); then
      # Move it aside under a name of our own, then check that what moved is the lock judged stale. A fresh lock
      # taken in between goes back, or, when another lock is already there, is removed: its writer then fails
      # memory_lock_held and stops with 74 instead of writing.
      ml_g="$memory_lock_dir.stale.$$"
      if mv "$memory_lock_dir" "$ml_g" 2>/dev/null; then
        if [ "$(sed -n 1p "$ml_g/owner" 2>/dev/null)" = "$ml_seen" ]; then
          rm -rf "$ml_g"
          echo "kaito-mem: removed a stale memory lock ($memory_lock_why)" >&2
        elif [ -e "$memory_lock_dir" ] || ! mv "$ml_g" "$memory_lock_dir" 2>/dev/null; then
          rm -rf "$ml_g"
        fi
        continue
      fi
    fi
    memory_lock_wait=$((memory_lock_wait + 1))
    [ "$memory_lock_wait" -lt 21 ] || return 74
    sleep 0.1
  done
  memory_lock_token="$$-$(date +%s)-$(od -An -N6 -tx1 /dev/urandom 2>/dev/null | tr -d ' \n')"
  if ! printf '%s %s %s %s\n' "$$" "$(memory_lock_host)" "$(date +%s)" "$memory_lock_token" > "$memory_lock_dir/owner"; then
    rm -f "$memory_lock_dir/owner"
    rmdir "$memory_lock_dir"
    memory_lock_token=""
    return 1
  fi
  trap 'memory_unlock || :' EXIT
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
}
