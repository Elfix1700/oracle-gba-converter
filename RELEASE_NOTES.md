# v1.0.0 — Oracle GBA Converter

**Data:** 7 dicembre 2026

Prima release pubblica del convertitore CLI che trasforma le ROM Game Boy Color
di **Oracle of Ages** e **Oracle of Seasons** in veri ROM `.gba` per Game Boy
Advance, con l'emulatore **Satoru** incorporato e il default **Full 240×160**.

## Cosa include

- **Menu interattivo** in italiano: scelta del gioco, ricerca automatica delle
  ROM `.gbc`, elenco con regione e CRC32, selezione manuale del file.
- **Supporto a dump USA, Europa e Australia** (e in generale a qualsiasi dump
  con header Game Boy valido). Il gioco viene riconosciuto dal titolo interno,
  non solo dal nome del file.
- **Validazione della ROM**: logo Nintendo, checksum header, titolo interno,
  MBC5 + RAM + batteria, dimensione 2 MiB.
- **Unione verificata**: `satoru.gba + ROM .gbc`; il file finale viene riaperto
  e controllato (header GBA, logo, byte `0x96`, checksum, ROM incorporata
  byte-identica).
- **`build-satoru.sh`**: compila Satoru dal commit fissato
  `c17aeec74f6c517aca72331114ab7a4167627ada` e applica la patch che imposta
  **Full 240×160** alla prima accensione.
- **`publish-github.sh`**: pubblicazione automatica del repository, con
  descrizione, topics, release e `satoru.gba` già definiti. L'unica
  interazione è il login GitHub. Non pubblica ROM.
- Documentazione tecnica e checklist per il test su GBA reale.

## ROM europee verificate

| Gioco | CRC32 | SHA-256 |
|---|---|---|
| Oracle of Seasons (Europe) | `DBAC1357` | `35fd809a21df04c7dac16cf76f7cc5d04017e3beabca102d2e378912a48539d9` |
| Oracle of Ages (Europe) | `5933E3FA` | `dbbb897a003654abfef7eadbfd401421e247e0c37319e947e5c80099f8f7ab86` |

Queste due ROM sono state usate per i test di conversione e in mGBA. I dump
USA e australiani sono accettati dal controllo strutturale, ma non sono stati
provati singolarmente.

## Test eseguiti

- Conversione delle due ROM europee: il `.gba` prodotto ha lo stesso SHA-256
  dei deliverable già verificati (Satoru 191.912 byte + ROM 2.097.152 byte).
- Avvio in **mGBA 0.10.5**, schermo Full 240×160, titolo, lingua, creazione
  file, intro, gameplay, movimento e scrolling.
- Persistenza del file di gioco dopo chiusura e riapertura di mGBA.
- Controllo del rifiuto di una ROM del gioco sbagliato e di un `satoru.gba`
  non valido.
- Variante 60 fps: il convertitore accetta un binario Satoru separato con
  `--satoru`; il default resta Auto.

## Requisiti

- Python 3.8+ per il convertitore.
- Un `satoru.gba`: compilato con `./build-satoru.sh` (richiede devkitPro e
  devkitARM) oppure fornito con `--satoru`.
- Per il solo convertitore: nessuna dipendenza Python esterna.

## Installazione rapida

```bash
git clone https://github.com/Elfix1700/oracle-gba-converter.git
cd oracle-gba-converter
./build-satoru.sh
python3 oracle-gba.py
```

## Asset

- Il codice sorgente è disponibile negli archivi automatici di GitHub.
- La release include `satoru.gba`, l'emulatore compilato dalla patch del
  progetto: **non contiene ROM**. La build di riferimento usata nei test
  è di 191.912 byte, SHA-256
  `08dc1c6e255c9a4504a9559508264867062e905f16d503b22abca8ff34964906`.
  Se scarichi solo il sorgente, esegui `./build-satoru.sh` per produrlo.
- Nessuna ROM di gioco è inclusa o scaricata.

## Limiti noti

- Il full screen è uno **stretch software** (160×144 → 240×160), non una
  conversione nativa: non è pixel-perfect.
- Su GBA reale Satoru può essere più lento del GBC; il default `Auto` privilegia
  la velocità. La variante 60 fps è opzionale.
- Il salvataggio dal menu di pausa del gioco non è stato verificato durante il
  prologo di Ages; la persistenza del file è stata verificata in mGBA.
- Test su hardware fisico non eseguito da questo progetto.

## Licenza

Script e documentazione: **GPL-2.0-or-later**. Satoru è di Excalica, basato su
Goomba/Goomba Color/Jagoomba Color/MiGoomba; le modifiche di Excalica sono
GPL-2.0-or-later, mentre il codice storico non ha una licenza. Vedi il file
`LICENSE` e il README di Satoru. Oracle e Game Boy sono marchi Nintendo;
questo progetto non è affiliato a Nintendo e non distribuisce ROM.
