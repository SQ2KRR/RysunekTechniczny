"""Bryły wzorcowe autotestu: części o znanych wymiarach, budowane od zera w nowym dokumencie.

Każdy wzorzec ma listę wymiarów, których potrzebuje wykonawca. Lista powstała z rysunku
konstrukcyjnego, a nie z działania dodatku; inaczej test potwierdzałby własne błędy.
"""
from dataclasses import dataclass

import FreeCAD as App
import Part

from rt_autotest import Oczekiwany

V = App.Vector
OS_X = V(1, 0, 0)
D, R, M, F, K = 'srednica', 'promien', 'gwint', 'faza', 'kat'


@dataclass(frozen=True)
class Wzorzec:
    klucz: str
    nazwa: str
    buduj: object
    wymiary: tuple
    obrotowa: bool = False
    przekroje: int = 0      # tyle przekrojów potrzebuje wykonawca


def walek(*stopnie):
    """Wałek wzdłuż osi X z par (średnica, długość)."""
    x, czesci = 0, []
    for srednica, dlugosc in stopnie:
        czesci.append(Part.makeCylinder(srednica / 2, dlugosc, V(x, 0, 0), OS_X))
        x += dlugosc
    return czesci[0].fuse(czesci[1:]).removeSplitter() if len(czesci) > 1 else czesci[0]


def sfazuj_czola(bryla, faza):
    """Fazy na obu końcach części leżącej wzdłuż osi X."""
    b = bryla.BoundBox
    brzegi = [e for e in bryla.Edges if isinstance(e.Curve, Part.Circle)
              and min(abs(e.Curve.Center.x - b.XMin), abs(e.Curve.Center.x - b.XMax)) < 1e-6]
    return bryla.makeChamfer(faza, brzegi)


def wpust(b, dlugosc, glebokosc, x, srednica):
    """Frez palcowy na wpust pryzmatyczny typu A; dlugosc jest całkowita, razem z zaokrągleniami."""
    dno = srednica / 2 - glebokosc
    wysokosc = glebokosc + 1
    r = b / 2
    czesci = [Part.makeCylinder(r, wysokosc, V(x + p, 0, dno)) for p in (r, dlugosc - r)]
    return Part.makeBox(dlugosc - b, b, wysokosc, V(x + r, -r, dno)).fuse(czesci).removeSplitter()


def otwory(bryla, srednica, punkty, wysokosc, z=0):
    for x, y in punkty:
        bryla = bryla.cut(Part.makeCylinder(srednica / 2, wysokosc, V(x, y, z)))
    return bryla


def obiekt(doc, nazwa, bryla):
    o = doc.addObject('Part::Feature', 'Wzorzec')
    o.Label, o.Shape = nazwa, bryla
    return o


def plytka(doc, nazwa):
    b = otwory(Part.makeBox(80, 50, 10), 9, [(10, 10), (70, 10), (10, 40), (70, 40)], 10)
    return obiekt(doc, nazwa, b)


def plyta_z_kieszenia(doc, nazwa):
    """Dno kieszeni wymusza linie niewidoczne; wtedy najłatwiej zgubić średnice i promienie."""
    b = Part.makeBox(100, 60, 25)
    b = b.makeFillet(5, [e for e in b.Edges if abs(e.BoundBox.ZLength - 25) < 1e-6])
    b = b.cut(Part.makeBox(55, 30, 10, V(25, 15, 15)))
    return obiekt(doc, nazwa, otwory(b, 8.5, [(10, 10), (90, 10), (10, 50), (90, 50)], 25))


def walek_stopniowany(doc, nazwa):
    return obiekt(doc, nazwa, sfazuj_czola(walek((20, 25), (30, 40), (24, 30)), 1))


def walek_z_wpustem(doc, nazwa):
    b = sfazuj_czola(walek((30, 45), (38, 20), (25, 35)), 1.5)
    return obiekt(doc, nazwa, b.cut(wpust(8, 32, 4, 6, 30)))


def piasta_z_rowkiem(doc, nazwa):
    b = Part.makeCylinder(25, 40).cut(Part.makeCylinder(12.5, 40))
    return obiekt(doc, nazwa, b.cut(Part.makeBox(15.8, 8, 40, V(0, -4, 0))))


def bruzda_gwintu(skok, r, dlugosc, koniec):
    """(bruzda, nóż fazy) prawego gwintu metrycznego wzdłuż osi Z, kończącego się w z = koniec."""
    rdzen, brzeg = r - .6134 * skok, r + .04
    dol = skok / 12
    gora = dol + (brzeg - rdzen) * .57735
    zarys = Part.makePolygon([V(rdzen, 0, -dol), V(brzeg, 0, -gora), V(brzeg, 0, gora), V(rdzen, 0, dol), V(rdzen, 0, -dol)])
    bruzda = Part.Wire(Part.makeHelix(skok, dlugosc + 2 * skok, (rdzen + brzeg) / 2)).makePipeShell([zarys], True, True)
    bruzda.translate(V(0, 0, koniec - dlugosc - skok))
    bruzda = bruzda.common(Part.makeCylinder(r + 2, dlugosc, V(0, 0, koniec - dlugosc)))
    noz = Part.makeCylinder(r + 1, 1.04, V(0, 0, koniec - 1)).cut(Part.makeCone(r, r - 1.04, 1.04, V(0, 0, koniec - 1)))
    noz.rotate(V(), V(0, 0, 1), 47)   # szew stożka z dala od końca zwoju, inaczej OCCT psuje bryłę
    return bruzda, noz


def walek_gwintowany(doc, nazwa):
    """Gwint M16 × 2 na długości 20 mm jako prawdziwa bruzda; tak modelują go dodatki do gwintów."""
    bruzda, noz = bruzda_gwintu(2, 8, 20, 62)
    b = Part.makeCylinder(12, 30).fuse(Part.makeCylinder(8, 32, V(0, 0, 30))).removeSplitter()
    b = b.makeChamfer(1, [e for e in b.Edges if isinstance(e.Curve, Part.Circle) and e.Curve.Center.z < 1e-6])
    b = b.cut(bruzda).cut(noz)
    b.rotate(V(), V(0, 1, 0), 90)
    return obiekt(doc, nazwa, b)


def kolnierz(doc, nazwa):
    from math import cos, pi, sin
    b = Part.makeCylinder(50, 12).fuse(Part.makeCylinder(25, 40)).removeSplitter()
    b = b.cut(Part.makeCylinder(12.5, 40))
    srodki = [(37.5 * cos(i * pi / 3), 37.5 * sin(i * pi / 3)) for i in range(6)]
    return obiekt(doc, nazwa, otwory(b, 9, srodki, 12))


def wspornik(doc, nazwa):
    """Część bez symetrii: pomylony kierunek rzutu od razu widać."""
    b = Part.makeBox(70, 40, 12).fuse(Part.makeBox(15, 40, 45)).removeSplitter()
    b = otwory(b, 11, [(50, 14)], 12)
    return obiekt(doc, nazwa, b.cut(Part.makeCylinder(6, 15, V(0, 26, 32), OS_X)))


def otwor_poglebiony(doc, nazwa):
    b = Part.makeBox(60, 40, 20)
    b = b.cut(Part.makeCylinder(4.5, 20, V(18, 20, 0))).cut(Part.makeCylinder(7.5, 8.6, V(18, 20, 11.4)))
    b = b.cut(Part.makeCylinder(5, 12, V(44, 20, 8)))
    return obiekt(doc, nazwa, b)


def plyta_gwintowana(doc, nazwa):
    """Gwint z operacji Hole: jedyny zapis, z którego dodatek może uczciwie odczytać M8."""
    import Sketcher
    cialo = doc.addObject('PartDesign::Body', 'Wzorzec')
    cialo.Label = nazwa
    kostka = doc.addObject('PartDesign::AdditiveBox', 'Plyta')
    cialo.addObject(kostka)
    kostka.Length, kostka.Width, kostka.Height = 60, 40, 15
    szkic = doc.addObject('Sketcher::SketchObject', 'Osie')
    cialo.addObject(szkic)
    szkic.Placement.Base = V(0, 0, 15)
    for x in (15, 45):
        nr = szkic.addGeometry(Part.Circle(V(x, 20, 0), V(0, 0, 1), 4))
        szkic.addConstraint([Sketcher.Constraint('DistanceX', -1, 1, nr, 3, x),
                             Sketcher.Constraint('DistanceY', -1, 1, nr, 3, 20)])
    otwor = doc.addObject('PartDesign::Hole', 'Gwint')
    cialo.addObject(otwor)
    doc.recompute()
    otwor.Profile = szkic
    otwor.ThreadType = 'ISOMetricProfile'
    otwor.ThreadSize = next(r for r in otwor.getEnumerationsOfProperty('ThreadSize') if r.startswith('M8'))
    otwor.Threaded = True
    otwor.ThreadClass = '6H'
    otwor.DepthType = 'ThroughAll'
    return cialo


def _w(rodzaj, wartosc, opis, liczba=1):
    return Oczekiwany(rodzaj, wartosc, opis, liczba)


def _l(os, od, do, opis):
    """Długość między dwoma miejscami części; położenia są w układzie modelu."""
    return Oczekiwany('dlugosc', round(do - od, 3), opis, os=os, zakres=(od, do))


def _k(stopnie, opis, os, dno):
    """Kąt pochylonych ścian rowka. dno: węższy albo szerszy koniec, który zastępuje kąt."""
    return Oczekiwany(K, stopnie, opis, os=os, zakres=tuple(round(p, 3) for p in dno))


WZORCE = (
    Wzorzec('plytka', 'Płytka z czterema otworami', plytka, (
        _l('x', 0, 80, 'długość'), _l('y', 0, 50, 'szerokość'), _l('z', 0, 10, 'grubość'),
        _w(D, 9, 'otwory', 4), _l('x', 10, 70, 'rozstaw otworów wzdłuż'), _l('y', 10, 40, 'rozstaw otworów w poprzek'),
        _l('x', 0, 10, 'położenie otworu od krótszego boku'), _l('y', 0, 10, 'położenie otworu od dłuższego boku'))),
    Wzorzec('kieszen', 'Płyta z kieszenią i zaokrąglonymi narożami', plyta_z_kieszenia, (
        _l('x', 0, 100, 'długość'), _l('y', 0, 60, 'szerokość'), _l('z', 0, 25, 'grubość'),
        _w(D, 8.5, 'otwory', 4), _w(R, 5, 'zaokrąglenia naroży', 4),
        _l('x', 10, 90, 'rozstaw otworów wzdłuż'), _l('y', 10, 50, 'rozstaw otworów w poprzek'),
        _l('x', 0, 10, 'położenie otworu od krótszego boku'), _l('y', 0, 10, 'położenie otworu od dłuższego boku'),
        _l('x', 25, 80, 'długość kieszeni'), _l('y', 15, 45, 'szerokość kieszeni'), _l('z', 15, 25, 'głębokość kieszeni'),
        _l('x', 0, 25, 'położenie kieszeni wzdłuż'), _l('y', 0, 15, 'położenie kieszeni w poprzek'))),
    Wzorzec('walek', 'Wałek stopniowany z fazami', walek_stopniowany, (
        _w(D, 20, 'czop lewy'), _w(D, 30, 'czop środkowy'), _w(D, 24, 'czop prawy'),
        _l('x', 0, 95, 'długość całkowita'), _l('x', 0, 25, 'czop lewy'), _l('x', 65, 95, 'czop prawy'),
        _w(F, 1, 'fazy czołowe', 2)), True),
    Wzorzec('wpust', 'Wałek z rowkiem pod wpust', walek_z_wpustem, (
        _w(D, 30, 'czop pod piastę'), _w(D, 38, 'kołnierz oporowy'), _w(D, 25, 'czop pod łożysko'),
        _l('x', 0, 100, 'długość całkowita'), _l('x', 0, 45, 'czop pod piastę'), _l('x', 65, 100, 'czop pod łożysko'),
        _w(F, 1.5, 'fazy czołowe', 2), _l('y', -4, 4, 'szerokość rowka'), _l('x', 6, 38, 'długość rowka'),
        _l('x', 0, 6, 'położenie rowka od czoła'), _l('z', -15, 11, 'głębokość rowka: wymiar d − t1')), True),
    Wzorzec('piasta', 'Piasta z rowkiem wpustowym', piasta_z_rowkiem, (
        _w(D, 50, 'średnica zewnętrzna'), _w(D, 25, 'otwór'), _l('z', 0, 40, 'długość'),
        _l('y', -4, 4, 'szerokość rowka'), _l('x', -12.5, 15.8, 'głębokość rowka: wymiar d + t2')), True),
    Wzorzec('gwint', 'Wałek z modelowanym gwintem M16', walek_gwintowany, (
        _w(D, 24, 'łeb'), _l('x', 0, 62, 'długość całkowita'), _l('x', 0, 30, 'długość łba'),
        _w(M, 16, 'gwint zewnętrzny'), _l('x', 42, 62, 'długość gwintu'), _w(F, 1, 'fazy czołowe', 2)), True),
    Wzorzec('hole', 'Płyta z gwintem M8', plyta_gwintowana, (
        _l('x', 0, 60, 'długość'), _l('y', 0, 40, 'szerokość'), _l('z', 0, 15, 'grubość'),
        _w(M, 8, 'otwory gwintowane', 2), _l('x', 15, 45, 'rozstaw otworów'), _l('x', 0, 15, 'położenie wzdłuż'),
        _l('y', 0, 20, 'położenie w poprzek'))),
    Wzorzec('kolnierz', 'Kołnierz z sześcioma otworami', kolnierz, (
        _w(D, 100, 'tarcza'), _w(D, 50, 'piasta'), _w(D, 25, 'otwór'), _w(D, 9, 'otwory śrub', 6),
        _w(D, 75, 'okrąg podziałowy'), _l('z', 0, 40, 'wysokość całkowita'), _l('z', 0, 12, 'grubość tarczy')), True),
    Wzorzec('wspornik', 'Wspornik kątowy', wspornik, (
        _l('x', 0, 70, 'długość'), _l('y', 0, 40, 'szerokość'), _l('z', 0, 45, 'wysokość'),
        _l('z', 0, 12, 'grubość podstawy'), _l('x', 0, 15, 'grubość ścianki'),
        _w(D, 11, 'otwór w podstawie'), _w(D, 12, 'otwór w ściance'),
        _l('x', 0, 50, 'położenie otworu Ø11 wzdłuż'), _l('y', 0, 14, 'położenie otworu Ø11 w poprzek'),
        _l('y', 0, 26, 'położenie otworu Ø12 w poprzek'), _l('z', 0, 32, 'wysokość osi otworu Ø12'))),
    Wzorzec('poglebienie', 'Otwór z pogłębieniem i otwór nieprzelotowy', otwor_poglebiony, (
        _l('x', 0, 60, 'długość'), _l('y', 0, 40, 'szerokość'), _l('z', 0, 20, 'grubość'),
        _w(D, 9, 'otwór przelotowy'), _w(D, 15, 'pogłębienie'), _l('z', 11.4, 20, 'głębokość pogłębienia'),
        _w(D, 10, 'otwór nieprzelotowy'), _l('z', 8, 20, 'głębokość otworu nieprzelotowego'),
        _l('x', 0, 18, 'położenie pogłębienia'), _l('x', 0, 44, 'położenie otworu nieprzelotowego'))),
)
