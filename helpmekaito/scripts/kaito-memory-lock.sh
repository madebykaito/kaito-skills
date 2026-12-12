# Sourced by writers of the memory files. memory_lock <folder> takes "<folder>/.lock" (a mkdir lock) and records
# "<pid> <host> <epoch seconds>" in its owner file. Returns 73 when the folder is not writable, 74 when busy.
# A lock is broken, with a notice on stderr, when it is older than KAITO_LOCK_STALE seconds (default 60; a write takes
# well under a second) or when its pid is gone on this host. A lock with no host (an older kaito) is judged by age only.
memory_unlock() {
  [ "$(sed -n '1s/ .*//p' "$memory_lock_dir/owner" 2>/dev/null)" = "$$" ] || return 0
  rm "$memory_lock_dir/owner" && rmdir "$memory_lock_dir"
}

memory_lock_host() { uname -n 2>/dev/null | tr ' ' '-'; }

# memory_lock_stale <lock dir>: prints why the lock may be broken, or fails when it is live.
memory_lock_stale() {
  ml_o=$(sed -n 1p "$1/owner" 2>/dev/null) || ml_o=""
  ml_pid=${ml_o%% *}; ml_r=${ml_o#"$ml_pid"}; ml_r=${ml_r# }; ml_host=${ml_r%% *}; ml_at=${ml_r#"$ml_host"}; ml_at=${ml_at# }
  ml_max=${KAITO_LOCK_STALE:-60}
  case "$ml_at" in ""|*[!0-9]*)
    # no time recorded: the owner file's age, or the folder's when the owner file was never written
    [ -n "$(find "$1" -prune -mmin +$(( (ml_max + 59) / 60 )) 2>/dev/null)" ] || [ -n "$(find "$1/owner" -mmin +$(( (ml_max + 59) / 60 )) 2>/dev/null)" ] || return 1
    echo "pid ${ml_pid:-unknown}, older than ${ml_max}s"; return 0 ;;
  esac
  ml_age=$(( $(date +%s) - ml_at ))
  [ "$ml_age" -le "$ml_max" ] || { echo "pid $ml_pid on $ml_host, ${ml_age}s old"; return 0; }
  case "$ml_pid" in ""|*[!0-9]*) return 1 ;; esac
  [ "$ml_host" = "$(memory_lock_host)" ] && ! kill -0 "$ml_pid" 2>/dev/null || return 1
  echo "pid $ml_pid on $ml_host has exited"
}

memory_lock() {
  [ -w "$1" ] || return 73
  memory_lock_dir="$1/.lock"
  memory_lock_wait=0
  until mkdir "$memory_lock_dir" 2>/dev/null; do
    [ -w "$1" ] || return 73
    [ -e "$memory_lock_dir" ] || [ -d "$1" ] || return 1
    if memory_lock_why=$(memory_lock_stale "$memory_lock_dir"); then
      # move it aside first: of two writers breaking the same lock, only one rename succeeds.
      # shortcut: a writer that took the lock between the check and the rename loses it; the window is a few ms.
      if mv "$memory_lock_dir" "$memory_lock_dir.stale.$$" 2>/dev/null; then
        rm -rf "$memory_lock_dir.stale.$$"
        echo "kaito-mem: removed a stale memory lock ($memory_lock_why)" >&2
        continue
      fi
    fi
    memory_lock_wait=$((memory_lock_wait + 1))
    [ "$memory_lock_wait" -lt 21 ] || return 74
    sleep 0.1
  done
  if ! printf '%s %s %s\n' "$$" "$(memory_lock_host)" "$(date +%s)" > "$memory_lock_dir/owner"; then
    rm -f "$memory_lock_dir/owner"
    rmdir "$memory_lock_dir"
    return 1
  fi
  trap 'memory_unlock || :' EXIT
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
}
