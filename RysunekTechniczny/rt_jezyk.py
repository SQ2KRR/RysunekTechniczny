"""Lokalizacja prezentacji, niezależna od danych i identyfikatorów CAD."""
import json
import os
import re
from functools import lru_cache
from pathlib import Path

JEZYKI = {'pl': 'Polski', 'en': 'English', 'ru': 'Русский'}
LACZNIKI = ('\n', '; ', '. ', ' — ', ': ', ' / ', ', ', ' • ')
# Stan pozycji raportu przed opisem, np. „DO UZUPEŁNIENIA: …” albo „ISTNIEJE — Przekroj: …”.
STAN = re.compile(r'([A-ZĄĆĘŁŃÓŚŹŻ]{2,}(?: [A-ZĄĆĘŁŃÓŚŹŻ]+)*)(?: — ([^:]+))?: (.+)', re.S)
KLUCZ = 'JezykInterfejsuV1'
PREF = 'User parameter:BaseApp/Preferences/Mod/RysunekTechniczny'

def jezyk(pref=None, system=None):
    wymuszony = os.environ.get('SQ2KRR_JEZYK', '')  # próby i zrzuty okien we wskazanym języku
    if pref is None and wymuszony in JEZYKI:
        return wymuszony
    if pref is None:
        try:
            import FreeCAD as App
            pref = App.ParamGet(PREF)
        except ImportError:
            pass
    zapis = pref.GetString(KLUCZ, 'auto') if pref is not None else 'auto'
    if zapis in JEZYKI:
        return zapis
    if system is None:
        try:
            from PySide import QtCore
            system = QtCore.QLocale().name()
        except ImportError:
            system = 'pl'
    kod = str(system).lower().split('_')[0].split('-')[0]
    return kod if kod in JEZYKI else 'en'

@lru_cache(maxsize=1)
def jezyk_sesji():
    return jezyk()

@lru_cache(maxsize=3)
def katalog(kod):
    if kod == 'pl':
        return {}
    if kod not in JEZYKI:
        return {}
    try:
        with Path(__file__).with_name('jezyki').joinpath(kod + '.json').open(encoding='utf-8') as plik:
            dane = json.load(plik)
        # Odstępy na brzegach należą do składanego zdania, nie do treści komunikatu.
        return {k.strip(): v.strip() for k, v in dane.items()} if isinstance(dane, dict) else {}
    except (OSError, ValueError):
        return {}  # Brak katalogu nie blokuje dodatku; pozostaje język źródłowy.

@lru_cache(maxsize=3)
def _szablony(kod):
    """[(najdłuższy stały fragment, wyrażenie, tłumaczenie)] dla wpisów z {}; najdokładniejsze pierwsze."""
    wynik = []
    for wzor, cel in katalog(kod).items():
        czesci = wzor.split('{}')
        if len(czesci) < 2 or len(re.findall(r'[^\W\d_]', wzor)) < 4:
            continue  # bez {} albo same znaki przestankowe — pasowałoby do wszystkiego
        wyrazenie = re.compile('(.*?)'.join(map(re.escape, czesci)), re.S)
        wynik.append((max(czesci, key=len), wyrazenie, cel, sum(map(len, czesci))))
    wynik.sort(key=lambda w: -w[3])
    return [w[:3] for w in wynik]


def _polyka_liste(trafienie):
    """Czy wartość po znaku przylegającym, np. Ø{}, objęła dalsze pozycje listy „a; b”."""
    return any('; ' in (w or '') and trafienie.string[p - 1:p].strip()
               for w, p in zip(trafienie.groups(), (trafienie.start(i + 1) for i in range(trafienie.re.groups))))


def _z_szablonu(tekst, kod):
    wiele = '\n' in tekst
    for staly, wyrazenie, cel in _szablony(kod):
        if wiele and '\n' not in cel:
            continue  # szablon jednego wiersza nie może połknąć całego raportu
        trafienie = wyrazenie.fullmatch(tekst) if staly in tekst else None
        if trafienie and not _polyka_liste(trafienie):
            return cel.format(*(_przetlumacz(w or '', kod) for w in trafienie.groups()))
    return None


@lru_cache(maxsize=4096)
def _przetlumacz(tekst, kod):
    """Cały tekst, szablon z {}, a na końcu części złożone przez program z osobnych komunikatów."""
    wpisy = katalog(kod)
    if not tekst or tekst in wpisy:
        return wpisy.get(tekst, tekst)
    rdzen = tekst.strip()
    if rdzen != tekst:
        return tekst.replace(rdzen, _przetlumacz(rdzen, kod), 1) if rdzen else tekst
    stan = STAN.fullmatch(tekst)
    if stan and stan[1] in wpisy:
        reszta = _przetlumacz(stan[3], kod)
        if reszta != stan[3] or _z_szablonu(tekst, kod) is None:
            return wpisy[stan[1]] + (' — ' + _przetlumacz(stan[2], kod) if stan[2] else '') + ': ' + reszta
    gotowe = _z_szablonu(tekst, kod)
    if gotowe is not None:
        return gotowe
    if tekst.endswith(':'):
        return _przetlumacz(tekst[:-1], kod) + ':'
    for lacznik in LACZNIKI:
        if lacznik in tekst:
            return lacznik.join(_przetlumacz(c, kod) for c in tekst.split(lacznik))
    return tekst


def tr(tekst, kod=None):
    """Tłumacz wyłącznie komunikaty dodatku; nie przekazuj tu danych użytkownika.

    Komunikaty powstają po polsku także głęboko w kodzie geometrii, razem z wartościami.
    Dlatego katalog przyjmuje szablony z {}, a tłumaczymy dopiero przy wyświetlaniu.
    """
    kod = kod or jezyk_sesji()
    if not isinstance(tekst, str) or not katalog(kod):
        return tekst
    return _przetlumacz(tekst, kod)


def przecinek():
    """Znak dziesiętny zgodny z językiem, taki sam jak w wymiarach TechDraw."""
    return '.' if jezyk_sesji() == 'en' else ','


def jezyk_planszy():
    """Plansze historyczne mają napisy tylko po polsku i angielsku; ich pisma nie mają cyrylicy."""
    return 'pl' if jezyk_sesji() == 'pl' else 'en'


def ustaw(pref, kod, zapisz):
    if kod not in ('auto', *JEZYKI):
        raise ValueError('Nieobsługiwany język interfejsu.')
    pref.SetString(KLUCZ, kod)
    zapisz()
