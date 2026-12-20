#!/usr/bin/env bash
# Sincroniza el YEDBot original con GitHub (rama main) de forma segura.
# Solo publica código, tests, scripts, docs y configuración sin secretos.
# Excluye datos operativos, bases de datos, backups, logs y rutas personales.
#
# Uso:
#   bash scripts/github_sync.sh            # commit + push
#   bash scripts/github_sync.sh --dry-run  # solo muestra lo que haría
#
# Log: logs/github_sync.log
# Nunca hace force-push ni toca otros repositorios.

set -u

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT" || exit 1

DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1
[ "${YED_SYNC_DRY_RUN:-0}" = "1" ] && DRY_RUN=1

LOG_DIR="$REPO_ROOT/logs"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/github_sync.log"

# En dry-run se trabaja sobre una copia temporal del índice para no alterar el real.
if [ "$DRY_RUN" -eq 1 ]; then
    TMP_INDEX="$(mktemp 2>/dev/null || echo "$REPO_ROOT/.git/github_sync_index.$$")"
    if [ -f "$REPO_ROOT/.git/index" ]; then
        cp "$REPO_ROOT/.git/index" "$TMP_INDEX"
    fi
    export GIT_INDEX_FILE="$TMP_INDEX"
fi

log() {
    printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$LOG"
}

# Serializa ejecuciones con un lock simple.
LOCK_DIR="$REPO_ROOT/.git/github_sync.lock"
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    log "sync omitido: lock existente ($LOCK_DIR)"
    exit 0
fi
trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT HUP INT TERM

# Solo rama main.
BRANCH="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || true)"
if [ "$BRANCH" != "main" ]; then
    log "sync abortado: rama actual '$BRANCH' != main"
    exit 0
fi

# Rutas publicables (lista blanca). Todo lo demás no se versiona.
INCLUDE_PATHS=(
    .gitignore
    .env.example
    README.md
    requirements.txt
    run.py
    start.bat
    fetch_data.py
    server
    tests
    scripts
    docs
    frontend/src
    frontend/dist
    profiles
    data/carry
    research
    ':(glob)reports/**/*.md'
)

# Exclusiones explícitas.
EXCLUDE_SPECS=(
    ':!*.log'
    ':!*.db'
    ':!*.db-wal'
    ':!*.db-shm'
    ':!*.sqlite*'
    ':!*.pem' ':!*.key' ':!*.ppk' ':!*.pfx' ':!*.p12'
    ':!*.env' ':!.env' ':!**/.env' ':!**/.env.*'
    ':!profiles/*/yedbot.db*'
    ':!data/forward'
    ':!reports/**/__pycache__'
    ':!**/__pycache__'
    ':!**/node_modules'
    ':!**/.pytest_cache'
    ':!.publish'
    ':!var'
    ':!backups'
    ':!logs'
    ':!archive'
    ':!screenshots'
    ':!research-kit'
    ':!tools'
    ':!.cloud-attachments'
    ':!.freebuff'
    ':!profiles/*/yedbot.db*'
    ':!**/node_modules'
)

# Patrones de secretos (se aplican al contenido staged).
SECRET_RE='(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(DATABENTO_API_KEY|MASSIVE_API_KEY|TRADOVATE_SECRET|TRADOVATE_PASSWORD|RITHMIC_PASSWORD|IBKR_ACCOUNT)[[:space:]]*=[[:space:]]*[^[:space:]]+)'
# Rutas personales de Windows que no deben publicarse.
PERSONAL_RE='(C:[\\/]+Users[\\/]+[A-Za-z0-9._-]+|/c/Users/[A-Za-z0-9._-]+|[Uu]sers[\\/]+[y]esco([^A-Za-z0-9]|$)|(^|[^A-Za-z0-9])[y]esco([^A-Za-z0-9]|$))'

# 1) Añadir solo archivos publicables.
git add -A -- "${INCLUDE_PATHS[@]}" "${EXCLUDE_SPECS[@]}" 2>/dev/null

# 2) Quitar del staging cualquier archivo con secretos o rutas personales.
STAGED="$(git diff --cached --name-only --diff-filter=ACMDR)"
BLOCKED=0
while IFS= read -r f; do
    [ -z "$f" ] && continue
    if [ -f "$f" ]; then
        if grep -IqE "$SECRET_RE" "$f" 2>/dev/null; then
            log "EXCLUIDO (posible secreto): $f"
            git restore --staged -- "$f" 2>/dev/null || true
            BLOCKED=1
        elif grep -IqE "$PERSONAL_RE" "$f" 2>/dev/null; then
            log "EXCLUIDO (ruta personal): $f"
            git restore --staged -- "$f" 2>/dev/null || true
            BLOCKED=1
        fi
    fi
done <<< "$STAGED"

CHANGED="$(git diff --cached --name-only)"
if [ -z "$CHANGED" ]; then
    log "sin cambios publicables"
    exit 0
fi

COUNT="$(printf '%s\n' "$CHANGED" | wc -l | tr -d ' ')"
log "archivos publicables detectados: $COUNT"

if [ "$DRY_RUN" -eq 1 ]; then
    log "DRY-RUN: se habrían versionado:"
    printf '%s\n' "$CHANGED" | tee -a "$LOG"
    rm -f "$GIT_INDEX_FILE" 2>/dev/null || true
    exit 0
fi

git commit -m "Sync automático YEDBot $(date +%Y-%m-%d_%H%M)" --no-verify >/dev/null 2>&1 || {
    rc=$?
    log "commit falló (rc=$rc) o no había cambios"
    exit 0
}

# Push explícito sin force, no interactivo, usando la configuración SSH del clon.
if GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=Never \
    git push origin HEAD:refs/heads/main >>"$LOG" 2>&1; then
    log "push OK: $(git rev-parse --short HEAD) -> origin/main"
else
    log "push FALLÓ; el commit local $(git rev-parse --short HEAD) queda pendiente"
fi
