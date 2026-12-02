#!/usr/bin/env bash

WATCH_DIR="/home/ken/ShaolinOnline/working/ChatGPT_Exchange"
LOG_FILE="$WATCH_DIR/Index/github_autosync.log"

DEBOUNCE=60
MIN_PUSH_INTERVAL=300

cd "$WATCH_DIR" || exit 1

log() {
    echo "[$(date '+%F %T')] $*" | tee -a "$LOG_FILE"
}

if [ ! -d .git ]; then
    log "ERROR: Git repository not found"
    exit 1
fi

if ! command -v inotifywait >/dev/null 2>&1; then
    log "ERROR: inotify-tools not installed"
    exit 1
fi

git check-ignore -q Index/github_autosync.log 2>/dev/null || {
    echo "Index/github_autosync.log" >> .gitignore
}

LAST_PUSH=0

log "GitHub AutoSync started"
log "Debounce: ${DEBOUNCE}s"
log "Minimum Push Interval: ${MIN_PUSH_INTERVAL}s"

inotifywait -m -r \
    --exclude '(^|/)\.git(/|$)|Index/github_autosync\.log$' \
    -e close_write,moved_to,create,delete,delete_self,move \
    --format '%e %w%f' "$WATCH_DIR" |
while IFS= read -r event; do

    log "Detected: $event"

    # Wait until no new filesystem events for 60 seconds
    while IFS= read -r -t "$DEBOUNCE" next_event; do
        event="$next_event"
        log "Detected: $event"
    done

    NOW=$(date +%s)
    WAIT=$((MIN_PUSH_INTERVAL - (NOW - LAST_PUSH)))

    if [ "$WAIT" -gt 0 ]; then
        log "Waiting ${WAIT}s before Push"
        sleep "$WAIT"
    fi

    git add -A

    if git diff --cached --quiet; then
        log "No changes to commit"
        continue
    fi

    if ! git commit -m "AutoSync: $(date '+%Y-%m-%d %H:%M:%S')"; then
        log "ERROR: Commit failed"
        continue
    fi

    SUCCESS=0

    for DELAY in 0 60 300 900; do
        if [ "$DELAY" -gt 0 ]; then
            log "Retrying Push in ${DELAY}s"
            sleep "$DELAY"
        fi

        if git push origin main; then
            log "SUCCESS: GitHub synchronized"
            LAST_PUSH=$(date +%s)
            SUCCESS=1
            break
        fi
    done

    if [ "$SUCCESS" -eq 0 ]; then
        log "ERROR: Push failed after retries; commit remains local"
    fi

done
