#!/usr/bin/env bash

WATCH_DIR="/home/ken/ShaolinOnline/working/ChatGPT_Exchange"
LOG_FILE="$WATCH_DIR/Index/github_autosync.log"
TMP_FILE="$WATCH_DIR/tmpresult.txt"
LAST_PUSH_FILE="$WATCH_DIR/Index/.github_autosync_last_push"
LOCK_FILE="/tmp/shaolin_exchange_autosync.lock"

TMP_DEBOUNCE=2
OTHER_DEBOUNCE=60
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
    log "ERROR: inotify-tools missing"
    exit 1
fi

if ! command -v flock >/dev/null 2>&1; then
    log "ERROR: flock missing"
    exit 1
fi

get_last_push() {
    if [ -f "$LAST_PUSH_FILE" ]; then
        cat "$LAST_PUSH_FILE"
    else
        echo 0
    fi
}

set_last_push() {
    date +%s > "$LAST_PUSH_FILE"
}

git_commit_push() {
    local mode="$1"
    local index_file
    local success=0

    exec 9>"$LOCK_FILE"
    flock -x 9

    index_file=$(mktemp)

    GIT_INDEX_FILE="$index_file" git read-tree HEAD || {
        rm -f "$index_file"
        flock -u 9
        return 1
    }

    if [ "$mode" = "tmp" ]; then
        GIT_INDEX_FILE="$index_file" git add -- tmpresult.txt
    else
        GIT_INDEX_FILE="$index_file" git add -A -- . \
            ':(exclude)tmpresult.txt' \
            ':(exclude)Index/github_autosync.log' \
            ':(exclude)Index/.github_autosync_last_push'
    fi

    if GIT_INDEX_FILE="$index_file" git diff --cached --quiet; then
        rm -f "$index_file"
        log "$mode: no changes"
        flock -u 9
        return 0
    fi

    if ! GIT_INDEX_FILE="$index_file" git commit \
        -m "AutoSync: $mode $(date '+%Y-%m-%d %H:%M:%S')"; then
        rm -f "$index_file"
        flock -u 9
        return 1
    fi

    rm -f "$index_file"

    for delay in 0 60 300 900; do
        [ "$delay" -gt 0 ] && {
            flock -u 9
            sleep "$delay"
            flock -x 9
        }

        if git push origin main; then
            set_last_push
            log "SUCCESS: $mode pushed"
            success=1
            break
        fi
    done

    flock -u 9

    if [ "$success" -eq 0 ]; then
        log "ERROR: $mode push failed"
        return 1
    fi

    return 0
}

push_tmp() {
    log "Processing tmpresult.txt"
    git_commit_push tmp
}

push_other() {
    local last now wait

    while true; do
        last=$(get_last_push)
        now=$(date +%s)
        wait=$((MIN_PUSH_INTERVAL - (now - last)))

        if [ "$wait" -gt 0 ]; then
            log "Other files waiting ${wait}s"
            sleep "$wait"
        fi

        exec 9>"$LOCK_FILE"
        flock -x 9

        last=$(get_last_push)
        now=$(date +%s)
        wait=$((MIN_PUSH_INTERVAL - (now - last)))

        if [ "$wait" -gt 0 ]; then
            flock -u 9
            continue
        fi

        flock -u 9
        break
    done

    log "Processing other files"
    git_commit_push other
}

watch_tmp() {
    log "tmpresult watcher started (${TMP_DEBOUNCE}s)"

    inotifywait -m \
        -e close_write,moved_to \
        --format '%w%f' "$WATCH_DIR" |
    while IFS= read -r file; do
        [ "$file" = "$TMP_FILE" ] || continue

        while IFS= read -r -t "$TMP_DEBOUNCE" next_file; do
            [ "$next_file" = "$TMP_FILE" ] || continue
        done

        log "Detected tmpresult.txt update"
        push_tmp
    done
}

watch_other() {
    log "Other files watcher started (${OTHER_DEBOUNCE}s)"

    inotifywait -m -r \
        --exclude '(^|/)\.git(/|$)|Index/github_autosync\.log$|Index/\.github_autosync_last_push$|/tmpresult\.txt$' \
        -e close_write,moved_to,create,delete,delete_self,move \
        --format '%w%f' "$WATCH_DIR" |
    while IFS= read -r file; do
        while IFS= read -r -t "$OTHER_DEBOUNCE" next_file; do
            file="$next_file"
        done

        log "Detected other file update"
        push_other
    done
}

log "GitHub AutoSync starting"
log "tmpresult debounce: ${TMP_DEBOUNCE}s"
log "Other files debounce: ${OTHER_DEBOUNCE}s"

watch_tmp &
TMP_PID=$!

watch_other &
OTHER_PID=$!

wait "$TMP_PID" "$OTHER_PID"
