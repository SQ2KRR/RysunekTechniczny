"""Które długości podać na części toczonej. Czyste liczby, bez FreeCAD."""
from dataclasses import dataclass

TOL = .02
LIMIT_STOPNI = 12


@dataclass(frozen=True)
class Stopien:
    od: float
    do: float
    promien: float
    klinowy: bool = False    # rowek o pochyłych ściankach

    @property
    def dlugosc(self):
        return self.do - self.od


def z_fazami(czopy, fazy):
    """Czop obejmuje swoje fazy: tokarz mierzy od czoła, a nie od początku fazy.

    czopy: [(od, do, promień)], fazy: [(od, do, promień większy)].
    """
    wynik = []
    for od, do, r in czopy:
        for a, b, rf in fazy:
            if abs(rf - r) > TOL:
                continue
            if abs(b - od) <= TOL:
                od = a
            elif abs(a - do) <= TOL:
                do = b
        wynik.append(Stopien(od, do, r))
    return sorted(wynik, key=lambda s: s.od)


def polacz(stopnie):
    """Sąsiednie czopy o tej samej średnicy to jeden stopień; promień przejścia należy do cieńszego."""
    wynik = []
    for s in stopnie:
        if wynik and abs(wynik[-1].promien - s.promien) <= TOL:
            wynik[-1] = Stopien(wynik[-1].od, max(wynik[-1].do, s.do), s.promien)
            continue
        if wynik:
            p = wynik[-1]
            granica = p.do if p.promien > s.promien else s.od
            wynik[-1], s = Stopien(p.od, granica, p.promien), Stopien(granica, s.do, s.promien)
        wynik.append(s)
    return wynik


def rowki_poprzeczne(stopnie):
    """(stopnie bez rowków, rowki). Rowek pod pierścień leży wewnątrz czopu, ale go nie kończy:
    czop mierzymy w całości, a rowek osobno."""
    def w_czopie(r):
        return any(s.od < r.od - TOL and r.do < s.do - TOL and s.promien > r.promien + TOL for s in stopnie)
    rowki = [r for r in stopnie if w_czopie(r)]
    return [s for s in stopnie if s not in rowki], rowki


def do_podania(stopnie):
    """[(od, do)]: całość i wszystkie stopnie oprócz jednego, żeby łańcuch był otwarty.

    Pomijamy kołnierz w środku, bo jego szerokość wynika z baz na obu końcach.
    Bez kołnierza pomijamy najdłuższy stopień, na którym odchyłki szkodzą najmniej.
    """
    if not 0 < len(stopnie) <= LIMIT_STOPNI:
        return []
    calosc = (stopnie[0].od, stopnie[-1].do)
    if len(stopnie) == 1:
        return [calosc]
    najgrubszy = max(stopnie, key=lambda s: s.promien)
    w_srodku = najgrubszy not in (stopnie[0], stopnie[-1])
    pomijany = najgrubszy if w_srodku else max(stopnie, key=lambda s: s.dlugosc)
    return [calosc, *((s.od, s.do) for s in stopnie if s is not pomijany)]
