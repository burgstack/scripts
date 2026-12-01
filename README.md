# Personal Scripts & Utilities

Raccolta di script bash e utility da riga di comando per ambienti Linux.

## Installazione

Da eseguire una sola volta su una nuova macchina.

1. **Clonare il repository:**

   ```bash
   git clone https://github.com/burgstack/scripts.git ~/scripts
   ```

2. **Creare la cartella per i comandi personali:**

   ```bash
   mkdir -p ~/.local/bin
   ```

3. **Verificare che `~/.local/bin` sia nel `$PATH`.**
   Se non è già impostato nel `~/.bashrc`:

   ```bash
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc
   ```


## `ppt2pptx`

Script per la conversione automatizzata di file di presentazione legacy Microsoft PowerPoint (`.ppt`) nel moderno formato OpenXML (`.pptx`) sfruttando il motore headless di LibreOffice Impress.

### Requisiti

LibreOffice Impress installato sulla macchina:

```bash
sudo apt update && sudo apt install -y libreoffice-impress
```

### Installazione

```bash
ln -sf ~/scripts/ppt2pptx ~/.local/bin/ppt2pptx
chmod +x ~/scripts/ppt2pptx
```

### Utilizzo

**1. Conversione in blocco nella cartella corrente**

Senza argomenti, vengono analizzati e convertiti tutti i file `.ppt` della cartella corrente:

```bash
ppt2pptx
```

**2. Conversione di un singolo file**

Il percorso del file va passato come argomento:

```bash
ppt2pptx presentazione.ppt
```

**3. Conversione ricorsiva di un'intera directory**

Passando una directory, vengono cercati ricorsivamente tutti i `.ppt` e generati i relativi `.pptx` nella stessa posizione:

```bash
ppt2pptx ~/Documenti/Slide/
```

### Integrazione con DeckCraft

Lo script non dipende da DeckCraft (i `.pptx` si aprono con qualsiasi programma), ma è l'uso abituale: i file generati si aprono direttamente con il lettore/editor di presentazioni DeckCraft:

```bash
deckcraft presentazione.pptx
```

## `stremio_link.py`

Traduce i link di avviso di Stremio Web (`https://www.stremio.com/translation/it/warning#...`) nel link diretto di download, che si trova URL-encoded dopo il `#`.

### Requisiti

Python 3. Solo per gli appunti servono `wl-clipboard` (Wayland) oppure `xclip` (X11):

```bash
sudo apt install -y wl-clipboard xclip
```

### Installazione

```bash
ln -sf ~/scripts/stremio_link.py ~/.local/bin/stremio_link.py
chmod +x ~/scripts/stremio_link.py
```

### Utilizzo

```bash
stremio_link.py 'LINK'              # stampa il link diretto
stremio_link.py 'LINK1' 'LINK2'     # più link insieme
cat link.txt | stremio_link.py      # legge da stdin, uno per riga
stremio_link.py                     # da terminale, legge dagli appunti
stremio_link.py --copy 'LINK'       # copia il risultato negli appunti
stremio_link.py --open 'LINK'       # apre il link nel browser predefinito
stremio_link.py --all 3 'LINK'      # questo episodio e i 2 successivi
stremio_link.py --help              # mostra tutte le opzioni con degli esempi
```

I link vanno messi tra apici, altrimenti la shell può interpretare caratteri come `&`.