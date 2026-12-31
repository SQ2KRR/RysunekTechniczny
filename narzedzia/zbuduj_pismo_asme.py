"""Buduje kroje „Rysunek ASME” z IBM Plex Sans. Uruchamiany ręcznie, gdy zmienia się zestaw znaków.

ASME Y14.5 każe pisać wymiar calowy bez zera z przodu: .394 zamiast 0.394, a TechDraw tego nie umie.
Zamiana wymiaru na zwykły tekst zerwałaby jego związek z modelem. Dlatego zero znika dopiero w kroju
pisma: TechDraw nadal mierzy i zapisuje 0.394, a litera „0” przed kropką nie ma rysunku.
Tak samo znika przecinek dziesiętny: FreeCAD z polskimi ustawieniami regionu zapisuje 0,394, a ASME zna tylko kropkę.
Kto otworzy plik bez tego kroju, zobaczy 0.394 lub 0,394, czyli nadal prawdziwą wartość.

    pip install fonttools
    python3 narzedzia/zbuduj_pismo_asme.py
"""
from pathlib import Path

from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

DODATEK = Path(__file__).resolve().parents[1] / 'RysunekTechniczny'
ZRODLO = DODATEK / 'czcionki' / 'IBMPlexSans-Regular.ttf'
ZNAKI = ''.join(map(chr, range(32, 127))) + 'Ø±×°²³µ·–—−„”’ąćęłńóśźżĄĆĘŁŃÓŚŹŻ'
KROPKA = '''
@cyfra = [zero one two three four five six seven eight nine];
@separator = [period comma];
feature calt {
    lookup kropka {
        sub @cyfra comma' @cyfra by period;
    } kropka;
'''
BEZ_ZERA = '''
    lookup bezzera {
        ignore sub [@cyfra @separator] zero' period;
        sub zero' period by zero.brak;
    } bezzera;
'''
KONIEC = '} calt;'


def belka(pioro, *rogi):
    pioro.moveTo(rogi[0])
    for r in rogi[1:]:
        pioro.lineTo(r)
    pioro.closePath()


def glebokosc(p, g=62):
    """↧ strzałka w dół od kreski: głębokość otworu."""
    belka(p, (60, 640), (60, 640 + g), (540, 640 + g), (540, 640))
    belka(p, (300 - g // 2, 200), (300 - g // 2, 640), (300 + g // 2, 640), (300 + g // 2, 200))
    belka(p, (300, 0), (150, 230), (450, 230))


def poglebienie(p, g=62):
    """⌴ pogłębienie walcowe."""
    belka(p, (40, 90), (40, 600), (40 + g, 600), (40 + g, 90 + g), (560 - g, 90 + g), (560 - g, 600), (560, 600), (560, 90))


def poglebienie_stozkowe(p, g=62):
    """⌵ pogłębienie stożkowe."""
    belka(p, (300, 60), (20, 600), (20 + g + 10, 600), (300, 60 + 2 * g), (580 - g - 10, 600), (580, 600))


NOWE = {'glebokosc': (0x21A7, glebokosc), 'poglebienie': (0x2334, poglebienie), 'poglebienieStozkowe': (0x2335, poglebienie_stozkowe),
        'zero.brak': (None, lambda p: None)}


def wytnij():
    opcje = subset.Options(layout_features=[], name_IDs=['*'], notdef_outline=True, hinting=False)
    kroj = subset.load_font(str(ZRODLO), opcje)
    wycinacz = subset.Subsetter(opcje)
    wycinacz.populate(text=ZNAKI)
    wycinacz.subset(kroj)
    return kroj


def dodaj_znaki(kroj):
    kolejnosc = kroj.getGlyphOrder() + list(NOWE)
    for nazwa, (kod, rysuj) in NOWE.items():
        pioro = TTGlyphPen(None)
        rysuj(pioro)
        kroj['glyf'].glyphs[nazwa] = pioro.glyph()
        kroj['hmtx'].metrics[nazwa] = (600 if kod else 0, 0)
        if kod:
            for tablica in kroj['cmap'].tables:
                if tablica.isUnicode():
                    tablica.cmap[kod] = nazwa
    kroj.setGlyphOrder(kolejnosc)
    kroj['glyf'].glyphOrder = kolejnosc
    kroj['maxp'].numGlyphs = len(kolejnosc)
    for nazwa in NOWE:
        kroj['glyf'][nazwa].recalcBounds(kroj['glyf'])


def nazwij(kroj, rodzina):
    """Licencja OFL zastrzega nazwę „Plex”, więc zmieniony krój musi mieć własną."""
    plik = rodzina.replace(' ', '')
    wpisy = {1: rodzina, 2: 'Regular', 3: plik + ' 1.0', 4: rodzina, 6: plik, 16: None, 17: None, 7: None,
             0: 'Copyright © 2017 IBM Corp. Modified by SQ2KRR 2026: ASME symbols, leading zero.'}
    for nr, tekst in wpisy.items():
        kroj['name'].removeNames(nameID=nr)
        if tekst:
            kroj['name'].setName(tekst, nr, 3, 1, 0x409)
            kroj['name'].setName(tekst, nr, 1, 0, 0)


for rodzina, regula in (('Rysunek ASME Inch', KROPKA + BEZ_ZERA + KONIEC), ('Rysunek ASME Metric', KROPKA + KONIEC)):
    kroj = wytnij()
    dodaj_znaki(kroj)
    addOpenTypeFeaturesFromString(kroj, regula)
    nazwij(kroj, rodzina)
    cel = DODATEK / 'czcionki' / (rodzina.replace(' ', '') + '.ttf')
    kroj.save(str(cel))
    TTFont(str(cel))    # czy plik da się odczytać
    print(cel.name, cel.stat().st_size)
