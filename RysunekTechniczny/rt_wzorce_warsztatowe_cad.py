"""Części z warsztatu: jedna łatwa i dziewięć trudniejszych, jakie trafiają do wykonania.

Jak w rt_wzorce_cad lista wymiarów pochodzi z konstrukcji części, a nie z działania dodatku.
"""
from math import pi, radians, sqrt, tan

import Part

from rt_wzorce_cad import D, F, M, OS_X, R, V, Wzorzec, _k, _l, _w, obiekt, otwory, sfazuj_czola, walek, wpust
from rt_wzorce_trudne_cad import pionowe, tuleja_x

OS_Y = V(0, 1, 0)


def graniastoslup(punkty, kierunek):
    """Bryła z wielokąta wyciągniętego o wektor."""
    p = [V(*q) for q in punkty]
    return Part.Face(Part.makePolygon([*p, p[0]])).extrude(V(*kierunek))


def tulejka_dystansowa(doc, nazwa):
    return obiekt(doc, nazwa, tuleja_x(30, 25).cut(tuleja_x(16, 25)))


def plyta_montazowa(doc, nazwa):
    b = otwory(Part.makeBox(120, 80, 15), 9, [(12, 12), (108, 12), (12, 68), (108, 68)], 15)
    b = otwory(b, 6, [(30, 40), (90, 40)], 15)
    return obiekt(doc, nazwa, otwory(b, 30, [(60, 40)], 15))


def korpus(doc, nazwa):
    """Otwory z trzech stron: każdy ma średnicę i głębokość na innym rzucie."""
    b = Part.makeBox(80, 50, 40)
    b = b.cut(Part.makeCylinder(6, 40, V(20, 25, 0)))
    b = b.cut(Part.makeCylinder(5, 20, V(55, 0, 25), OS_Y))
    return obiekt(doc, nazwa, b.cut(Part.makeCylinder(4, 15, V(65, 35, 12), OS_X)))


def dzwignia(doc, nazwa):
    """Dwa ucha o różnych promieniach połączone stycznymi."""
    r1, r2, a, h = 20, 12, 80, 12
    s, c = (r1 - r2) / a, sqrt(1 - ((r1 - r2) / a) ** 2)
    ramie = graniastoslup([(r1 * s, r1 * c, 0), (a + r2 * s, r2 * c, 0), (a + r2 * s, -r2 * c, 0), (r1 * s, -r1 * c, 0)], (0, 0, h))
    b = Part.makeCylinder(r1, h).fuse([Part.makeCylinder(r2, h, V(a, 0, 0)), ramie]).removeSplitter()
    return obiekt(doc, nazwa, otwory(otwory(b, 20, [(0, 0)], h), 10, [(a, 0)], h))


def kolo_pasowe(doc, nazwa):
    """Rowek klinowy 38°, piasta z jednej strony i rowek wpustowy w otworze."""
    gleb, gora = 11, 13
    dol = gora - 2 * gleb * tan(radians(19))
    rowek = Part.Face(Part.makePolygon([V(10 - gora / 2, 45, 0), V(10 + gora / 2, 45, 0), V(10 + dol / 2, 45 - gleb, 0),
                                        V(10 - dol / 2, 45 - gleb, 0), V(10 - gora / 2, 45, 0)])).revolve(V(), OS_X, 360)
    b = tuleja_x(90, 20).fuse(tuleja_x(40, 35)).removeSplitter().cut(rowek).cut(tuleja_x(20, 35))
    return obiekt(doc, nazwa, b.cut(Part.makeBox(35, 6, 12.8, V(0, -3, 0))))


def obudowa(doc, nazwa):
    """Cienka ścianka, słupki pod wkręty i zaokrąglone naroża: typowa część z drukarki."""
    b = Part.makeBox(100, 60, 30)
    b = b.makeFillet(6, pionowe(b, 30))
    wnetrze = Part.makeBox(94, 54, 27, V(3, 3, 3))
    b = b.cut(wnetrze.makeFillet(3, pionowe(wnetrze, 27)))
    srodki = [(8, 8), (92, 8), (8, 52), (92, 52)]
    b = b.fuse([Part.makeCylinder(4, 20, V(x, y, 3)) for x, y in srodki]).removeSplitter()
    return obiekt(doc, nazwa, otwory(b, 2.5, srodki, 15, 8))


def prowadnica(doc, nazwa):
    """Rowek na jaskółczy ogon 60°."""
    pol, gleb = 15, 10
    dno = pol + gleb / tan(radians(60))
    b = Part.makeBox(80, 60, 25)
    rowek = graniastoslup([(0, 30 - pol, 25), (0, 30 + pol, 25), (0, 30 + dno, 15), (0, 30 - dno, 15)], (80, 0, 0))
    return obiekt(doc, nazwa, b.cut(rowek))


def wal_z_dwoma_wpustami(doc, nazwa):
    b = sfazuj_czola(walek((24, 40), (35, 45), (20, 35)), 1)
    return obiekt(doc, nazwa, b.cut(wpust(8, 25, 4, 7, 24)).cut(wpust(6, 20, 3.5, 95, 20)))


def wspornik_z_zebrem(doc, nazwa):
    b = Part.makeBox(80, 50, 10).fuse(Part.makeBox(10, 50, 60)).removeSplitter()
    zebro = graniastoslup([(10, 21, 10), (60, 21, 10), (10, 21, 50)], (0, 8, 0))
    b = otwory(b.fuse(zebro).removeSplitter(), 9, [(65, 10), (65, 40)], 10)
    return obiekt(doc, nazwa, b.cut(Part.makeCylinder(5.5, 10, V(0, 12, 45), OS_X)).cut(Part.makeCylinder(5.5, 10, V(0, 38, 45), OS_X)))


def nakretka(doc, nazwa):
    """M16 × 2 z prawdziwymi zwojami wewnątrz."""
    from math import cos, sin
    r = 12 / cos(pi / 6)
    b = graniastoslup([(r * cos(i * pi / 3), r * sin(i * pi / 3), 0) for i in range(6)], (0, 0, 13))
    b = b.cut(Part.makeCylinder(6.917, 13))
    gotowa = b.cut(gwint_wewnetrzny(2, 8, 13))
    if b.Volume - gotowa.Volume < 200:
        raise RuntimeError('OCCT nie wyciął zwojów nakrętki.')
    return obiekt(doc, nazwa, gotowa)


def gwint_wewnetrzny(skok, r, wysokosc):
    """Bryła do wycięcia: zwój o wierzchołku na średnicy nominalnej, na całej wysokości nakrętki."""
    # Zwój wchodzi głębiej w pusty otwór i wystaje po trzy skoki: styczne powierzchnie OCCT zostawiał niewycięte.
    zapas, rdzen = 3, r - .5413 * skok - .15
    gora = skok / 16
    dol = gora + (r - rdzen) * tan(radians(30))
    zarys = Part.makePolygon([V(rdzen, 0, -dol), V(rdzen, 0, dol), V(r, 0, gora), V(r, 0, -gora), V(rdzen, 0, -dol)])
    zwoj = Part.Wire(Part.makeHelix(skok, wysokosc + 2 * zapas, (rdzen + r) / 2)).makePipeShell([zarys], True, True)
    zwoj.translate(V(0, 0, -zapas))
    return zwoj.common(Part.makeCylinder(r + 2, wysokosc))


WZORCE_WARSZTATOWE = (
    Wzorzec('dystans', 'Tulejka dystansowa', tulejka_dystansowa, (
        _w(D, 30, 'średnica zewnętrzna'), _w(D, 16, 'otwór'), _l('x', 0, 25, 'długość')), True),
    Wzorzec('montazowa', 'Płyta montażowa z otworami trzech średnic', plyta_montazowa, (
        _l('x', 0, 120, 'długość'), _l('y', 0, 80, 'szerokość'), _l('z', 0, 15, 'grubość'),
        _w(D, 9, 'otwory narożne', 4), _w(D, 6, 'otwory na kołki', 2), _w(D, 30, 'otwór środkowy'),
        _l('x', 0, 12, 'położenie otworu narożnego wzdłuż'), _l('y', 0, 12, 'położenie otworu narożnego w poprzek'),
        _l('x', 12, 108, 'rozstaw otworów narożnych wzdłuż'), _l('y', 12, 68, 'rozstaw otworów narożnych w poprzek'),
        _l('x', 0, 30, 'położenie kołka wzdłuż'), _l('x', 30, 90, 'rozstaw kołków'), _l('y', 0, 40, 'położenie kołków w poprzek'),
        _l('x', 0, 60, 'położenie otworu środkowego wzdłuż'))),
    Wzorzec('korpus', 'Korpus z otworami z trzech stron', korpus, (
        _l('x', 0, 80, 'długość'), _l('y', 0, 50, 'szerokość'), _l('z', 0, 40, 'wysokość'),
        _w(D, 12, 'otwór pionowy'), _l('x', 0, 20, 'położenie otworu pionowego wzdłuż'), _l('y', 0, 25, 'położenie otworu pionowego w poprzek'),
        _w(D, 10, 'otwór z przodu'), _l('y', 0, 20, 'głębokość otworu z przodu'), _l('x', 0, 55, 'położenie otworu z przodu wzdłuż'),
        _l('z', 0, 25, 'wysokość otworu z przodu'), _w(D, 8, 'otwór z boku'), _l('x', 65, 80, 'głębokość otworu z boku'),
        _l('y', 0, 35, 'położenie otworu z boku'), _l('z', 0, 12, 'wysokość otworu z boku'))),
    Wzorzec('dzwignia', 'Dźwignia z dwoma uchami', dzwignia, (
        _w(R, 20, 'większe ucho'), _w(R, 12, 'mniejsze ucho'), _w(D, 20, 'większy otwór'), _w(D, 10, 'mniejszy otwór'),
        _l('x', 0, 80, 'rozstaw osi'), _l('z', 0, 12, 'grubość'))),
    Wzorzec('kolo', 'Koło pasowe z rowkiem klinowym', kolo_pasowe, (
        _w(D, 90, 'średnica zewnętrzna'), _w(D, 40, 'piasta'), _w(D, 20, 'otwór'), _w(D, 68, 'dno rowka klinowego'),
        _l('x', 0, 20, 'szerokość wieńca'), _l('x', 0, 35, 'długość całkowita'), _l('x', 3.5, 16.5, 'szerokość rowka klinowego'),
        _l('x', 0, 3.5, 'położenie rowka klinowego'), _k(38, 'kąt rowka klinowego', 'x', (10 - 6.5 + 11 * tan(radians(19)), 10 + 6.5 - 11 * tan(radians(19)))),
        _l('y', -3, 3, 'szerokość rowka wpustowego'), _l('z', -10, 12.8, 'głębokość rowka wpustowego: d + t2')), True),
    Wzorzec('obudowa', 'Obudowa ze słupkami', obudowa, (
        _l('x', 0, 100, 'długość'), _l('y', 0, 60, 'szerokość'), _l('z', 0, 30, 'wysokość'),
        _l('x', 0, 3, 'grubość ścianki krótszego boku'), _l('y', 0, 3, 'grubość ścianki dłuższego boku'), _l('z', 0, 3, 'grubość dna'),
        _w(R, 6, 'naroża zewnętrzne', 4), _w(R, 3, 'naroża wewnętrzne', 4), _w(D, 8, 'słupki', 4), _w(D, 2.5, 'otwory w słupkach', 4),
        _l('x', 0, 8, 'położenie słupka wzdłuż'), _l('y', 0, 8, 'położenie słupka w poprzek'),
        _l('x', 8, 92, 'rozstaw słupków wzdłuż'), _l('y', 8, 52, 'rozstaw słupków w poprzek'),
        _l('z', 3, 23, 'wysokość słupka'), _l('z', 8, 23, 'głębokość otworu w słupku'))),
    Wzorzec('jaskolka', 'Prowadnica na jaskółczy ogon', prowadnica, (
        _l('x', 0, 80, 'długość'), _l('y', 0, 60, 'szerokość'), _l('z', 0, 25, 'wysokość'), _l('z', 15, 25, 'głębokość rowka'),
        _l('y', 15, 45, 'szerokość rowka u góry'), _l('y', 0, 15, 'położenie rowka'),
        _k(60, 'kąt rowka', 'y', (30 - 15 - 10 / tan(radians(60)), 30 + 15 + 10 / tan(radians(60)))))),
    Wzorzec('dwa_wpusty', 'Wał z dwoma rowkami wpustowymi', wal_z_dwoma_wpustami, (
        _w(D, 24, 'czop lewy'), _w(D, 35, 'czop środkowy'), _w(D, 20, 'czop prawy'), _l('x', 0, 120, 'długość całkowita'),
        _l('x', 0, 40, 'czop lewy'), _l('x', 85, 120, 'czop prawy'), _w(F, 1, 'fazy czołowe', 2),
        _l('y', -4, 4, 'szerokość lewego rowka'), _l('x', 7, 32, 'długość lewego rowka'), _l('x', 0, 7, 'położenie lewego rowka'),
        _l('z', -12, 8, 'głębokość lewego rowka: d − t1'), _l('y', -3, 3, 'szerokość prawego rowka'),
        _l('x', 95, 115, 'długość prawego rowka'), _l('x', 115, 120, 'położenie prawego rowka'),
        _l('z', -10, 6.5, 'głębokość prawego rowka: d − t1')), True, 2),
    Wzorzec('zebro', 'Wspornik z żebrem', wspornik_z_zebrem, (
        _l('x', 0, 80, 'długość'), _l('y', 0, 50, 'szerokość'), _l('z', 0, 60, 'wysokość'),
        _l('x', 0, 10, 'grubość ścianki'), _l('z', 0, 10, 'grubość podstawy'), _l('y', 21, 29, 'grubość żebra'),
        _l('y', 0, 21, 'położenie żebra'), _l('x', 10, 60, 'długość żebra'), _l('z', 10, 50, 'wysokość żebra'),
        _w(D, 9, 'otwory w podstawie', 2), _l('x', 0, 65, 'położenie otworów w podstawie'), _l('y', 0, 10, 'otwór w podstawie od boku'),
        _l('y', 10, 40, 'rozstaw otworów w podstawie'), _w(D, 11, 'otwory w ściance', 2), _l('z', 0, 45, 'wysokość otworów w ściance'),
        _l('y', 0, 12, 'otwór w ściance od boku'), _l('y', 12, 38, 'rozstaw otworów w ściance'))),
    Wzorzec('nakretka', 'Nakrętka M16 z modelowanym gwintem', nakretka, (
        _l('y', -12, 12, 'rozmiar klucza'), _l('z', 0, 13, 'wysokość'), _w(M, 16, 'gwint wewnętrzny'))),
)
