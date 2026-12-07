# Test

Data: 7 dicembre 2026
Host: Arch Linux, kernel 7.3.7
Emulatore: mGBA 0.10.5 (Flatpak)
Satoru: commit `c17aeec74f6c517aca72331114ab7a4167627ada`, build con patch
Full 240×160, 191.912 byte.

## Conversioni verificate

| Gioco | ROM sorgente | CRC32 | Output .gba | SHA-256 output |
|---|---|---|---|---|
| Seasons EU | 2.097.152 byte | `DBAC1357` | 2.289.064 byte | `c2744cb98ff9e665cdbca063bd2d35c84d172e50bc004e542bdd6205bc9621f1` |
| Ages EU | 2.097.152 byte | `5933E3FA` | 2.289.064 byte | `8ab731ada9ccc75a7b28a32607236ac76b8eef2a1b20152d30c140d083c7de76` |

Gli hash coincidono con i deliverable già testati in mGBA. La ROM incorporata
è byte-identica all'originale; l'offset è `0x2EDA8` (191.912). L'header GBA
ha checksum `0xD8` valido e game code `SATR`.

## Test del convertitore

| Test | Esito |
|---|---|
| Menu gioco Ages/Seasons | SÌ |
| Ricerca automatica delle ROM `.gbc` | SÌ |
| Selezione manuale di un percorso | SÌ |
| Rifiuto di una ROM del gioco sbagliato | SÌ |
| Rifiuto di un file non GBC | SÌ |
| Rifiuto di un `satoru.gba` non valido | SÌ |
| Uso di un Satoru alternativo con `--satoru` | SÌ (variante 60 fps) |
| Output con nome originale `.gba` | SÌ |
| Protezione da sovrascrittura senza `--force` | SÌ |
| Verifica header/ROM incorporata dopo la scrittura | SÌ |

## Test in mGBA (ROM europee)

| Test | Esito |
|---|---|
| Boot del `.gba` | SÌ |
| Full 240×160 alla prima accensione | SÌ |
| Titolo Oracle of Seasons / Ages | SÌ |
| Scelta lingua → ITALIANO | SÌ |
| `SCEGLI UN FILE` in italiano | SÌ |
| Nuovo gioco, nome, conferma | SÌ |
| Intro, gameplay, movimento, scrolling | SÌ |
| Nessun crash/freeze | SÌ |
| File di gioco persistente dopo chiusura/riapertura | SÌ |
| `L+Left` Full → 4:3 → 10:9 → Normal → Full | SÌ |
| Salvataggio dal menu di pausa | **non eseguito** (menu non accessibile nel prologo di Ages) |

Il file di test è rimasto nella SRAM dopo la riapertura di mGBA: la persistenza
del salvataggio di gioco attraverso un power-cycle è verificata per entrambi i
giochi europei.

## Test della variante 60 fps

La variante opzionale usa un binario Satoru separato (191.920 byte). In mGBA
il menu Display mostra `Screen: Full` e `Full screen fps: 60` per entrambi i
giochi. La fluidità effettiva e il costo CPU su GBA reale non sono stati
misurati; la variante disegna ogni frame e può rallentare.

## Non testato

- GBA fisico: serve una flashcart in modalità GBA (EverDrive GBA X5, EZ-Flash
  Omega/DE, ecc.), non una flashcart formato GBC.
- Dump USA/Australia: supportati dal controllo strutturale, non provati.
- Salvataggio dal menu di pausa e power-cycle su hardware reale.
- Costo CPU della variante 60 fps su hardware.

## Checklist per GBA reale

Preparazione:

- [ ] microSD FAT32 con il `.gba` (nome semplice);
- [ ] flashcart in modalità **GBA**;
- [ ] tipo di salvataggio impostato su **SRAM 32 KiB** se richiesto;
- [ ] copia del `.sav` sul PC.

Schermo:

- [ ] l'immagine riempie tutti i 240×160 pixel all'avvio;
- [ ] nessuna banda nera dovuta all'emulatore;
- [ ] `L + Left` passa a Full 4:3, Full 10:9, Normal e di nuovo Full;
- [ ] nel menu Display (Select+L) `Screen` mostra `Full`;
- [ ] la distorsione dello stretch è accettabile.

Gioco:

- [ ] titolo corretto;
- [ ] PRESS START → lingua → ITALIANO;
- [ ] SCEGLI UN FILE → NUOVO GIOCO → nome → OK;
- [ ] primo gameplay (5 min): movimento, dialoghi, audio, scrolling;
- [ ] 30 minuti senza crash/freeze;
- [ ] velocità percepita accettabile; se no, `Full screen fps: Auto`.

Salvataggio:

- [ ] creare un file e verificare che resti dopo un riavvio;
- [ ] raggiungere un punto di salvataggio, aprire START e salvare;
- [ ] spegnere completamente, riaccendere, ricaricare il file;
- [ ] verificare che il `.sav`/`.srm` sulla microSD sia cresciuto;
- [ ] attendere qualche secondo dopo il salvataggio prima di spegnere.

Extra:

- [ ] menu Satoru: Select+L;
- [ ] quick save: R+Select; load: R+Start;
- [ ] (opzionale) variante 60 fps: verificare fluidità e velocità.

## Nota sulla licenza dei test

Le ROM usate per i test non sono incluse nel repository. Chi riproduce i test
deve usare proprie copie legalmente possedute dei giochi.
