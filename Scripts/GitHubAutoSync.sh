#!/usr/bin/env bash

WATCH_DIR="/home/ken/ShaolinOnline/working/ChatGPT_Exchange"
LOG_FILE="$WATCH_DIR/Index/github_autosync.log"
TMP_FILE="$WATCH_DIR/tmpresult.txt"

DEBOUNCE=60
TMP_DEBOUNCE=15
MIN_PUSH_INTERVAL=300

cd "$WATCH_DIR" || exit 1

log() {
    echo "[$(date '+%F %T')] $*" >> "$LOG_FILE"
}

if [ ! -d .git ]; then
    log "ERROR: Git repository not found"
    exit 1
fi

if ! command -v inotifywait >/dev/null 2>&1; then
    log "ERROR: inotify-tools not installed"
    exit 1
fi

LAST_PUSH=0

push_tmpresult() {
    local index_file
    index_file=$(mktemp)

    GIT_INDEX_FILE="$index_file" git read-tree HEAD || {
        rm -f "$index_file"
        return 1
    }

    GIT_INDEX_FILE="$index_file" git add -- tmpresult.txt

    if GIT_INDEX_FILE="$index_file" git diff --cached --quiet; then
        rm -f "$index_file"
        log "tmpresult.txt: no changes"
        return 0
    fi

    if ! GIT_INDEX_FILE="$index_file" git commit -m "AutoSync: tmpresult $(date '+%Y-%m-%d %H:%M:%S')"; then
        rm -f "$index_file"
        return 1
    fi

    rm -f "$index_file"

    for delay in 0 60 300 900; do
        [ "$delay" -gt 0 ] && sleep "$delay"

        if git push origin main; then
            log "SUCCESS: tmpresult.txt pushed"
            LAST_PUSH=$(date +%s)
            return 0
        fi
    done

    log "ERROR: tmpresult.txt push failed"
    return 1
}

push_other_files() {
    local now wait

    now=$(date +%s)
    wait=$((MIN_PUSH_INTERVAL - (now - LAST_PUSH)))

    if [ "$wait" -gt 0 ]; then
        log "Other files waiting ${wait}s"
        sleep "$wait"
    fi

    git add -A

    if git diff --cached --quiet; then
        log "Other files: no changes"
        return
    fi

    git commit -m "AutoSync: $(date '+%Y-%m-%d %H:%M:%S')" || return

    for delay in 0 60 300 900; do
        [ "$delay" -gt 0 ] && sleep "$delay"

        if git push origin main; then
            log "SUCCESS: other files pushed"
            LAST_PUSH=$(date +%s)
            return
        fi
    done

    log "ERROR: other files push failed"
}

log "GitHub AutoSync started"
log "tmpresult debounce: ${TMP_DEBOUNCE}s"
log "Other files debounce: ${DEBOUNCE}s"

inotifywait -m -r \
    --exclude '(^|/)\.git(/|$)|Index/github_autosync\.log$' \
    -e close_write,moved_to,create,delete,delete_self,move \
    --format '%w%f' "$WATCH_DIR" |
while IFS= read -r changed_file; do

    tmp_seen=0
    other_seen=0

    if [ "$changed_file" = "$TMP_FILE" ]; then
        tmp_seen=1
        debounce=$TMP_DEBOUNCE
    else
        other_seen=1
        debounce=$DEBOUNCE
    fi

    while IFS= read -r -t "$debounce" next_file; do
        if [ "$next_file" = "$TMP_FILE" ]; then
            tmp_seen=1
        else
            other_seen=1
        fi
    done

    if [ "$tmp_seen" -eq 1 ]; then
        log "Detected tmpresult.txt update"
        push_tmpresult
    fi

    if [ "$other_seen" -eq 1 ]; then
        log "Detected other file update"
        push_other_files
    fi
done
