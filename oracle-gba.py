#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oracle GBA Converter - Oracle of Ages / Seasons .gbc -> .gba.

Unisce un binario Satoru per Game Boy Advance alla ROM Game Boy Color scelta.
Non contiene ne scarica ROM: usa solo il file .gbc indicato dall'utente.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

VERSION = "1.0.0"

# Nintendo logo del header Game Boy (48 byte a 0x104).
GB_LOGO = bytes.fromhex(
    "CEED6666CC0D000B03730083000C000D"
    "0008111F8889000EDCCC6EE6DDDDD999"
    "BBBB67636E0EECCCDDDC999FBBB9333E"
)

# Nintendo logo del header GBA (156 byte a 0x04).
GBA_LOGO = bytes.fromhex(
    "24FFAE51699AA2213D84820A84E409AD"
    "11248B98C0817F21A352BE199309CE20"
    "10464A4AF82731EC58C7E83382E3CEBF"
    "85F4DF94CE4B09C194568AC01372A7FC"
    "9F844D73A3CA9A615897A327FC039876"
    "231DC7610304AE56BF38840040A70EFD"
    "FF52FE036F9530F197FBC08560D68025"
    "A963BE03014E38E2F9A234FFBB3E0344"
    "780090CB88113A9465C07C6387F03CAF"
    "D625E48B380AAC7221D4F807"
)

GAMES = {
    "ages": {
        "name": "Oracle of Ages",
        "title": "ZELDA NAYRU",
        "known": {
            "Europa": (
                "5933E3FA",
                "dbbb897a003654abfef7eadbfd401421e247e0c37319e947e5c80099f8f7ab86",
            )
        },
    },
    "seasons": {
        "name": "Oracle of Seasons",
        "title": "ZELDA DIN",
        "known": {
            "Europa": (
                "DBAC1357",
                "35fd809a21df04c7dac16cf76f7cc5d04017e3beabca102d2e378912a48539d9",
            )
        },
    },
}

# Binari Satoru riconosciuti, solo per l'etichetta mostrata all'utente.
KNOWN_SATORU = {
    "08dc1c6e255c9a4504a9559508264867062e905f16d503b22abca8ff34964906":
        "Satoru con Full 240x160 di default (build di questo progetto)",
    "99b42a7730977684acbac7a61944c3270b727354c0975907a842b72286525d94":
        "Satoru con Full 240x160 e 60 fps di default (variante)",
    "798743304f9f744a0fd667a39af32cf6436d49bb95ccea187cc83717f72581d6":
        "release ufficiale Satoru v0.99-rc1 (parte in Normal)",
}

SEARCH_DIR_NAMES = (
    "Downloads",
    "Downloads/roms",
    "Desktop",
    "Documents",
    "roms",
    "Games",
)

SKIP_DIRS = {
    ".git",
    ".cache",
    ".svn",
    "node_modules",
    "__pycache__",
    "build",
    "dist",
    "venv",
    ".venv",
}

MAX_CANDIDATES = 30
MAX_DEPTH = 4


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

COLOR = (
    sys.stdout.isatty()
    and os.name != "nt"
    and os.environ.get("TERM", "") != "dumb"
    and "NO_COLOR" not in os.environ
)


def paint(code: str, text: str) -> str:
    if not COLOR:
        return text
    return f"\033[{code}m{text}\033[0m"


def bold(text: str) -> str:
    return paint("1", text)


def green(text: str) -> str:
    return paint("32", text)


def yellow(text: str) -> str:
    return paint("33", text)


def red(text: str) -> str:
    return paint("31", text)


def cyan(text: str) -> str:
    return paint("36", text)


def dim(text: str) -> str:
    return paint("2", text)


def read_input(prompt: str) -> str:
    try:
        return input(prompt)
    except EOFError:
        print("\nInput terminato (EOF).", file=sys.stderr)
        raise SystemExit(1)
    except KeyboardInterrupt:
        print("\nOperazione annullata.", file=sys.stderr)
        raise SystemExit(130)


def ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = "[S/n]" if default else "[s/N]"
    raw = read_input(f"{prompt} {suffix} ").strip().lower()
    if not raw:
        return default
    return raw in {"s", "si", "sì", "y", "yes"}


def format_size(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def banner() -> None:
    print()
    print(cyan("=" * 64))
    print(cyan("  Oracle GBA Converter ") + bold(VERSION))
    print("  Oracle of Ages / Seasons .gbc  ->  .gba (Satoru)")
    print(cyan("=" * 64))
    print(dim("  Nessuna ROM inclusa: viene usato solo il file che scegli."))


# --------------------------------------------------------------------------
# Header e ROM
# --------------------------------------------------------------------------

def gb_header_checksum(data: bytes) -> int:
    x = 0
    for byte in data[0x134:0x14D]:
        x = (x - byte - 1) & 0xFF
    return x


def gba_header_checksum(data: bytes) -> int:
    return (-(sum(data[0xA0:0xBD]) + 0x19)) & 0xFF


def extract_title(data: bytes) -> str:
    """Titolo stampabile del header GB, senza il flag CGB."""
    raw = data[0x134:0x143]
    out = bytearray()
    for byte in raw:
        if byte == 0:
            break
        if 0x20 <= byte <= 0x7E:
            out.append(byte)
        else:
            break
    return out.decode("ascii", "replace").strip()


def game_from_title(title: str) -> Optional[str]:
    for key, info in GAMES.items():
        if title.startswith(info["title"]):
            return key
    return None


def detect_region(path: Path) -> str:
    name = path.name.lower()
    regions = []
    if "usa" in name:
        regions.append("USA")
    if "europe" in name:
        regions.append("Europa")
    if "australia" in name:
        regions.append("Australia")
    if "japan" in name:
        regions.append("Giappone")
    if "world" in name and not regions:
        regions.append("Mondo")
    return " / ".join(regions) if regions else "non indicata"


def region_order(region: str) -> int:
    order = {
        "Europa": 0,
        "USA": 1,
        "Australia": 2,
        "Giappone": 3,
        "Mondo": 4,
        "non indicata": 5,
    }
    return order.get(region.split(" / ")[0], 6)


@dataclass
class GbcInfo:
    path: Path
    title: str
    game: str
    region: str
    crc32: int
    sha256: str
    size: int

    @property
    def crc32_hex(self) -> str:
        return f"{self.crc32:08X}"


def inspect_gbc(path: Path) -> Optional[GbcInfo]:
    """Legge l'header; restituisce None se non e' una ROM GB/GBC riconoscibile."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) < 0x150:
        return None
    if data[0x104:0x134] != GB_LOGO:
        return None
    title = extract_title(data)
    game = game_from_title(title)
    if game is None:
        return None
    return GbcInfo(
        path=path,
        title=title,
        game=game,
        region=detect_region(path),
        crc32=zlib.crc32(data) & 0xFFFFFFFF,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
    )


def validate_gbc(data: bytes, info: GbcInfo, game: str) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    expected = GAMES[game]

    if len(data) != 2 * 1024 * 1024:
        errors.append(
            f"dimensione {format_size(len(data))} byte; per Oracle servono "
            "2.097.152 byte (2 MiB). Se il dump ha un header copier da 512 byte, "
            "va rimosso."
        )
    if data[0x104:0x134] != GB_LOGO:
        errors.append("logo Nintendo Game Boy assente o non valido a 0x104.")
    calc = gb_header_checksum(data)
    if data[0x14D] != calc:
        errors.append(
            f"checksum header GB errato: trovato 0x{data[0x14D]:02X}, "
            f"calcolato 0x{calc:02X}."
        )
    if not info.title.startswith(expected["title"]):
        errors.append(
            f"questa ROM contiene '{info.title or '?'}', non "
            f"'{expected['title']}' ({expected['name']})."
        )
    if data[0x143] not in (0x80, 0xC0):
        errors.append(
            f"flag CGB non valido (0x{data[0x143]:02X}); atteso 0x80 o 0xC0."
        )
    if data[0x147] != 0x1B:
        errors.append(
            f"cart type 0x{data[0x147]:02X}; atteso 0x1B "
            "(MBC5 + RAM + batteria)."
        )
    if data[0x148] != 0x06:
        errors.append(
            f"ROM size 0x{data[0x148]:02X}; atteso 0x06 (2 MiB)."
        )
    if data[0x149] != 0x02:
        warnings.append(
            f"RAM size 0x{data[0x149]:02X}; per Oracle e' atteso 0x02 (8 KiB)."
        )

    known = GAMES[game]["known"].get(info.region)
    if known:
        known_crc, known_sha = known
        if info.crc32_hex == known_crc and info.sha256 == known_sha:
            warnings.append("dump riconosciuto: corrisponde al dump europeo verificato.")
        else:
            warnings.append(
                "la regione nel nome e' Europa, ma il dump non corrisponde "
                "al CRC/SHA-256 noto: potrebbe essere una revisione, un dump "
                "modificato o un nome file errato."
            )
    elif info.region in ("USA", "Australia"):
        warnings.append(
            "regione " + info.region + ": header valido, ma questo dump non e' "
            "nell'elenco dei CRC verificati dal progetto."
        )

    return errors, warnings


# --------------------------------------------------------------------------
# Ricerca ROM
# --------------------------------------------------------------------------

def search_dirs(extra: Sequence[Path]) -> List[Path]:
    home = Path.home()
    dirs: List[Path] = [
        Path.cwd(),
        Path.cwd().parent,
        Path(__file__).resolve().parent,
        home / "Downloads",
        home / "Downloads" / "roms",
        home / "Desktop",
        home / "Documents",
        home / "roms",
        home / "Games",
    ]
    dirs.extend(extra)

    result: List[Path] = []
    seen = set()
    for directory in dirs:
        try:
            resolved = directory.expanduser().resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_dir():
            continue
        seen.add(resolved)
        result.append(resolved)
    return result


def iter_gbc_files(directories: Iterable[Path], max_depth: int = MAX_DEPTH) -> Iterable[Path]:
    for root in directories:
        root_depth = len(root.parts)
        for dirpath, dirnames, filenames in os.walk(root):
            depth = len(Path(dirpath).parts) - root_depth
            if depth >= max_depth:
                dirnames[:] = []
            else:
                dirnames[:] = sorted(
                    d
                    for d in dirnames
                    if not d.startswith(".") and d not in SKIP_DIRS
                )
            for filename in filenames:
                if filename.lower().endswith(".gbc"):
                    yield Path(dirpath) / filename


def find_candidates(game: str, extra_dirs: Sequence[Path]) -> Tuple[List[GbcInfo], List[Path]]:
    directories = search_dirs(extra_dirs)
    print()
    print(f"Cerco ROM .gbc di {bold(GAMES[game]['name'])}...")
    candidates: List[GbcInfo] = []
    seen_hashes = set()
    for path in iter_gbc_files(directories):
        info = inspect_gbc(path)
        if info is None or info.game != game:
            continue
        if info.sha256 in seen_hashes:
            continue
        seen_hashes.add(info.sha256)
        candidates.append(info)
        if len(candidates) >= MAX_CANDIDATES:
            break
    candidates.sort(key=lambda item: (region_order(item.region), str(item.path).lower()))
    return candidates, directories


def manual_rom(game: str) -> GbcInfo:
    while True:
        raw = read_input(
            "\nPercorso della ROM .gbc (USA/Europa/Australia), "
            "oppure q per uscire: "
        ).strip()
        if raw.lower() in {"q", "quit", "esci"}:
            raise SystemExit(1)
        if not raw:
            continue
        cleaned = raw.strip().strip('"').strip("'")
        path = Path(cleaned).expanduser()
        if not path.is_absolute():
            path = (Path.cwd() / path).resolve()
        else:
            path = path.resolve()
        if not path.is_file():
            print(red(f"File non trovato: {path}"))
            continue
        info = inspect_gbc(path)
        if info is None:
            print(red(
                "Non sembra una ROM Game Boy Color valida: logo Nintendo o "
                "header mancante."
            ))
            continue
        if info.game != game:
            print(red(
                f"Questa e' {GAMES[info.game]['name']}, ma hai scelto "
                f"{GAMES[game]['name']}."
            ))
            continue
        return info


def pick_rom(game: str, args: argparse.Namespace) -> GbcInfo:
    if args.rom:
        path = args.rom.expanduser().resolve()
        if not path.is_file():
            raise SystemExit(red(f"ERRORE: ROM non trovata: {path}"))
        info = inspect_gbc(path)
        if info is None:
            raise SystemExit(red(
                "ERRORE: il file non e' una ROM Game Boy Color valida "
                "(logo/header assente)."
            ))
        if info.game != game:
            raise SystemExit(red(
                f"ERRORE: il file e' {GAMES[info.game]['name']}, "
                f"non {GAMES[game]['name']}."
            ))
        return info

    candidates, directories = find_candidates(game, [Path(p) for p in args.rom_dir])

    if not candidates:
        print(yellow("Nessuna ROM trovata automaticamente."))
        print("Cartelle cercate:")
        for directory in directories:
            print(f"  - {directory}")
        if args.yes:
            raise SystemExit(red(
                "ERRORE: nessuna ROM trovata e --yes non permette di sceglierla "
                "a mano. Usa --rom PERCORSO."
            ))
        return manual_rom(game)

    if args.yes:
        chosen = candidates[0]
        print(green(f"Scelta automatica: {chosen.path}"))
        return chosen

    while True:
        print()
        print(f"ROM .gbc trovate per {bold(GAMES[game]['name'])}:")
        for index, info in enumerate(candidates, 1):
            print(
                f"  {index:2d}) [{info.region}] {info.path}\n"
                f"      {info.title} - {format_size(info.size)} byte - "
                f"CRC32 {info.crc32_hex}"
            )
        print("   m) Inserisci un percorso manuale")
        print("   q) Esci")
        raw = read_input("Scelta [1]: ").strip() or "1"
        if raw.lower() in {"q", "quit", "esci"}:
            raise SystemExit(1)
        if raw.lower() in {"m", "manuale", "percorso"}:
            return manual_rom(game)
        try:
            index = int(raw)
        except ValueError:
            print(red("Scelta non valida."))
            continue
        if 1 <= index <= len(candidates):
            return candidates[index - 1]
        print(red("Numero fuori elenco."))


# --------------------------------------------------------------------------
# Satoru
# --------------------------------------------------------------------------

def satoru_candidates(explicit: Optional[Path]) -> Iterable[Path]:
    if explicit:
        yield explicit.expanduser()
        return

    env = os.environ.get("SATORU_GBA")
    if env:
        yield Path(env).expanduser()
        return

    bases = [Path.cwd(), Path(__file__).resolve().parent]
    seen = set()
    for base in bases:
        for ancestor in [base] + list(base.parents):
            for candidate in (
                ancestor / "satoru.gba",
                ancestor / "src" / "Satoru" / "satoru.gba",
                ancestor / "build" / "Satoru" / "satoru.gba",
            ):
                key = str(candidate)
                if key not in seen:
                    seen.add(key)
                    yield candidate


def check_satoru(path: Path) -> Tuple[Optional[bytes], Optional[str]]:
    try:
        data = path.read_bytes()
    except OSError as exc:
        return None, f"impossibile leggere {path}: {exc}"
    if len(data) < 0xC0:
        return None, "file troppo piccolo per essere un binario GBA."
    if len(data) > 1024 * 1024:
        return None, (
            "il file e' piu' grande di 1 MiB: sembra una ROM .gba gia' "
            "combinata, non il solo emulatore."
        )
    if data[0x04:0xA0] != GBA_LOGO:
        return None, "logo Nintendo GBA assente o non valido a 0x04."
    if data[0xB2] != 0x96:
        return None, f"byte fisso 0xB2 = 0x{data[0xB2]:02X}; atteso 0x96."
    calc = gba_header_checksum(data)
    if data[0xBD] != calc:
        return None, (
            f"checksum header GBA errato: 0x{data[0xBD]:02X}, "
            f"calcolato 0x{calc:02X}."
        )
    code = data[0xAC:0xB0]
    if code != b"SATR":
        return None, (
            f"game code '{code.decode('ascii', 'replace')}'; atteso 'SATR' "
            "(Satoru). Non e' il binario giusto."
        )
    if len(data) % 4:
        return None, (
            f"dimensione {format_size(len(data))} byte non allineata a 4: "
            "non posso appendere la ROM in sicurezza."
        )
    return data, None


def find_satoru(args: argparse.Namespace) -> Tuple[Path, bytes, str]:
    explicit = args.satoru
    env_set = bool(os.environ.get("SATORU_GBA"))
    tried = []

    for candidate in satoru_candidates(explicit):
        if not candidate.is_file():
            tried.append(candidate)
            continue
        data, error = check_satoru(candidate)
        if error:
            if explicit or env_set:
                raise SystemExit(red(f"ERRORE: {candidate}: {error}"))
            tried.append(candidate)
            continue
        sha = hashlib.sha256(data).hexdigest()
        note = KNOWN_SATORU.get(sha, "build non riconosciuta")
        print()
        print(f"Emulatore: {candidate}")
        print(f"  {format_size(len(data))} byte, SHA-256 {sha}")
        print(f"  {note}")
        return candidate, data, note

    if explicit or env_set:
        raise SystemExit(red(
            "ERRORE: satoru.gba non trovato o non valido. "
            "Usa --satoru PERCORSO oppure esegui ./build-satoru.sh."
        ))

    print()
    print(yellow("satoru.gba non trovato."))
    build_script = Path(__file__).resolve().parent / "build-satoru.sh"

    while True:
        print("  1) Compila Satoru ora con build-satoru.sh (serve devkitARM)")
        print("  2) Indica il percorso di un satoru.gba esistente")
        print("  q) Esci")
        raw = read_input("Scelta [1]: ").strip() or "1"
        if raw.lower() in {"q", "quit", "esci"}:
            raise SystemExit(1)
        if raw == "1":
            if args.yes:
                raise SystemExit(red(
                    "ERRORE: --yes non compila automaticamente Satoru. "
                    "Esegui ./build-satoru.sh e riprova."
                ))
            if not build_script.is_file():
                print(red(f"Non trovo {build_script}."))
                continue
            print()
            print(bold("Compilo Satoru (puo' richiedere qualche minuto)..."))
            result = subprocess.run(["bash", str(build_script)], cwd=str(build_script.parent))
            if result.returncode != 0:
                print(red("Compilazione fallita. Controlla devkitARM e riprova."))
                continue
            data, error = check_satoru(build_script.parent / "satoru.gba")
            if error:
                print(red(f"ERRORE: build completata ma satoru.gba non valido: {error}"))
                continue
            path = build_script.parent / "satoru.gba"
            sha = hashlib.sha256(data).hexdigest()
            note = KNOWN_SATORU.get(sha, "build non riconosciuta")
            print(green(f"Satoru compilato: {path}"))
            print(f"  {format_size(len(data))} byte, SHA-256 {sha}")
            print(f"  {note}")
            return path, data, note
        if raw == "2":
            while True:
                entered = read_input("Percorso di satoru.gba: ").strip()
                if entered.lower() in {"q", "quit", "esci"}:
                    raise SystemExit(1)
                path = Path(entered.strip().strip('"').strip("'")).expanduser()
                if not path.is_absolute():
                    path = (Path.cwd() / path).resolve()
                else:
                    path = path.resolve()
                data, error = check_satoru(path)
                if error:
                    print(red(f"Non valido: {error}"))
                    continue
                sha = hashlib.sha256(data).hexdigest()
                note = KNOWN_SATORU.get(sha, "build non riconosciuta")
                return path, data, note
        print(red("Scelta non valida."))


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def default_output(rom: GbcInfo) -> Path:
    return Path.cwd() / "out" / (rom.path.stem + ".gba")


def pick_output(rom: GbcInfo, args: argparse.Namespace) -> Path:
    if args.out:
        out = args.out.expanduser()
        if not out.is_absolute():
            out = Path.cwd() / out
        if out.exists() and out.is_dir():
            out = out / (rom.path.stem + ".gba")
        elif str(args.out).endswith(("/", os.sep)):
            out = out / (rom.path.stem + ".gba")
        elif out.suffix == "":
            out = out.with_suffix(".gba")
        elif out.suffix.lower() != ".gba":
            raise SystemExit(red("ERRORE: il file di output deve finire in .gba."))
    else:
        out = default_output(rom)
        if not args.yes:
            raw = read_input(f"\nFile di output [{out}]: ").strip()
            if raw:
                out = Path(raw).expanduser()
                if not out.is_absolute():
                    out = Path.cwd() / out
                if out.exists() and out.is_dir():
                    out = out / (rom.path.stem + ".gba")
                elif str(raw).endswith(("/", os.sep)):
                    out = out / (rom.path.stem + ".gba")
                elif out.suffix == "":
                    out = out.with_suffix(".gba")

    out = out.resolve()
    if out.suffix.lower() != ".gba":
        raise SystemExit(red("ERRORE: il file di output deve finire in .gba."))
    if out == rom.path:
        raise SystemExit(red("ERRORE: input e output coincidono."))

    if out.exists():
        if not args.force:
            if args.yes or not sys.stdin.isatty():
                raise SystemExit(red(
                    f"ERRORE: {out} esiste gia'. Usa --force per sovrascrivere."
                ))
            if not ask_yes_no(f"{out} esiste gia'. Sovrascrivere?", default=False):
                raise SystemExit(1)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SystemExit(red(f"ERRORE: non posso creare la cartella di output: {exc}"))
    return out


def build_and_verify(
    satoru_path: Path,
    satoru_data: bytes,
    rom: GbcInfo,
    out_path: Path,
) -> Tuple[str, int]:
    try:
        rom_data = rom.path.read_bytes()
    except OSError as exc:
        raise SystemExit(red(f"ERRORE: non riesco a rileggere la ROM: {exc}"))

    result = satoru_data + rom_data
    tmp_path = out_path.with_name(out_path.name + ".part")
    try:
        with open(tmp_path, "wb") as handle:
            handle.write(result)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, out_path)
    except OSError as exc:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise SystemExit(red(f"ERRORE: scrittura fallita: {exc}"))

    try:
        written = out_path.read_bytes()
    except OSError as exc:
        raise SystemExit(red(f"ERRORE: non riesco a verificare l'output: {exc}"))

    checks = [
        ("dimensione", len(written) == len(satoru_data) + len(rom_data)),
        ("logo GBA", written[0x04:0xA0] == GBA_LOGO),
        ("byte fisso 0xB2", written[0xB2] == 0x96),
        ("checksum GBA", written[0xBD] == gba_header_checksum(written)),
        ("ROM GB incorporata", written[len(satoru_data):] == rom_data),
        ("header GB a offset", written[len(satoru_data) + 0x104:
                                     len(satoru_data) + 0x108] == GB_LOGO[:4]),
    ]
    failed = [name for name, ok in checks if not ok]
    if failed:
        try:
            out_path.unlink()
        except OSError:
            pass
        raise SystemExit(red(
            "ERRORE: verifica fallita (" + ", ".join(failed) + "). "
            "Il file di output e' stato rimosso."
        ))

    return hashlib.sha256(written).hexdigest(), len(satoru_data)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def choose_game() -> str:
    print()
    print("Quale gioco vuoi convertire?")
    print("  1) Oracle of Ages    (header GB: ZELDA NAYRU)")
    print("  2) Oracle of Seasons (header GB: ZELDA DIN)")
    while True:
        raw = read_input("Scelta [1]: ").strip().lower() or "1"
        if raw in {"1", "a", "ages", "oracle of ages"}:
            return "ages"
        if raw in {"2", "s", "seasons", "oracle of seasons"}:
            return "seasons"
        print(red("Scelta non valida: digita 1 o 2."))


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="oracle-gba.py",
        description=(
            "Converte Oracle of Ages / Oracle of Seasons da .gbc a .gba "
            "con l'emulatore Satoru incorporato."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Esempi:\n"
            "  ./oracle-gba.py\n"
            "  ./oracle-gba.py --game ages\n"
            "  ./oracle-gba.py --game seasons --rom 'Oracle of Seasons (USA).gbc'\n"
            "  ./oracle-gba.py --game ages --rom gioco.gbc --out out/ages.gba --force\n"
            "  ./oracle-gba.py --game ages --satoru logs/satoru60.gba\n"
        ),
    )
    parser.add_argument("--game", choices=("ages", "seasons"),
                        help="gioco da convertire (se manca, viene chiesto)")
    parser.add_argument("--rom", type=Path,
                        help="ROM .gbc da usare (salta la ricerca automatica)")
    parser.add_argument("--out", type=Path,
                        help="file .gba di output (default: out/<nome>.gba)")
    parser.add_argument("--satoru", type=Path,
                        help="binario satoru.gba (default: ricerca automatica)")
    parser.add_argument("--rom-dir", action="append", default=[], metavar="DIR",
                        help="cartella extra dove cercare le ROM (ripetibile)")
    parser.add_argument("--force", action="store_true",
                        help="sovrascrive il file di output se esiste")
    parser.add_argument("--yes", action="store_true",
                        help="usa i default senza chiedere (per script)")
    parser.add_argument("--no-color", action="store_true",
                        help="disabilita i colori")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {VERSION}")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    global COLOR
    args = parse_args(argv)
    if args.no_color:
        COLOR = False

    banner()

    if args.rom:
        rom_path = args.rom.expanduser().resolve()
        if not rom_path.is_file():
            print(red(f"ERRORE: ROM non trovata: {rom_path}"), file=sys.stderr)
            return 1
        info = inspect_gbc(rom_path)
        if info is None:
            print(red(
                "ERRORE: la ROM indicata non ha un header Game Boy valido."
            ), file=sys.stderr)
            return 1
        if args.game and info.game != args.game:
            print(red(
                f"ERRORE: la ROM e' {GAMES[info.game]['name']}, "
                f"non {GAMES[args.game]['name']}."
            ), file=sys.stderr)
            return 1
        game = args.game or info.game
    else:
        game = args.game or choose_game()

    rom = pick_rom(game, args)
    try:
        data = rom.path.read_bytes()
    except OSError as exc:
        print(red(f"ERRORE: non riesco a leggere la ROM: {exc}"), file=sys.stderr)
        return 1

    errors, warnings = validate_gbc(data, rom, game)
    print()
    print(f"ROM scelta: {bold(str(rom.path))}")
    print(f"  {GAMES[game]['name']} - regione {rom.region} - "
          f"{format_size(rom.size)} byte")
    print(f"  CRC32 {rom.crc32_hex} - SHA-256 {rom.sha256}")
    for warning in warnings:
        print(yellow("  Nota: " + warning))
    if errors:
        print(red("\nLa ROM non e' valida per la conversione:"))
        for error in errors:
            print(red("  - " + error))
        return 1

    satoru_path, satoru_data, satoru_note = find_satoru(args)
    out_path = pick_output(rom, args)
    if out_path == satoru_path.resolve():
        print(red("ERRORE: l'output non puo' sovrascrivere satoru.gba."),
              file=sys.stderr)
        return 1

    print()
    print(bold("Riepilogo"))
    print(f"  Gioco:      {GAMES[game]['name']}")
    print(f"  ROM:        {rom.path}")
    print(f"  Emulatore:  {satoru_path}")
    print(f"  Output:     {out_path}")
    print(dim("  Satoru viene copiato in testa; la ROM .gbc resta byte-identica."))

    sha, offset = build_and_verify(satoru_path, satoru_data, rom, out_path)

    print()
    print(green("FATTO."))
    print(f"  File .gba:    {out_path}")
    print(f"  Dimensione:   {format_size(out_path.stat().st_size)} byte")
    print(f"  SHA-256:      {sha}")
    print(f"  ROM GB @:     0x{offset:X} ({offset})")
    print(f"  ROM GB:       {rom.crc32_hex} (CRC32), {format_size(rom.size)} byte")
    print("  Header GBA:   valido (logo, 0x96, checksum)")
    print()
    print("Avvio:")
    print("  - mGBA: apri il file .gba.")
    print("  - GBA reale: flashcart in modalita' GBA, salvataggio SRAM 32 KiB.")
    print("  - Menu Satoru: Select+L.  Cambio schermo: L+Left.")
    if "Full 240x160" not in satoru_note:
        print(yellow(
            "  - Questa build di Satoru potrebbe partire in Normal: premi "
            "L+Left fino a Full."
        ))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nOperazione annullata.", file=sys.stderr)
        sys.exit(130)
