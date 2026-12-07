#!/usr/bin/env bash
# Compila Satoru (GBA) dal commit fissato e applica il default Full 240x160.
# Richiede git, make e devkitPro/devkitARM. Non scarica ne produce ROM.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
COMMIT="c17aeec74f6c517aca72331114ab7a4167627ada"
REPO_URL="https://github.com/Excalica/Satoru.git"
SRC="${SATORU_SRC:-$ROOT/build/Satoru}"
PATCH="$ROOT/patches/satoru-fullscreen-default.patch"

die() { printf '\nERRORE: %s\n' "$*" >&2; exit 1; }
step() { printf '\n==> %s\n' "$*"; }

command -v git >/dev/null 2>&1 || die "git non installato."
command -v make >/dev/null 2>&1 || die "make non installato."

[ -f "$PATCH" ] || die "patch non trovata: $PATCH"

if [ -e "$SRC" ] && [ ! -d "$SRC/.git" ]; then
    die "$SRC esiste ma non e' un repository git. Rimuovila o imposta SATORU_SRC."
fi
if [ ! -d "$SRC/.git" ]; then
    step "Clono Satoru in $SRC"
    mkdir -p "$(dirname -- "$SRC")"
    git clone "$REPO_URL" "$SRC"
fi

step "Uso il commit $COMMIT"
git -C "$SRC" fetch --tags origin
git -C "$SRC" checkout --detach "$COMMIT"

step "Applico la patch Full 240x160 di default"
if git -C "$SRC" apply --reverse --check "$PATCH" >/dev/null 2>&1; then
    echo "Patch gia' applicata."
elif git -C "$SRC" apply --check "$PATCH"; then
    git -C "$SRC" apply "$PATCH"
    echo "Patch applicata."
else
    die "la patch non si applica al commit $COMMIT. Il sorgente in $SRC e' modificato?"
fi

if [ -z "${DEVKITPRO:-}" ]; then
    if [ -d /opt/devkitpro ]; then
        export DEVKITPRO=/opt/devkitpro
    else
        die "DEVKITPRO non impostato. Installa devkitPro con i tool GBA (devkitARM)."
    fi
fi
export DEVKITARM="${DEVKITARM:-$DEVKITPRO/devkitARM}"
if ! command -v arm-none-eabi-gcc >/dev/null 2>&1; then
    if [ -d "$DEVKITARM/bin" ]; then
        export PATH="$DEVKITARM/bin:$PATH"
    fi
fi
command -v arm-none-eabi-gcc >/dev/null 2>&1 \
    || die "arm-none-eabi-gcc non trovato. Installa devkitARM (devkitPro)."

step "Compilo Satoru"
make -C "$SRC" -j"$(nproc)"

[ -f "$SRC/satoru.gba" ] || die "compilazione terminata ma $SRC/satoru.gba non esiste."
cp -f "$SRC/satoru.gba" "$ROOT/satoru.gba"

python3 - "$ROOT/satoru.gba" <<'PY'
import hashlib
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
data = path.read_bytes()
if data[0x04:0x08] != bytes.fromhex("24FFAE51"):
    raise SystemExit("ERRORE: logo GBA assente")
if data[0xB2] != 0x96:
    raise SystemExit("ERRORE: byte fisso 0xB2 errato")
if data[0xAC:0xB0] != b"SATR":
    raise SystemExit("ERRORE: game code diverso da SATR")
calc = (-(sum(data[0xA0:0xBD]) + 0x19)) & 0xFF
if data[0xBD] != calc:
    raise SystemExit("ERRORE: checksum header GBA errato")
if len(data) % 4:
    raise SystemExit("ERRORE: binario non allineato a 4 byte")
print()
print("Satoru compilato:")
print("  file:    ", path)
print("  byte:    ", len(data))
print("  sha256:  ", hashlib.sha256(data).hexdigest())
print("  offset:  ", hex(len(data)), "(la ROM .gbc verra' appesa qui)")
PY

step "Fatto"
echo "Ora esegui: python3 \"$ROOT/oracle-gba.py\""
