"""Zapis wymiarów i opisów według ASME Y14.5. Czysty tekst, bez FreeCAD.

Wejściem jest zawsze zapis europejski w milimetrach, bo na nim pracuje cała automatyka.
Wartości mierzone zostają w rękach TechDraw: tutaj zmienia się tylko otoczenie liczby.
"""
import re

from rt_jednostki import MM_W_CALU, format_calowy, napis_w_calach

NORMY = {'iso': 'ISO', 'asme': 'ASME Y14.5'}
GLEBOKOSC = '↧'
MIEJSCA = 3
MOLET = {'Molet prosty': 'STRAIGHT KNURL', 'Molet skośny': 'DIAGONAL KNURL', 'Molet krzyżowy': 'DIAMOND KNURL',
         'Faktura powierzchni': 'SURFACE TEXTURE'}


def bez_zera(tekst):
    """0.394 → .394. Tylko dla napisów, których TechDraw nie mierzy; w wymiarach robi to krój pisma.
    Skok gwintu metrycznego zostaje w milimetrach, więc zachowuje zero: M5X0.8."""
    return re.sub(r'(?<![\d.,X])0(?=\.\d)', '', tekst)


def _dlugosc(tekst, cale):
    v = float(tekst.replace(',', '.'))
    return bez_zera(f'{v / MM_W_CALU:.{MIEJSCA}f}') if cale else f'{v:g}'


def _gwint_metryczny(m):
    """'M16', 'M20 × 1,5 LH – 6g' → 'M16X2', 'M20X1.5-6g-LH': ASME B1.13M zawsze podaje skok."""
    from rt_dane_gwintow import SKOKI_ZWYKLE
    srednica = float(m['d'].replace(',', '.'))
    skok = float(m['p'].replace(',', '.')) if m['p'] else SKOKI_ZWYKLE.get(srednica)
    return (f'M{srednica:g}' + (f'X{skok:g}' if skok else '')
            + (f"-{m['klasa']}" if m['klasa'] else '') + ('-LH' if m['lewy'] else ''))


def gwint(tekst):
    tekst = re.sub(r'\bM(?P<d>\d+(?:[.,]\d+)?)(?:\s*×\s*(?P<p>\d+(?:[.,]\d+)?))?(?P<lewy> LH)?(?:\s*–\s*(?P<klasa>\d\w+))?',
                   _gwint_metryczny, tekst)
    return re.sub(r'(UN(?:C|F|EF))( LH)?\s*–\s*(\d[AB])', lambda m: f'{m[1]}-{m[3]}' + (' LH' if m[2] else ''), tekst)


def _okrag_podzialowy(tekst):
    """'Ø%.0f PCD; 6 × Ø9 (60°)' → '6 × Ø9 EQL SP ON Ø%.0f BC'. Równy podział amerykański warsztat czyta z EQL SP."""
    m = re.fullmatch(r'(Ø\S+) PCD(?:; (\d+ × Ø\S+) \([^)]*°\))?', tekst)
    if not m:
        return re.sub(r'\bPCD\b', 'BC', tekst)
    return f'{m[2]} EQL SP ON {m[1]} BC' if m[2] else f'{m[1]} BC'


def podpis_przekroju(tekst):
    """„Przekrój A–A” → „SECTION A-A”, w każdym języku okna. Odstępy na końcu zostają: rozróżniają podpisy na kolejnych arkuszach."""
    m = re.search(r'\b([A-Z])\s*[–—-]\s*\1(\s*)$', tekst)
    return f'SECTION {m[1]}-{m[1]}{m[2]}' if m else tekst.upper().replace('–', '-')


def zapisz(tekst, *, cale, slowa_glebokosci=(), nazwy_moletu=()):
    """Napis lub format wymiaru w notacji ASME. nazwy_moletu: pary (nazwa w języku programu, nazwa amerykańska)."""
    for nazwa, amerykanska in nazwy_moletu:
        tekst = re.sub('^' + re.escape(nazwa) + ' P', amerykanska + ' P ', tekst)
    tekst = _okrag_podzialowy(format_calowy(tekst) if cale else tekst)
    tekst = gwint(tekst)
    for slowo in (', gł.', *slowa_glebokosci):
        tekst = re.sub(re.escape(slowo) + r'\s*(\d+(?:[.,]\d+)?)', lambda m: f' {GLEBOKOSC} ' + _dlugosc(m[1], cale), tekst)
    tekst = bez_zera(napis_w_calach(tekst)) if cale else re.sub(r'(?<=\d),(?=\d)', '.', tekst)
    tekst = re.sub(r'^(\d+)\s*×\s*', r'\1X ', tekst)
    tekst = re.sub(r'(?<=; )(\d+)\s*×\s*', r'\1X ', tekst)
    return re.sub(r'\s*×\s*', ' X ', tekst)
