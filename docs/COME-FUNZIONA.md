# Come funziona

## Perché serve un emulatore

Un Game Boy Advance non può eseguire direttamente il codice di un Game Boy
Color. Un file `.gbc` rinominato `.gba` non parte: il GBA cerca un header GBA
valido e codice ARM/Thumb, non il codice Sharp LR35902 del GBC.

La soluzione usata qui è **Satoru**, un emulatore GB/GBC scritto per GBA. Il
file prodotto è composto da due parti:

```text
0x000000  +----------------------------------+
          | header GBA + codice di Satoru    |
          | (191.912 byte nella build tipica)|
0x02EDA8  +----------------------------------+
          | ROM Game Boy Color (2 MiB)       |
          | header GB a +0x104               |
          +----------------------------------+
```

Satoru, all'avvio, cerca una ROM GB appesa dopo il proprio codice. La trova
allineata a 4 byte e la esegue. Il file resta un singolo `.gba`: non servono
file separati sulla flashcart.

## Perché la patch Full

Satoru supporta quattro modalità:

| `stretchmode` | Modalità | Pixel attivi |
|---|---|---|
| 0 | Normal | 160×144 |
| 1 | Full | 240×160 |
| 2 | Full 4:3 | 213×160 |
| 3 | Full 10:9 | 177×160 |

Senza configurazione salvata il valore predefinito del sorgente è `0`
(Normal). La patch in `patches/satoru-fullscreen-default.patch` aggiunge, nel
ramo "prima accensione" di `readconfig()`:

```c
} else {
    stretchmode = 1;   // first start: fill the GBA screen (240x160)
}
```

Così la build parte direttamente in **Full**. La scelta viene poi salvata in
SRAM e `L + Left` continua a ciclare le modalità.

Il full screen è uno **stretch software**: 160→240 (×1,5) e 144→160 (×1,111),
nearest-neighbor. Riempie lo schermo, ma non conserva le proporzioni e non è
1:1. È l'unico modo per avere 240×160 da un gioco 160×144 su GBA, perché
l'hardware GBA non applica ai programmi GBA lo stretch hardware del GBC.

## La build di Satoru

`build-satoru.sh`:

1. clona `https://github.com/Excalica/Satoru.git` in `build/Satoru` (o usa
   `SATORU_SRC` se impostata);
2. fa il checkout del commit fissato
   `c17aeec74f6c517aca72331114ab7a4167627ada`;
3. applica la patch del default Full (se non è già applicata);
4. compila con `make` usando devkitARM;
5. copia il risultato in `./satoru.gba` e ne verifica header, game code e
   allineamento.

La build non contiene ROM. Il commit è fissato per rendere la patch
riproducibile: un aggiornamento di Satoru potrebbe spostare il contesto della
funzione `readconfig()` e far fallire l'applicazione della patch.

La release **non include** `satoru.gba`: il binario va compilato con
`build-satoru.sh` oppure indicato al convertitore quando lo chiede.

## Controlli sulla ROM .gbc

Il convertitore non si fida del nome del file:

- **logo Nintendo** a `0x104` (48 byte);
- **header checksum** a `0x14D`, calcolato su `0x134..0x14C`;
- **titolo interno** a `0x134`: `ZELDA NAYRU` per Ages, `ZELDA DIN` per Seasons;
- **flag CGB** a `0x143`: `0x80` o `0xC0`;
- **cart type** a `0x147`: `0x1B` (MBC5 + RAM + batteria);
- **ROM size** a `0x148`: `0x06` (2 MiB);
- **RAM size** a `0x149`: `0x02` (8 KiB), con avviso se diverso;
- **dimensione file**: 2.097.152 byte esatti.

Per le ROM europee vengono confrontati anche CRC32 e SHA-256 con i dump
verificati. Per USA e Australia non c'è un database di hash: vale il controllo
strutturale.

## Controlli sul binario Satoru

Prima di unire i file, il convertitore verifica che `satoru.gba`:

- sia più piccolo di 1 MiB (il solo emulatore, non una ROM già combinata);
- abbia il logo Nintendo GBA a `0x04` e il byte fisso `0x96` a `0xB2`;
- abbia il complement check GBA a `0xBD` corretto;
- abbia game code `SATR` a `0xAC`;
- abbia dimensione multipla di 4 (offset della ROM allineato).

Se una di queste condizioni fallisce, si ferma e non scrive nulla.

## Controlli sul file finale

Dopo la scrittura, il file viene riaperto e verificato:

- dimensione = `len(satoru.gba) + len(rom.gbc)`;
- logo GBA e byte `0x96`;
- checksum header GBA;
- header GB presente esattamente all'offset atteso;
- ROM appesa **byte-identica** a quella scelta.

Se un controllo fallisce, il file di output viene rimosso.

## Header GBA

Il checksum del header GBA è:

```text
complement = (-(somma(0xA0..0xBC) + 0x19)) & 0xFF
```

Per la build standard il valore è `0xD8`. Il game code `SATR` è quello di
Satoru: alcune flashcart lo usano per scegliere il tipo di salvataggio. Se il
menu della cartuccia non riconosce il ROM, impostare manualmente **SRAM 32
KiB**.

## Salvataggi

Satoru tiene la cart RAM del gioco nella SRAM del GBA:

- in mGBA la SRAM è 32 KiB e il file `.sav` viene creato accanto al `.gba`;
- su flashcart la SRAM viene scritta sulla microSD dalla cartuccia;
- il gioco vede una cartuccia MBC5 con 8 KiB di RAM e batteria;
- il game code `SATR` permette a mGBA e alle flashcart di riconoscere il tipo
  di save.

Il salvataggio del gioco (menu di pausa → Salva) scrive nella cart RAM
emulata; Satoru la copia nella SRAM GBA. La persistenza del file di gioco dopo
un riavvio è stata verificata in mGBA; il salvataggio dal menu di pausa resta
da provare su una partita avanzata o su hardware.

## Perché non si può usare un `.gba` qualsiasi come header

Il binario in testa deve essere Satoru (o un emulatore della stessa famiglia)
e deve aspettarsi una ROM appesa. Un `.gba` commerciale non cerca una ROM GB
alla fine del file e non avrebbe senso. Per questo il convertitore controlla
il game code `SATR` e la struttura del header.

## Riferimenti

- Satoru: <https://github.com/Excalica/Satoru>
- Goomba Color: <https://www.dwedit.org/gba/goombacolor.php>
- Pan Docs (header Game Boy): <https://gbdev.io/pandocs/The_Cartridge_Header.html>
- GBATEK (header GBA): <https://problemkaputt.de/gbatek.htm>
