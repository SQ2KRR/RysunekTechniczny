"""Izometria na arkuszu wykonawczym: z której strony widać najwięcej.

Plakat pokazuje czoło części, a warsztat potrzebuje widoku, na którym widać kieszenie, żebra i otwory.
Zamknięty tył pudełka jest „czołem”, ale niczego nie tłumaczy.
"""
from itertools import product
from math import sqrt

from rt_cechy import jednostkowy, prostopadly
from rt_geometria import skalarny, wektorowy
from rt_izometria import osie_izometrii
from rt_promien_cad import Promienie

DOMYSLNY = (1, -1, 1)     # przód, lewo, góra, czyli te strony, które pokazują rzuty europejskie
PRZEWAGA = 1.12           # inny kierunek musi pokazywać wyraźnie więcej, bo zwykły łatwiej skojarzyć z rzutami
OD_DOLU = 1.25            # widok od spodu jest trudniejszy do odczytania
LIMIT_SCIAN = 60          # największe ściany; drobne niczego nie rozstrzygają
LIMIT_BRYLY = 3000        # siatka większej bryły liczyłaby się dłużej niż sam widok


def osie_ze_znakow(n, x, znaki):
    n = jednostkowy(n)
    x = prostopadly(n, x)
    y = wektorowy(n, x)
    if znaki == DOMYSLNY:
        return osie_izometrii(n, x)
    a, b, c = znaki
    kierunek = jednostkowy(tuple(a * p + b * q + c * r for p, q, r in zip(n, x, y)))
    poziom = jednostkowy(wektorowy(y, kierunek))
    return kierunek, poziom


def najlepsze_znaki(widoczne):
    """widoczne: {znaki: suma ważona widocznych ścian}."""
    def ocena(znaki):
        kara = 1. if znaki == DOMYSLNY else PRZEWAGA
        return widoczne[znaki] / (kara * (OD_DOLU if znaki[2] < 0 else 1.)), znaki == DOMYSLNY
    return max(widoczne, key=ocena)


def _sciany(ksztalt):
    from rt_glebokosci_cad import _punkt_wewnatrz
    wynik = []
    for f in sorted(ksztalt.Faces, key=lambda f: -f.Area)[:LIMIT_SCIAN]:
        p = _punkt_wewnatrz(f)
        u, v = f.Surface.parameter(p)
        p = f.Surface.value(u, v)
        wynik.append((p, f.normalAt(u, v), sqrt(f.Area)))
    return wynik


def osie_najlepsze(ksztalt, n, x):
    """(kierunek patrzenia, oś pozioma) izometrii pokazującej najwięcej ścian części."""
    if len(ksztalt.Faces) > LIMIT_BRYLY:
        return osie_izometrii(n, x)
    sciany, promienie, widoczne = _sciany(ksztalt), Promienie(ksztalt), {}
    zasieg = ksztalt.BoundBox.DiagonalLength
    for znaki in product((1, -1), repeat=3):
        kierunek = osie_ze_znakow(n, x, znaki)[0]
        widoczne[znaki] = sum(waga * odkryta for p, m, waga in sciany if (odkryta := skalarny(tuple(m), kierunek)) > .05
                              and promienie.wolna(p, kierunek, zasieg * 1e-3, 2 * zasieg))
    return osie_ze_znakow(n, x, najlepsze_znaki(widoczne))
