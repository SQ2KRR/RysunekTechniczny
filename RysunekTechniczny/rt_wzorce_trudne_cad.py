"""Trudniejsze bryły wzorcowe: podcięcia, otwory stopniowane, fasolki, nadlewy, ścięcia i stożki.

Jak w rt_wzorce_cad lista wymiarów pochodzi z konstrukcji części, a nie z działania dodatku.
"""
from math import cos, pi, sin

import Part

from rt_wzorce_cad import D, F, M, OS_X, R, V, Wzorzec, _l, _w, bruzda_gwintu, obiekt, otwory, sfazuj_czola, walek, wpust


def tuleja_x(srednica, dlugosc, x=0):
    return Part.makeCylinder(srednica / 2, dlugosc, V(x, 0, 0), OS_X)


def pierscien_do_wyciecia(srednica, dno, x, szerokosc):
    """Rowek pod pierścień osadczy albo podcięcie."""
    return tuleja_x(srednica + 2, szerokosc, x).cut(tuleja_x(dno, szerokosc, x))


def fasolka(x, y, dlugosc, szerokosc, wysokosc, z=0):
    r = szerokosc / 2
    konce = [Part.makeCylinder(r, wysokosc, V(x + p, y, z)) for p in (r, dlugosc - r)]
    return Part.makeBox(dlugosc - szerokosc, szerokosc, wysokosc, V(x + r, y - r, z)).fuse(konce).removeSplitter()


def pionowe(bryla, wysokosc):
    return [e for e in bryla.Edges if abs(e.BoundBox.ZLength - wysokosc) < 1e-6]


def walek_z_pierscieniem(doc, nazwa):
    b = sfazuj_czola(walek((25, 40), (30, 50), (20, 30)), 1)
    b = b.cut(pierscien_do_wyciecia(20, 19, 113, 1.3)).cut(wpust(8, 30, 4, 50, 30))
    return obiekt(doc, nazwa, b)


def tuleja_stopniowana(doc, nazwa):
    b = sfazuj_czola(tuleja_x(50, 60), 1.5).cut(tuleja_x(30, 60)).cut(tuleja_x(36, 15))
    return obiekt(doc, nazwa, b.cut(Part.makeCylinder(3, 30, V(40, 0, 0))))


def sruba_szesciokatna(doc, nazwa):
    r = 12 / cos(pi / 6)
    rogi = [V(0, r * cos(pi / 6 + i * pi / 3), r * sin(pi / 6 + i * pi / 3)) for i in range(7)]
    leb = Part.Face(Part.makePolygon(rogi)).extrude(V(10, 0, 0))
    trzpien = tuleja_x(16, 40, 10)
    trzpien = trzpien.makeChamfer(1, [e for e in trzpien.Edges if isinstance(e.Curve, Part.Circle) and e.Curve.Center.x > 49])
    return obiekt(doc, nazwa, leb.fuse(trzpien).removeSplitter())


def plyta_z_fasolkami(doc, nazwa):
    b = Part.makeBox(90, 60, 8)
    return obiekt(doc, nazwa, b.cut([fasolka(25, 15, 40, 10, 8), fasolka(25, 45, 40, 10, 8)]))


def kieszen_zaokraglona(doc, nazwa):
    wneka = Part.makeBox(60, 40, 12, V(20, 15, 8))
    wneka = wneka.makeFillet(8, pionowe(wneka, 12))
    return obiekt(doc, nazwa, otwory(Part.makeBox(100, 70, 20).cut(wneka), 12, [(50, 35)], 20))


def oprawa_lozyska(doc, nazwa):
    b = Part.makeBox(100, 60, 12).fuse(Part.makeCylinder(25, 42, V(50, 30, 0))).removeSplitter()
    b = b.cut(Part.makeCylinder(15, 42, V(50, 30, 0))).cut(Part.makeCylinder(17.5, 10, V(50, 30, 32)))
    return obiekt(doc, nazwa, otwory(b, 9, [(10, 10), (90, 10), (10, 50), (90, 50)], 12))


def walek_stozkowy(doc, nazwa):
    stozek = Part.makeCone(15, 10, 25, V(30, 0, 0), OS_X)
    return obiekt(doc, nazwa, sfazuj_czola(tuleja_x(30, 30).fuse([stozek, tuleja_x(20, 25, 55)]).removeSplitter(), 1))


def plytka_scieta(doc, nazwa):
    b = Part.makeBox(80, 50, 10)
    klin = Part.Face(Part.makePolygon([V(60, 50, 0), V(80, 35, 0), V(80, 50, 0), V(60, 50, 0)])).extrude(V(0, 0, 10))
    return obiekt(doc, nazwa, otwory(b.cut(klin), 10, [(25, 25)], 10))


def sworzen_z_gwintem_drobnym(doc, nazwa):
    """M20 × 1,5 z podcięciem przy łbie i otworem przelotowym w osi."""
    b = Part.makeCylinder(14, 25).fuse(Part.makeCylinder(10, 35, V(0, 0, 25))).removeSplitter()
    bruzda, noz = bruzda_gwintu(1.5, 10, 31, 60)
    b = b.cut(bruzda).cut(noz).cut(Part.makeCylinder(12, 4, V(0, 0, 25)).cut(Part.makeCylinder(8.75, 4, V(0, 0, 25))))
    # Zwój wpadający w podcięcie zostawia odcięte okruchy; część to największa bryła.
    b = max(b.cut(Part.makeCylinder(4, 60)).Solids, key=lambda x: x.Volume)
    b.rotate(V(), V(0, 1, 0), 90)
    return obiekt(doc, nazwa, b)


WZORCE_TRUDNE = (
    Wzorzec('pierscien', 'Wałek z rowkiem pod pierścień i wpustem', walek_z_pierscieniem, (
        _w(D, 25, 'czop lewy'), _w(D, 30, 'czop środkowy'), _w(D, 20, 'czop prawy'), _w(D, 19, 'dno rowka pod pierścień'),
        _l('x', 0, 120, 'długość całkowita'), _l('x', 0, 40, 'czop lewy'), _l('x', 90, 120, 'czop prawy'),
        _l('x', 113, 114.3, 'szerokość rowka pod pierścień'), _l('x', 113, 120, 'położenie rowka pod pierścień'),
        _w(F, 1, 'fazy czołowe', 2), _l('y', -4, 4, 'szerokość rowka'), _l('x', 50, 80, 'długość rowka'),
        _l('x', 40, 50, 'położenie rowka od odsadzenia'), _l('z', -15, 11, 'głębokość rowka: wymiar d − t1')), True),
    Wzorzec('tuleja', 'Tuleja stopniowana z otworem poprzecznym', tuleja_stopniowana, (
        _w(D, 50, 'średnica zewnętrzna'), _w(D, 30, 'otwór przelotowy'), _w(D, 36, 'gniazdo'), _w(D, 6, 'otwór poprzeczny'),
        _l('x', 0, 60, 'długość całkowita'), _l('x', 0, 15, 'głębokość gniazda'), _l('x', 0, 40, 'położenie otworu poprzecznego'),
        _w(F, 1.5, 'fazy czołowe', 2)), True),
    Wzorzec('sruba', 'Śruba z łbem sześciokątnym', sruba_szesciokatna, (
        _l('y', -12, 12, 'rozmiar klucza'), _l('x', 0, 10, 'wysokość łba'), _l('x', 0, 50, 'długość całkowita'),
        _w(D, 16, 'trzpień'), _w(F, 1, 'faza trzpienia'))),
    Wzorzec('fasolki', 'Płyta z dwoma podłużnymi otworami', plyta_z_fasolkami, (
        _l('x', 0, 90, 'długość'), _l('y', 0, 60, 'szerokość'), _l('z', 0, 8, 'grubość'),
        _l('x', 25, 65, 'długość otworu podłużnego'), _l('y', 10, 20, 'szerokość otworu podłużnego'),
        _l('x', 0, 25, 'położenie wzdłuż'), _l('y', 0, 15, 'położenie w poprzek'), _l('y', 15, 45, 'rozstaw otworów'))),
    Wzorzec('kieszen_r', 'Płyta z zaokrągloną kieszenią i otworem w dnie', kieszen_zaokraglona, (
        _l('x', 0, 100, 'długość'), _l('y', 0, 70, 'szerokość'), _l('z', 0, 20, 'grubość'),
        _l('x', 20, 80, 'długość kieszeni'), _l('y', 15, 55, 'szerokość kieszeni'), _l('z', 8, 20, 'głębokość kieszeni'),
        _w(R, 8, 'zaokrąglenia naroży', 4), _l('x', 0, 20, 'położenie kieszeni wzdłuż'), _l('y', 0, 15, 'położenie kieszeni w poprzek'),
        _w(D, 12, 'otwór w dnie'), _l('x', 0, 50, 'położenie otworu wzdłuż'), _l('y', 0, 35, 'położenie otworu w poprzek'))),
    Wzorzec('oprawa', 'Oprawa łożyska z podstawą', oprawa_lozyska, (
        _l('x', 0, 100, 'długość podstawy'), _l('y', 0, 60, 'szerokość podstawy'), _l('z', 0, 12, 'grubość podstawy'),
        _l('z', 0, 42, 'wysokość całkowita'), _w(D, 50, 'nadlew'), _w(D, 30, 'otwór przelotowy'), _w(D, 35, 'gniazdo łożyska'),
        _l('z', 32, 42, 'głębokość gniazda'), _w(D, 9, 'otwory śrub', 4),
        _l('x', 10, 90, 'rozstaw otworów wzdłuż'), _l('y', 10, 50, 'rozstaw otworów w poprzek'),
        _l('x', 0, 10, 'położenie otworu od krótszego boku'), _l('y', 0, 10, 'położenie otworu od dłuższego boku'),
        _l('x', 0, 50, 'położenie nadlewu wzdłuż'), _l('y', 0, 30, 'położenie nadlewu w poprzek'))),
    Wzorzec('stozek', 'Wałek ze stożkiem', walek_stozkowy, (
        _w(D, 30, 'czop lewy'), _w(D, 20, 'czop prawy'), _l('x', 0, 80, 'długość całkowita'),
        _l('x', 0, 30, 'czop lewy'), _l('x', 30, 55, 'długość stożka'), _w(F, 1, 'fazy czołowe', 2)), True),
    Wzorzec('sciecie', 'Płytka ze ściętym narożem', plytka_scieta, (
        _l('x', 0, 80, 'długość'), _l('y', 0, 50, 'szerokość'), _l('z', 0, 10, 'grubość'),
        _l('x', 60, 80, 'ścięcie wzdłuż'), _l('y', 35, 50, 'ścięcie w poprzek'), _w(D, 10, 'otwór'),
        _l('x', 0, 25, 'położenie wzdłuż'), _l('y', 0, 25, 'położenie w poprzek'))),
    Wzorzec('drobny', 'Sworzeń z gwintem M20 × 1,5 i podcięciem', sworzen_z_gwintem_drobnym, (
        _w(D, 28, 'łeb'), _l('x', 0, 60, 'długość całkowita'), _l('x', 0, 25, 'długość łba'), _w(M, 20, 'gwint zewnętrzny'),
        _l('x', 29, 60, 'długość gwintu'), _w(D, 17.5, 'dno podcięcia'), _l('x', 25, 29, 'szerokość podcięcia'),
        _w(D, 8, 'otwór w osi')), True),
)
