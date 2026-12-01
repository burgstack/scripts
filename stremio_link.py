#!/usr/bin/env python3
"""Traduce i link di avviso di Stremio Web nel link diretto di download."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import webbrowser
from urllib.parse import unquote, urlsplit

# Comandi per leggere e scrivere gli appunti: wl-clipboard su Wayland, xclip su X11
LEGGI_WAYLAND = ["wl-paste", "--no-newline"]
LEGGI_X11 = ["xclip", "-selection", "clipboard", "-o"]
SCRIVI_WAYLAND = ["wl-copy"]
SCRIVI_X11 = ["xclip", "-selection", "clipboard"]

ESEMPI = """\
esempi:
  stremio_link.py 'https://www.stremio.com/translation/it/warning#http%3A%2F%2F...'
  stremio_link.py --copy 'LINK1' 'LINK2'
  stremio_link.py --all 10 'LINK'
  cat link.txt | stremio_link.py --open

senza argomenti legge i link da stdin (uno per riga); se stdin è il terminale
prova a prenderli dagli appunti e, se sono vuoti, chiede di incollarli.
"""


def avviso(messaggio):
    """Scrive su stderr, così su stdout restano solo i link."""
    # Serve a poter usare l'output in una pipe o con --copy senza messaggi in mezzo
    print(messaggio, file=sys.stderr)


def decodifica_link(link):
    """Restituisce il link vero contenuto dopo il '#'.

    Solleva ValueError con un messaggio chiaro se il link non è valido.
    """
    # Il link di download è URL-encoded dopo il '#' del link di avviso
    _, cancelletto, codificato = link.partition("#")

    # Caso 1: nessun '#' -> non è un link di avviso
    if not cancelletto:
        raise ValueError("manca il '#'")
    # Caso 2: '#' senza nulla dopo -> non c'è niente da estrarre
    if not codificato:
        raise ValueError("non c'è nulla dopo il '#'")

    # Decodifica rigorosa: byte non validi -> errore, non sostituiti in silenzio
    try:
        decodificato = unquote(codificato, errors="strict")
    except UnicodeDecodeError:
        raise ValueError("la parte dopo il '#' non è decodificabile") from None

    # Accetta solo http/https: serve anche a non far aprire a --open
    # indirizzi di altro tipo (file://, javascript:, ...).
    parti = urlsplit(decodificato)
    if parti.scheme not in ("http", "https") or not parti.netloc:
        raise ValueError("la parte dopo il '#' non è un URL http/https")
    return decodificato


def genera_varianti(url, quanti):
    """Genera 'quanti' URL consecutivi a partire dall'indice del link (.../<hash>/<indice>)."""
    # Il percorso deve finire con un indice numerico: .../<hash>/4
    parti = urlsplit(url)
    trovato = re.fullmatch(r"(.*/)(\d+)", parti.path)
    if not trovato:
        raise ValueError("il percorso non termina con un indice numerico")
    prefisso = trovato.group(1)
    inizio = int(trovato.group(2))
    # Esempio: indice 4 con quanti=3 -> .../4, .../5, .../6
    return [parti._replace(path=f"{prefisso}{i}").geturl()
            for i in range(inizio, inizio + quanti)]


def scegli_comando(wayland, x11):
    """Sceglie il comando per gli appunti in base alla sessione e a cosa è installato."""
    # Sessione Wayland -> prova prima i comandi Wayland; altrimenti prima quelli X11
    ordine = [wayland, x11] if os.environ.get("WAYLAND_DISPLAY") else [x11, wayland]
    # Usa il primo comando effettivamente installato
    for comando in ordine:
        if shutil.which(comando[0]):
            return comando
    return None


def leggi_appunti():
    """Restituisce il testo degli appunti, oppure una stringa vuota."""
    # Nessun comando disponibile -> appunti considerati vuoti
    comando = scegli_comando(LEGGI_WAYLAND, LEGGI_X11)
    if comando is None:
        return ""
    # Errore o timeout -> appunti considerati vuoti (si passa all'incolla manuale)
    try:
        risultato = subprocess.run(comando, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError):
        return ""
    return risultato.stdout if risultato.returncode == 0 else ""


def copia_appunti(testo):
    """Copia il testo negli appunti; restituisce True se ci riesce."""
    # Nessun comando disponibile -> avvisa e come installarlo
    comando = scegli_comando(SCRIVI_WAYLAND, SCRIVI_X11)
    if comando is None:
        avviso("Attenzione: per --copy serve wl-copy o xclip "
               "(sudo apt install wl-clipboard oppure sudo apt install xclip).")
        return False
    try:
        # stdout e stderr chiusi: wl-copy e xclip restano in background
        # e altrimenti terrebbero bloccato questo processo.
        risultato = subprocess.run(comando, input=testo, text=True, timeout=5,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        risultato = None
    if risultato is None or risultato.returncode != 0:
        avviso(f"Attenzione: copia negli appunti non riuscita con {comando[0]}.")
        return False
    return True


def raccogli_link(argomenti):
    """Trova i link da elaborare: argomenti, poi stdin, poi appunti, poi incolla."""
    # Caso 1: link passati come argomenti -> usa quelli
    if argomenti:
        return argomenti

    # Caso 2: stdin non è il terminale (pipe o file) -> legge da lì
    if not sys.stdin.isatty():
        testo = sys.stdin.read()
    else:
        # Caso 3: terminale senza argomenti -> prova gli appunti
        testo = leggi_appunti()
        if testo.strip():
            avviso("Nessun argomento: uso il contenuto degli appunti.")
        else:
            # Caso 4: appunti vuoti o non leggibili -> chiede di incollare i link
            avviso("Appunti vuoti o non leggibili. Incolla i link, uno per riga, "
                   "e chiudi con Ctrl-D:")
            testo = sys.stdin.read()

    # Un link per riga, ignorando le righe vuote
    return [riga.strip() for riga in testo.splitlines() if riga.strip()]


def numero_positivo(valore):
    """Tipo per argparse: intero maggiore o uguale a 1."""
    try:
        numero = int(valore)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{valore}' non è un numero intero") from None
    if numero < 1:
        raise argparse.ArgumentTypeError("deve essere almeno 1")
    return numero


def crea_parser():
    parser = argparse.ArgumentParser(
        prog="stremio_link.py",
        description="Estrae il link diretto di download dai link di avviso di Stremio Web.",
        epilog=ESEMPI,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("link", nargs="*", help="uno o più link di avviso di Stremio")
    parser.add_argument("--open", action="store_true", dest="apri",
                        help="apre ogni link nel browser predefinito")
    parser.add_argument("--copy", action="store_true", dest="copia",
                        help="copia i link negli appunti, uno per riga")
    parser.add_argument("--all", type=numero_positivo, metavar="N", dest="quanti",
                        help="genera N link consecutivi: quello passato e i successivi")
    return parser


def main():
    opzioni = crea_parser().parse_args()

    # Nessun link trovato da nessuna fonte -> errore
    link_ingresso = raccogli_link(opzioni.link)
    if not link_ingresso:
        avviso("Errore: nessun link da elaborare.")
        return 1

    risultati = []
    errori = 0
    for link in link_ingresso:
        # Link non valido -> segnala l'errore e passa al successivo
        try:
            url = decodifica_link(link)
            # Con --all genera anche i link successivi, altrimenti solo questo
            nuovi = genera_varianti(url, opzioni.quanti) if opzioni.quanti else [url]
        except ValueError as errore:
            avviso(f"Errore: {errore}: {link}")
            errori += 1
            continue
        for nuovo in nuovi:
            print(nuovo)
        risultati.extend(nuovi)

    # --copy: copia tutto in una volta, solo se c'è almeno un risultato
    if risultati and opzioni.copia:
        copia_appunti("\n".join(risultati))

    # --open: apre ogni link nel browser predefinito
    if opzioni.apri:
        for url in risultati:
            if not webbrowser.open(url):
                avviso(f"Attenzione: impossibile aprire il browser per {url}")

    # Codice di uscita 1 se almeno un link non era valido, 0 altrimenti
    return 1 if errori else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        # Ctrl-C: esce con 130 (convenzione delle shell) senza stampare il traceback
        sys.exit(130)