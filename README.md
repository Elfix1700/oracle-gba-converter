# Oracle GBA Converter

Convertitore CLI che trasforma le ROM Game Boy Color di **Oracle of Ages** e
**Oracle of Seasons** in veri ROM **`.gba`** per Game Boy Advance, con
l'emulatore **Satoru** incorporato.

Non è un rename: il file prodotto ha un header GBA valido, contiene Satoru e
la ROM `.gbc` scelta appesa byte per byte. Con la build inclusa parte in
**Full 240×160**.

> **Nessuna ROM è inclusa in questo repository.** Il convertitore non scarica
> giochi: usa soltanto il file `.gbc` che selezioni tu. Possiedi legalmente le
> ROM che converti.

## Supporto / Support

🇮🇹 La patch è gratuita e resterà gratuita: niente è bloccato dietro una donazione e chi dona non ottiene nessun vantaggio. Se ti è piaciuta e ti va di offrirmi un caffè, è del tutto facoltativo. Una donazione è un gesto di ringraziamento per il lavoro di traduzione, non un pagamento per il gioco né per i suoi contenuti.

🇬🇧 The patch is free and will stay free: nothing is locked behind a donation and donors get no perks. If you enjoyed it and want to buy me a coffee, it is entirely optional. A donation is a thank-you for the translation work, not payment for the game or its content.

☕ [Ko-fi](https://ko-fi.com/elfix)
💸 [PayPal](https://www.paypal.me/ElfixElfix)

Non affiliata a NEOWIZ / WONDER POTION. / Not affiliated with NEOWIZ / WONDER POTION.

## Cosa fa

- Chiede quale gioco convertire: **Oracle of Ages** o **Oracle of Seasons**.
- Cerca le ROM `.gbc` corrispondenti e mostra quelle trovate, con regione
  rilevata dal nome (USA, Europa, Australia, Giappone) e CRC32.
- Accetta anche un percorso manuale.
- Verifica che il file sia davvero la ROM giusta: logo Nintendo, checksum
  header, titolo interno, MBC5+RAM+batteria, dimensione 2 MiB.
- Unisce `satoru.gba` + ROM e verifica il risultato: header GBA, logo,
  checksum, ROM incorporata identica all'originale.
- Non sovrascrive nulla senza conferma (`--force` per gli script).

## Giochi e regioni

| Gioco | Titolo interno GB | USA | Europa | Australia | Giappone |
|---|---|---|---|---|---|
| Oracle of Ages | `ZELDA NAYRU` | supportata | **verificata** | supportata | supportata |
| Oracle of Seasons | `ZELDA DIN` | supportata | **verificata** | supportata | supportata |

Le versioni europee sono quelle usate nei test di conversione e in mGBA. Le
altre regioni vengono accettate se il dump è pulito (stessa struttura 2 MiB,
MBC5, header valido); non sono state provate una per una.

I dump europei verificati sono:

| Gioco | CRC32 | SHA-256 |
|---|---|---|
| Seasons EU | `DBAC1357` | `35fd809a21df04c7dac16cf76f7cc5d04017e3beabca102d2e378912a48539d9` |
| Ages EU | `5933E3FA` | `dbbb897a003654abfef7eadbfd401421e247e0c37319e947e5c80099f8f7ab86` |

## Requisiti

- **Python 3.8+** (solo libreria standard, nessun `pip install`).
- Un binario **`satoru.gba`**:
  - compilato con `./build-satoru.sh` (consigliato: applica il default Full
    240×160), oppure
  - scaricato dagli asset della release (se presente), oppure
  - fornito con `--satoru PERCORSO` (va bene anche una build con 60 fps).
- Per compilare Satoru: `git`, `make`, **devkitPro/devkitARM**. Su Arch Linux
  `devkitpro-pacman`; su Windows usare la shell MSYS2 di devkitPro.

Il convertitore funziona su Linux e macOS. Su Windows `oracle-gba.py` funziona
con Python, ma `build-satoru.sh` richiede WSL/Git Bash e devkitPro.

## Installazione

```bash
git clone https://github.com/Elfix1700/oracle-gba-converter.git
cd oracle-gba-converter

# Opzione A: compila Satoru (una volta sola)
./build-satoru.sh

# Opzione B: metti qui un satoru.gba già compilato
#   (dalla release oppure da una tua build)
```

Se `satoru.gba` non c'è, il convertitore propone di compilarlo o di indicarne
il percorso.

## Uso interattivo

```bash
python3 oracle-gba.py
```

Esempio di sessione:

```text
================================================================
  Oracle GBA Converter 1.0.0
  Oracle of Ages / Seasons .gbc  ->  .gba (Satoru)
================================================================

Quale gioco vuoi convertire?
  1) Oracle of Ages    (header GB: ZELDA NAYRU)
  2) Oracle of Seasons (header GB: ZELDA DIN)
Scelta [1]: 2

Cerco ROM .gbc di Oracle of Seasons...
ROM .gbc trovate per Oracle of Seasons:
   1) [Europa] /home/utente/Downloads/Legend of Zelda, The - Oracle of Seasons (Europe) (En,Fr,De,Es,It).gbc
      ZELDA DIN - 2.097.152 byte - CRC32 DBAC1357
   m) Inserisci un percorso manuale
   q) Esci
Scelta [1]:

File di output [out/Legend of Zelda, The - Oracle of Seasons (Europe) (En,Fr,De,Es,It).gba]:

Riepilogo
  Gioco:      Oracle of Seasons
  ROM:        /home/utente/Downloads/...gbc
  Emulatore:  .../satoru.gba
  Output:     .../out/...gba

FATTO.
  File .gba:    .../out/...gba
  Dimensione:   2.289.064 byte
  SHA-256:      ...
  ROM GB @:     0x2EDA8 (191.912)
  ROM GB:       DBAC1357 (CRC32), 2.097.152 byte
  Header GBA:   valido (logo, 0x96, checksum)
```

Il file di output predefinito è `out/<nome originale>.gba`. Per le ROM
europee il nome resta quello No-Intro, con estensione `.gba`.

## Uso non interattivo

```bash
# Dump europeo di Ages
python3 oracle-gba.py \
  --game ages \
  --rom "Legend of Zelda, The - Oracle of Ages (Europe) (En,Fr,De,Es,It).gbc" \
  --out "out/Oracle of Ages (Europe).gba"

# Stesso comando senza conferme (per script)
python3 oracle-gba.py --game seasons --rom gioco.gbc --yes

# Usare una build Satoru con 60 fps di default
python3 oracle-gba.py --game ages --rom gioco.gbc --satoru satoru60.gba

# Cercare le ROM anche in un'altra cartella
python3 oracle-gba.py --game seasons --rom-dir /media/usb/roms
```

Opzioni principali:

| Opzione | Significato |
|---|---|
| `--game ages\|seasons` | gioco da convertire |
| `--rom FILE` | ROM `.gbc` da usare |
| `--out FILE` | file `.gba` di output |
| `--satoru FILE` | binario Satoru da incorporare |
| `--rom-dir DIR` | cartella extra di ricerca (ripetibile) |
| `--force` | sovrascrive l'output esistente |
| `--yes` | usa i default senza domande |
| `--no-color` | disabilita i colori |
| `--version` | mostra la versione |

`--rom` e `--game` possono essere usati insieme; se manca `--game`, il gioco
viene riconosciuto dal titolo interno della ROM.

## Cosa produce

```text
[ header GBA + codice Satoru ][ ROM Game Boy Color ]
                              ^ offset = dimensione di satoru.gba
```

- Il file è un vero `.gba`, non un `.gbc` rinominato.
- L'header GBA (logo Nintendo, byte fisso `0x96`, checksum) è valido.
- La ROM GB inizia a un offset allineato a 4 byte e resta **byte-identica**.
- Con il `satoru.gba` di questo progetto (191.912 byte) il risultato è
  2.289.064 byte e la ROM inizia a `0x2EDA8`.
- Il game code GBA è `SATR`; su flashcart va assegnata **SRAM 32 KiB**.

Satoru riconosce la ROM appesa e la esegue; il file può essere aperto in mGBA
o copiato su una flashcart GBA (EverDrive GBA, EZ-Flash Omega, ecc.).

## Schermo e comandi

Con la build prodotta da `build-satoru.sh` il gioco parte in **Full 240×160**:
l'immagine 160×144 viene disegnata in software su tutto lo schermo GBA.
Lo stretch è ×1,5 in orizzontale e ×1,111 in verticale: riempie lo schermo, ma
non è pixel-perfect.

| Comando | Funzione |
|---|---|
| `L + Left` | cicla Normal → Full → Full 4:3 → Full 10:9 |
| `Select + L` | menu Satoru |
| `R + Select` | quick save |
| `R + Start` | caricamento quick save |

Nel menu **Display** si possono cambiare `Screen` e `Full screen fps`
(`Auto / 60 / 30 / 20 / 15`). Il default del progetto è `Auto`, che in Full
disegna un frame ogni due: è il compromesso scelto per non rallentare il GBA.
La variante a 60 fps è opzionale e costa più CPU. Il repository non include
quella build: se ne hai una, passala con `--satoru`.

## Salvataggi

Satoru scrive la cart RAM del gioco nella **SRAM GBA** (32 KiB in mGBA) e la
mantiene aggiornata. In mGBA il salvataggio è il `.sav` accanto al `.gba`.

- Su flashcart GBA: assegnare **SRAM 32 KiB** al ROM; il game code è `SATR`.
- Aspettare qualche secondo dopo il salvataggio prima di spegnere la flashcart.
- Conservare una copia del `.sav`.

Test eseguiti: creazione di un file, chiusura e riapertura di mGBA con il file
ancora presente, per entrambi i giochi europei. Il salvataggio dal **menu di
pausa** del gioco non è stato verificato durante il prologo di Ages; va provato
su una partita avanzata o su hardware reale.

## Regioni e dump

Il controllo non si basa solo sul nome del file: legge il **titolo interno**
del header GB. Una ROM USA, europea o australiana con header valido viene
accettata; un file rinominato con il gioco sbagliato viene rifiutato.

- Dimensione attesa: 2.097.152 byte (2 MiB).
- Cart type atteso: `0x1B` (MBC5 + RAM + batteria).
- Header checksum e logo Nintendo devono essere validi.
- Un header copier da 512 byte va rimosso prima della conversione.

Le versioni europee sono riconosciute anche per CRC32/SHA-256. Per USA e
Australia il progetto non mantiene un database di hash: il controllo è
strutturale, quindi usa dump No-Intro puliti.

## Test e limiti

Verificato su **mGBA 0.10.5** con le ROM europee:

- avvio del `.gba` e schermo Full 240×160;
- titolo, scelta lingua, creazione file, intro e gameplay;
- movimento e scrolling, nessun crash;
- persistenza del file dopo chiusura/riapertura dell'emulatore.

Non verificato:

- GBA fisico (serve una flashcart in modalità GBA);
- salvataggio dal menu di pausa di Ages;
- dump USA/Australia (supportati dal controllo, non provati);
- costo CPU della variante 60 fps su hardware reale.

Il full screen è uno stretch software: non è una conversione nativa e non è
pixel-perfect. Dettagli in [`docs/COME-FUNZIONA.md`](docs/COME-FUNZIONA.md) e
[`docs/TEST.md`](docs/TEST.md).

## Problemi comuni

| Problema | Causa / soluzione |
|---|---|
| `satoru.gba non trovato` | esegui `./build-satoru.sh` o passa `--satoru PERCORSO` |
| `la patch non si applica` | il sorgente in `build/Satoru` è modificato: elimina la cartella e riprova |
| `ROM non valida` | il file non è 2 MiB, ha header copier, logo/checksum errati o è il gioco sbagliato |
| L'immagine non riempie lo schermo | premi `L + Left` fino a `Full`, oppure usa la build con la patch |
| Il gioco è lento | menu Display → `Full screen fps: Auto`; la variante 60 fps costa di più |
| Il salvataggio non persiste | imposta SRAM 32 KiB sulla flashcart e aspetta prima di spegnere |
| La flashcart non avvia il file | deve essere in modalità **GBA**, non GBC |

## Licenza e crediti

Gli script e la documentazione di questo repository sono distribuiti secondo
la **GNU GPL v2 o successiva** (vedi [`LICENSE`](LICENSE)).

Il binario `satoru.gba` e la patch sono basati su **Satoru** di
[Excalica](https://github.com/Excalica/Satoru), a sua volta costruito su Goomba,
Goomba Color, Jagoomba Color e MiGoomba. Le modifiche di Excalica sono
GPL-2.0-or-later; il codice delle versioni precedenti non ha una licenza e i
diritti restano dei rispettivi autori. Leggi la licenza di Satoru prima di
ridistribuire il binario.

Oracle of Ages, Oracle of Seasons, Game Boy, Game Boy Color e Game Boy Advance
sono marchi Nintendo. Questo progetto non è affiliato a Nintendo e non include
né distribuisce ROM di gioco.
