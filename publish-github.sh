#!/usr/bin/env bash
# Pubblica automaticamente questo repository su GitHub.
# Descrizione, topics, note della release e allegato sono già definiti qui.
# L'unica interazione è il login GitHub, se gh non è già autenticato.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

REPO_NAME="oracle-gba-converter"
DESCRIPTION="Converti Oracle of Ages/Seasons .gbc (USA, Europa, Australia) in .gba con Satoru: fullscreen 240x160, salvataggi SRAM. Nessuna ROM inclusa."
VERSION="1.0.0"
VISIBILITY="public"
DRY_RUN=0
WITH_SATORU=1

usage() {
    cat <<'EOF'
Uso: ./publish-github.sh [opzioni]

Pubblica subito il repository, senza domande. Se gh non è autenticato,
l'unica richiesta è il login GitHub.

  --dry-run        mostra cosa farebbe, senza login, commit, push o release
  --repo NOME      nome del repository (default: oracle-gba-converter)
  --version X.Y.Z  versione della release (default: 1.0.0)
  --private        crea il repository privato (default: pubblico)
  --public         crea il repository pubblico (default)
  --no-satoru      non allega satoru.gba alla release (default: lo allega)
  -h, --help       questo aiuto

Descrizione, topics e note della release sono già scritti nel progetto:
non vengono chiesti.
EOF
}

info() { printf '\n==> %s\n' "$*"; }
warn() { printf '\nATTENZIONE: %s\n' "$*" >&2; }
die() { printf '\nERRORE: %s\n' "$*" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        --yes) : ;; # compatibilità: lo script è sempre automatico
        --repo) shift; [ $# -gt 0 ] || die "--repo richiede un nome"; REPO_NAME="$1" ;;
        --version) shift; [ $# -gt 0 ] || die "--version richiede un numero"; VERSION="${1#v}" ;;
        --private) VISIBILITY="private" ;;
        --public) VISIBILITY="public" ;;
        --with-satoru) WITH_SATORU=1 ;;
        --no-satoru) WITH_SATORU=0 ;;
        -h|--help) usage; exit 0 ;;
        *) die "opzione sconosciuta: $1 (usa --help)" ;;
    esac
    shift
done

[[ "$REPO_NAME" =~ ^[A-Za-z0-9._-]+$ ]] \
    || die "nome repository non valido: $REPO_NAME"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.]+)?$ ]] \
    || die "versione non valida: $VERSION (esempio: 1.0.0)"
TAG="v$VERSION"
RELEASE_TITLE="$TAG - Oracle GBA Converter"

# --------------------------------------------------------------------------
# Controlli sui file
# --------------------------------------------------------------------------
info "Controllo il contenuto del repository"
for required in README.md LICENSE RELEASE_NOTES.md oracle-gba.py build-satoru.sh .gitignore; do
    [ -f "$ROOT/$required" ] || die "file mancante: $required"
done
[ -f "$ROOT/patches/satoru-fullscreen-default.patch" ] \
    || die "patch mancante: patches/satoru-fullscreen-default.patch"
[ -s "$ROOT/RELEASE_NOTES.md" ] || die "RELEASE_NOTES.md è vuoto."

# ROM, salvataggi e .gba combinati non devono entrare nel repository.
bad_roms=()
bad_gba=()
while IFS= read -r -d '' file; do
    case "$file" in
        ./satoru.gba|./dist/satoru.gba|./out/*|./build/*) ;;
        ./*.gba) bad_gba+=("$file") ;;
    esac
done < <(find . -path ./.git -prune -o -type f -iname '*.gba' -print0)
while IFS= read -r -d '' file; do
    case "$file" in
        ./out/*|./dist/*|./build/*) ;;
        *) bad_roms+=("$file") ;;
    esac
done < <(find . -path ./.git -prune -o -type f \( -iname '*.gbc' -o -iname '*.sav' -o -iname '*.srm' \) -print0)

if [ "${#bad_roms[@]}" -gt 0 ]; then
    printf '  File ROM/salvataggio trovati:\n' >&2
    printf '    %s\n' "${bad_roms[@]}" >&2
    die "togli ROM e salvataggi da questa cartella prima di pubblicare."
fi
if [ "${#bad_gba[@]}" -gt 0 ]; then
    printf '  ROM .gba combinate trovate:\n' >&2
    printf '    %s\n' "${bad_gba[@]}" >&2
    die "nel repository può stare solo satoru.gba (emulatore), non ROM combinate."
fi
echo "  Nessuna ROM o salvataggio nella cartella: OK."

# --------------------------------------------------------------------------
# Satoru per la release (allegato automatico)
# --------------------------------------------------------------------------
validate_satoru() {
    local file="$1" size code
    [ -f "$file" ] || return 1
    size=$(wc -c < "$file" | tr -d ' ')
    [ "$size" -ge 4096 ] && [ "$size" -lt 1048576 ] || return 1
    code=$(dd if="$file" bs=1 skip=172 count=4 2>/dev/null || true)
    [ "$code" = "SATR" ] || return 1
    return 0
}

SAT_CANDIDATE=""
for candidate in \
    "$ROOT/satoru.gba" \
    "$ROOT/../src/Satoru/satoru.gba" \
    "$ROOT/src/Satoru/satoru.gba"
do
    if [ -f "$candidate" ]; then
        SAT_CANDIDATE="$candidate"
        break
    fi
done

SAT_ASSET=""
if [ "$WITH_SATORU" -eq 1 ]; then
    [ -n "$SAT_CANDIDATE" ] \
        || die "satoru.gba non trovato: esegui ./build-satoru.sh, oppure usa --no-satoru."
    validate_satoru "$SAT_CANDIDATE" \
        || die "satoru.gba non valido (forse una ROM combinata): non verrà allegato."
    SAT_ASSET="$SAT_CANDIDATE"
fi

# --------------------------------------------------------------------------
# Riepilogo / dry-run
# --------------------------------------------------------------------------
command -v git >/dev/null 2>&1 || die "git non installato."
command -v gh >/dev/null 2>&1 || {
    warn "GitHub CLI (gh) non installata."
    if command -v pacman >/dev/null 2>&1; then
        echo "  Su Arch: sudo pacman -S --needed github-cli"
    elif command -v apt >/dev/null 2>&1; then
        echo "  Su Debian/Ubuntu: sudo apt install gh"
    else
        echo "  Installa GitHub CLI: https://cli.github.com/"
    fi
    exit 1
}

OWNER=""
if gh auth status -h github.com >/dev/null 2>&1; then
    OWNER="$(gh api user --jq .login 2>/dev/null || true)"
fi

printf '\nRiepilogo:\n'
printf '  account:      %s\n' "${OWNER:-login richiesto al primo avvio}"
printf '  repository:   %s/%s (%s)\n' "${OWNER:-<account>}" "$REPO_NAME" "$VISIBILITY"
printf '  descrizione:  %s\n' "$DESCRIPTION"
printf '  release:      %s\n' "$TAG"
printf '  titolo:       %s\n' "$RELEASE_TITLE"
printf '  note:         RELEASE_NOTES.md\n'
printf '  allegato:     %s\n' "${SAT_ASSET:-nessuno (--no-satoru)}"
printf '  cartella:     %s\n' "$ROOT"

if [ "$DRY_RUN" -eq 1 ]; then
    printf '\n[dry-run] Nessun login, commit, push o release è stato eseguito.\n'
    printf '[dry-run] Per pubblicare davvero: ./publish-github.sh\n'
    exit 0
fi

# --------------------------------------------------------------------------
# Login GitHub: unica interazione possibile
# --------------------------------------------------------------------------
if ! gh auth status -h github.com >/dev/null 2>&1; then
    info "Login GitHub necessario"
    gh auth login --hostname github.com --git-protocol https --web
fi
gh auth setup-git -h github.com >/dev/null 2>&1 || true
OWNER="$(gh api user --jq .login)"
[ -n "$OWNER" ] || die "non riesco a leggere l'account GitHub."
info "Account GitHub: $OWNER"

# --------------------------------------------------------------------------
# Git locale
# --------------------------------------------------------------------------
if [ ! -d "$ROOT/.git" ]; then
    info "Inizializzo il repository git locale"
    git init -b main
fi
git symbolic-ref HEAD refs/heads/main >/dev/null 2>&1 || git checkout -b main

# Identità git automatica: non viene mai chiesta all'utente.
if [ -z "$(git config user.name 2>/dev/null || true)" ]; then
    GIT_NAME="$(gh api user --jq '.name // empty')"
    [ -n "$GIT_NAME" ] || GIT_NAME="$OWNER"
    git config --local user.name "$GIT_NAME"
fi
if [ -z "$(git config user.email 2>/dev/null || true)" ]; then
    GIT_EMAIL="$(gh api user --jq '.email // empty')"
    if [ -z "$GIT_EMAIL" ]; then
        GH_ID="$(gh api user --jq .id)"
        GIT_EMAIL="${GH_ID}+${OWNER}@users.noreply.github.com"
    fi
    git config --local user.email "$GIT_EMAIL"
fi

info "Preparo il commit"
git add -A

forbidden="$(git diff --cached --name-only -z | tr '\0' '\n' | grep -Ei '\.(gbc|sav|srm|gba)$' || true)"
if [ -n "$forbidden" ]; then
    printf '%s\n' "$forbidden" >&2
    die "file vietati nel commit (ROM/salvataggi/.gba). Rimuovili dallo stage."
fi

if git rev-parse --verify HEAD >/dev/null 2>&1; then
    if ! git diff --cached --quiet; then
        git commit -m "Oracle GBA Converter $TAG"
    else
        echo "  Nessuna modifica da committare."
    fi
else
    git commit -m "Oracle GBA Converter $TAG"
fi

# --------------------------------------------------------------------------
# Repository remoto e push
# --------------------------------------------------------------------------
REMOTE_URL="https://github.com/$OWNER/$REPO_NAME.git"
if gh repo view "$OWNER/$REPO_NAME" >/dev/null 2>&1; then
    info "Il repository esiste già: aggiorno $OWNER/$REPO_NAME"
    if git remote get-url origin >/dev/null 2>&1; then
        git remote set-url origin "$REMOTE_URL"
    else
        git remote add origin "$REMOTE_URL"
    fi
    git push -u origin main
else
    info "Creo il repository $OWNER/$REPO_NAME"
    gh repo create "$OWNER/$REPO_NAME" "--$VISIBILITY" --description "$DESCRIPTION"
    if git remote get-url origin >/dev/null 2>&1; then
        git remote set-url origin "$REMOTE_URL"
    else
        git remote add origin "$REMOTE_URL"
    fi
    git push -u origin main
fi

info "Aggiorno descrizione e topics"
if ! gh repo edit "$OWNER/$REPO_NAME" \
    --description "$DESCRIPTION" \
    --add-topic zelda \
    --add-topic oracle-of-ages \
    --add-topic oracle-of-seasons \
    --add-topic gameboy-color \
    --add-topic gba \
    --add-topic converter \
    --add-topic satoru \
    >/dev/null
then
    warn "descrizione/topics non aggiornati (puoi farlo dal sito)."
fi

# --------------------------------------------------------------------------
# Release
# --------------------------------------------------------------------------
info "Creo/aggiorno la release $TAG"
if gh release view "$TAG" --repo "$OWNER/$REPO_NAME" >/dev/null 2>&1; then
    gh release edit "$TAG" --repo "$OWNER/$REPO_NAME" \
        --title "$RELEASE_TITLE" \
        --notes-file "$ROOT/RELEASE_NOTES.md" \
        --latest
else
    gh release create "$TAG" --repo "$OWNER/$REPO_NAME" \
        --title "$RELEASE_TITLE" \
        --notes-file "$ROOT/RELEASE_NOTES.md" \
        --latest
fi

if [ -n "$SAT_ASSET" ]; then
    info "Allego satoru.gba alla release"
    mkdir -p "$ROOT/dist"
    cp -f "$SAT_ASSET" "$ROOT/dist/satoru.gba"
    gh release upload "$TAG" "$ROOT/dist/satoru.gba" \
        --repo "$OWNER/$REPO_NAME" --clobber
fi

printf '\nPubblicato:\n'
REPO_URL="$(gh repo view "$OWNER/$REPO_NAME" --json url --jq .url)"
RELEASE_URL="$(gh release view "$TAG" --repo "$OWNER/$REPO_NAME" --json url --jq .url)"
ASSET_NAMES="$(gh release view "$TAG" --repo "$OWNER/$REPO_NAME" --json assets \
    --jq '.assets | map(.name) | join(", ")')"
printf '  repository: %s\n' "$REPO_URL"
printf '  release:    %s\n' "$RELEASE_URL"
printf '  allegati:   %s\n' "${ASSET_NAMES:-nessuno}"
