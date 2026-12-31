"""Siatka z prętów (osłona mikrofonu, kratka) jako jedna cienka tarcza z umownym wzorem.

Setka drutów to na rzucie tysiące przecięć: liczą się minutami, a na papierze zlewają się w czarną plamę.
Tarcza ma obrys i grubość całej siatki, a wzór rysuje ten sam mechanizm co umowny molet.
"""
from collections import defaultdict
from dataclasses import dataclass
from math import atan2, cos, degrees, dist, pi, sin
from statistics import median

import FreeCAD as App
import Part

from rt_faktury import PLASZCZYZNA, Faktura, otoczka, uprosc_linie

MIN_PRETOW = 20
MIN_W_RODZINIE = 8         # tyle równoległych prętów to już rząd siatki, a nie kilka podpórek
SMUKLOSC = 3.              # najkrótsze druty przy obrzeżu okrągłej siatki też mają się liczyć
MAKS_PODZIALKA = 6.        # rzadsza krata jest czytelna taka, jaka jest
MAKS_SCIAN_PRETA = 6
BOKI_OBRYSU = 72


@dataclass(frozen=True)
class Pret:
    nr: int
    a: App.Vector
    b: App.Vector
    grubosc: float

    @property
    def kierunek(self):
        k = (self.b - self.a).normalize()
        return k if (round(k.x, 6), round(k.y, 6), round(k.z, 6)) > (0, 0, 0) else -k

    @property
    def srodek(self):
        return (self.a + self.b) * .5


def pret(nr, bryla):
    """Pręt okrągły albo płaski, rozpoznany po najdłuższej prostej krawędzi; None dla każdej innej bryły."""
    if len(bryla.Faces) > MAKS_SCIAN_PRETA:
        return None
    proste = [e for e in bryla.Edges if len(e.Vertexes) == 2 and isinstance(e.Curve, (Part.Line, Part.LineSegment))]
    if not proste:
        return None
    e = max(proste, key=lambda e: e.Length)
    grubosc = (bryla.Volume / e.Length) ** .5
    if e.Length < SMUKLOSC * grubosc or bryla.BoundBox.DiagonalLength > e.Length + 3 * grubosc:
        return None
    kier = (e.Vertexes[1].Point - e.Vertexes[0].Point).normalize()
    s, pol = bryla.CenterOfMass, kier * (e.Length / 2)     # krawędź leży na boku pręta, a potrzebna jest jego oś
    return Pret(nr, s - pol, s + pol, grubosc)


def _rodziny(prety):
    """Pręty jednakowej grubości, pogrupowane według kierunku."""
    wynik = defaultdict(list)
    for p in prety:
        k = p.kierunek
        wynik[round(p.grubosc, 2), round(k.x, 2) + 0., round(k.y, 2) + 0., round(k.z, 2) + 0.].append(p)
    return [g for g in wynik.values() if len(g) >= MIN_W_RODZINIE]


def _normalna(rodzina, inne):
    """Kierunek patrzenia na siatkę: prostopadły do dwóch rodzin albo do rzędu równoległych prętów."""
    k = rodzina[0].kierunek
    for g in inne:
        n = k.cross(g[0].kierunek)
        if n.Length > .3 and abs(g[0].grubosc - rodzina[0].grubosc) < .02 * rodzina[0].grubosc:
            return n.normalize()
    przesuniecia = [p.srodek - rodzina[0].srodek for p in rodzina]
    w = max((q - k * q.dot(k) for q in przesuniecia), key=lambda q: q.Length)
    return k.cross(w).normalize() if w.Length > 1e-6 else None


def _warstwy(prety, n):
    """Osobne siatki leżące jedna za drugą, na przykład przód i tył osłony."""
    po_kolei = sorted(prety, key=lambda p: p.srodek.dot(n))
    wynik = [[po_kolei[0]]]
    for a, b in zip(po_kolei, po_kolei[1:]):
        if (b.srodek - a.srodek).dot(n) > 2.5 * a.grubosc:
            wynik.append([])
        wynik[-1].append(b)
    return wynik


def _podzialka(rzad, n):
    """Odstęp równoległych prętów, gdy jest stały; None przy przypadkowym układzie."""
    w = n.cross(rzad[0].kierunek)
    k = sorted(p.srodek.dot(w) for p in rzad)
    luki = [b - a for a, b in zip(k, k[1:]) if b - a > .1 * rzad[0].grubosc]
    if len(luki) < MIN_W_RODZINIE - 1:
        return None
    m = median(luki)
    rowne = sum(abs(l / m - round(l / m)) < .06 for l in luki)
    return m if m <= MAKS_PODZIALKA and rowne >= .85 * len(luki) else None


def _obrys(punkty, podzialka):
    """(środek, promień) okrągłej siatki albo (None, wielokąt)."""
    o = otoczka(punkty)
    x, y = [p[0] for p in o], [p[1] for p in o]
    s = (min(x) + max(x)) / 2, (min(y) + max(y)) / 2
    r = [dist(p, s) for p in o]
    if len(o) >= 12 and min(r) > max(r) - podzialka:
        return s, max(r)
    return None, uprosc_linie((*o, o[0]), podzialka / 2)[:-1]


def _tarcza(warstwa, n):
    """(bryła, faktury) albo None, gdy pręty nie tworzą regularnej siatki."""
    rzedy = [(g, _podzialka(g, n)) for g in _rodziny(warstwa) if abs(g[0].kierunek.dot(n)) < .02]
    rzedy = [(g, d) for g, d in rzedy if d]
    prety = [p for g, _ in rzedy for p in g]
    if len(prety) < MIN_PRETOW:
        return None
    x = rzedy[0][0][0].kierunek
    y = n.cross(x)
    p0, grubosc = prety[0].srodek, prety[0].grubosc
    plaskie = [((q - p0).dot(x), (q - p0).dot(y)) for p in prety for q in (p.a, p.b)]
    glebokosc = [(p.srodek - p0).dot(n) for p in prety]
    dol, gora = min(glebokosc) - grubosc / 2, max(glebokosc) + grubosc / 2
    srodek, ksztalt = _obrys(plaskie, max(d for _, d in rzedy))
    if srodek:
        pole = tuple((srodek[0] + ksztalt * cos(2 * pi * i / BOKI_OBRYSU), srodek[1] + ksztalt * sin(2 * pi * i / BOKI_OBRYSU))
                     for i in range(BOKI_OBRYSU))
        bryla = Part.makeCylinder(ksztalt, gora - dol, p0 + x * srodek[0] + y * srodek[1] + n * dol, n)
    else:
        pole = tuple(ksztalt)
        rogi = [p0 + x * a + y * b + n * dol for a, b in pole]
        bryla = Part.Face(Part.makePolygon([*rogi, rogi[0]])).extrude(n * (gora - dol))
    wzor = []
    for g, d in rzedy:
        k = g[0].kierunek
        wzor.append((round(degrees(atan2(k.dot(y), k.dot(x))), 2), d))
    def strona(znak, wysokosc):
        return Faktura(PLASZCZYZNA, tuple(p0 + n * wysokosc), tuple(n * znak), tuple(x), tuple(y), (pole,), tuple(wzor), grubosc, rodzaj='siatka')
    return bryla, [strona(1, gora), strona(-1, dol)], {p.nr for p in prety}


def siatki(bryly):
    """[(tarcza, faktury, numery zastąpionych brył)] dla siatek złożonych z osobnych prętów."""
    if len(bryly) < MIN_PRETOW:
        return []
    prety = [p for p in (pret(i, b) for i, b in enumerate(bryly)) if p is not None]
    wynik, zajete = [], set()
    rodziny = _rodziny(prety)
    for i, g in enumerate(rodziny):
        if g[0].nr in zajete:
            continue
        n = _normalna(g, rodziny[:i] + rodziny[i + 1:])
        if n is None:
            continue
        podobne = [p for p in prety if abs(p.grubosc - g[0].grubosc) < .02 * g[0].grubosc and p.nr not in zajete and abs(p.kierunek.dot(n)) < .02]
        for warstwa in _warstwy(podobne, n):
            tarcza = _tarcza(warstwa, n)
            if tarcza is not None:
                wynik.append(tarcza)
                zajete |= tarcza[2]
    return wynik


def grupy(ksztalty):
    """Numery kształtów, które uprościć razem: siatka bywa jednym obiektem albo setką osobnych drutów w drzewie."""
    pojedyncze = [i for i, k in enumerate(ksztalty) if len(k.Solids) == 1]
    luzem = [sorted(pojedyncze[j] for j in numery) for _, _, numery in siatki([ksztalty[i].Solids[0] for i in pojedyncze])]
    zajete = {i for g in luzem for i in g}
    return sorted([*luzem, *([i] for i in range(len(ksztalty)) if i not in zajete)])
