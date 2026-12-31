"""Czy każde miejsce części da się zmierzyć od bazy? Czyste liczby, bez FreeCAD.

Położenia wzdłuż jednej osi są węzłami, a wymiary łączą je w pary. Wykonawca dojdzie
do miejsca tylko wtedy, gdy prowadzi do niego łańcuch wymiarów od brzegu części.
"""
from dataclasses import dataclass

TOL = .03


@dataclass(frozen=True)
class Miejsce:
    """Płaszczyzna albo oś otworu (od == do), albo wnęka i fasolka z długością."""
    os: int
    od: float
    do: float
    opis: str
    punkt: tuple = ()      # gdzie na części leży; pusta krotka: cała płaszczyzna
    patrz: tuple = ()
    od_osi: bool = False   # położenie podajemy do osi symetrii, jak dla szerokości fasolki
    krotnosc: int = 1      # tyle jednakowych wnęk opisuje jeden rozmiar; 0: rozmiar podany przy innej

    @property
    def srodek(self):
        return (self.od + self.do) / 2

    @property
    def rozciagle(self):
        return self.do - self.od > TOL


@dataclass(frozen=True)
class Brakujacy:
    miejsce: Miejsce
    od: float
    do: float
    rozmiar: bool          # długość samej wnęki, a nie jej położenie


def rowne(a, b):
    return abs(a - b) <= TOL


def osiagalne(start, odcinki):
    """Położenia, do których prowadzi łańcuch odcinków."""
    znane, nowe = [], list(start)
    while nowe:
        p = nowe.pop()
        znane.append(p)
        for a, b in odcinki:
            for q, r in ((a, b), (b, a)):
                if rowne(q, p) and not any(rowne(r, z) for z in (*znane, *nowe)):
                    nowe.append(r)
    return znane


def _w_zbiorze(p, zbior):
    return any(rowne(p, z) for z in zbior)


def braki(miejsca, odcinki, brzegi):
    """Wymiary do dodania na jednej osi. brzegi: (od, do) całej części."""
    odcinki, wynik = [*odcinki, brzegi], []
    for m in sorted(miejsca, key=lambda m: (not m.rozciagle, m.od)):
        if m.rozciagle and not _w_zbiorze(m.do, osiagalne([m.od], odcinki)):
            if m.krotnosc:
                wynik.append(Brakujacy(m, m.od, m.do, True))
            odcinki.append((m.od, m.do))
        if any(_w_zbiorze(p, osiagalne(brzegi, odcinki)) for p in (m.od, m.do, m.srodek)):
            continue
        od, do = (m.srodek, m.srodek) if m.od_osi else (m.od, m.do)
        brzeg, cel = min(((brzegi[0], od), (brzegi[1], do)), key=lambda p: round(abs(p[0] - p[1]), 3))
        wynik.append(Brakujacy(m, brzeg, cel, False))
        odcinki.append((brzeg, cel))
    return wynik
