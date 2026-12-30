"""Pobiera kroje i licencje do folderu dodatku. Potrzebne tylko przy zmianie krojów, nigdy w FreeCAD.

    pip install fonttools
    python3 narzedzia/pobierz_kroje.py

Każdy plik ma stałą rewizję i sumę kontrolną, więc wynik jest zawsze taki sam.
"""
import sys
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from fontTools.ttLib import TTFont

DODATEK = Path(__file__).resolve().parents[1] / 'RysunekTechniczny'
sys.path.insert(0, str(DODATEK))

import rt_podpis_odreczny as podpis  # noqa: E402
from rt_typografia_historyczna import ZNAKI, ZRODLO, sprawdz  # noqa: E402
from rt_typografia_planszy import KROJE_02, LICENCJE_02, ZNAKI_DODATKOWE  # noqa: E402

LIMIT = 4 * 1024 * 1024


def pobierz(adres, skrot):
    with urlopen(ZRODLO + adres, timeout=30) as odpowiedz:
        dane = odpowiedz.read(LIMIT + 1)
    sprawdz(dane, skrot, adres)
    return dane


def sprawdz_znaki(nazwa, dane, wymagane):
    with TTFont(BytesIO(dane)) as font:
        brak = set(map(ord, wymagane)) - set(font.getBestCmap())
    if brak:
        raise ValueError(f'{nazwa}: brak znaków ' + ''.join(map(chr, sorted(brak))))


def zasoby():
    for rola, (folder, nazwa, skrot, _) in KROJE_02.items():
        dane = pobierz(f'{folder}/{nazwa}', skrot)
        sprawdz_znaki(nazwa, dane, ZNAKI_DODATKOWE if rola == 'symbole' else ZNAKI)
        yield nazwa, dane
    for folder, skrot in LICENCJE_02.items():
        yield f'{folder}-OFL.txt', pobierz(f'{folder}/OFL.txt', skrot)
    # Krój podpisów nie ma polskich liter (dodatek składa je sam), więc omija kontrolę znaków.
    folder, nazwa, skrot = podpis.KROJ
    yield nazwa, pobierz(f'{folder}/{nazwa}', skrot)
    yield f'{folder}-OFL.txt', pobierz(f'{folder}/OFL.txt', podpis.LICENCJA)


if __name__ == '__main__':
    komplet = dict(zasoby())  # zapis dopiero po sprawdzeniu wszystkich plików
    for nazwa, dane in komplet.items():
        (DODATEK / 'fonty_historyczne' / nazwa).write_bytes(dane)
    print(f'Zapisano {len(komplet)} plików.')
