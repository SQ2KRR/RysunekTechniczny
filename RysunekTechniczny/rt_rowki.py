"""Rowki wpustowe na wałku i w piaście, rozpoznane z płaskiego dna i dwóch ścian bocznych."""
from dataclasses import dataclass

from rt_rozpoznanie_cech import _cross, _dot, _norm, _v, ta_sama_os

TOL = 1e-3
KAT = 1e-5
MAX_ROWKOW = 3    # więcej jednakowych rowków to wielowypust, a on ma własny opis


@dataclass(frozen=True)
class Rowek:
    os: object
    normalna: tuple      # od osi przez środek rowka na zewnątrz
    szerokosc: float
    dno: float           # odległość dna od osi
    zakres: tuple        # (od, do) wzdłuż osi, razem z zaokrągleniami
    srednica: float      # wałka albo otworu
    w_piascie: bool
    zaokraglony: bool

    @property
    def dlugosc(self):
        return self.zakres[1] - self.zakres[0]

    @property
    def glebokosc(self):
        """Wymiar do sprawdzenia suwmiarką: d − t1 na wałku, d + t2 w piaście."""
        return self.srednica / 2 + self.dno

    def obejmuje(self, cecha):
        """Zaokrąglony koniec rowka wygląda jak pół otworu, ale otworem nie jest."""
        return (cecha.rodzaj == 'otwor' and abs(cecha.srednica - self.szerokosc) < TOL
                and abs(abs(_dot(cecha.os.kierunek, self.normalna)) - 1) < KAT
                and self.zakres[0] < self.os.rzut(cecha.os.punkt) < self.zakres[1])

    @property
    def bok(self):
        return _norm(_cross(self.os.kierunek, self.normalna))

    def punkt(self, t, wzdluz_normalnej, w_bok=0.):
        return tuple(p + wzdluz_normalnej * n + w_bok * b
                     for p, n, b in zip(self.os.punkt_na(t), self.normalna, self.bok))


def _normalna(f):
    u0, u1, v0, v1 = f.ParameterRange
    return _norm(_v(f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)))


def _wspolna_krawedz(a, b):
    return any(e.isSame(k) for e in a.Edges for k in b.Edges)


def _obejmuje(walec, glowna, od, do):
    """Walec ma własny punkt zerowy na osi; bez przeliczenia gubiły się rowki dalej od początku wałka."""
    t = sorted(glowna.rzut(walec['os'].punkt_na(walec[k])) for k in ('t0', 't1'))
    return t[0] <= od + TOL and t[1] >= do - TOL


def _sciany_boczne(dno, plaskie, bok, os):
    """Przesunięcia ścian po obu stronach płaszczyzny symetrii."""
    wynik = []
    for f, n in plaskie:
        if abs(abs(_dot(n, bok)) - 1) <= KAT and _wspolna_krawedz(dno, f):
            wynik.append(_dot(tuple(a - b for a, b in zip(_v(f.Vertexes[0].Point), os.punkt)), bok))
    return wynik


def _czubki(e, os):
    """Skrajne punkty łuku wzdłuż osi; wierzchołków tam zwykle nie ma."""
    import Part
    if not isinstance(e.Curve, Part.Circle):
        return []
    c, r = _v(e.Curve.Center), float(e.Curve.Radius)
    punkty = [tuple(a + z * r * k for a, k in zip(c, os.kierunek)) for z in (1, -1)]
    return [p for p in punkty if e.distToShape(Part.Vertex(*p))[0] < TOL]


def _zakres(f, os):
    t = [os.rzut(p) for e in f.Edges for p in (*(_v(v.Point) for v in e.Vertexes), *_czubki(e, os))]
    return min(t), max(t)


def rowki(ksztalt, rozpoznanie):
    """Rowki równoległe do osi głównej, symetryczne względem niej."""
    import Part
    glowna = rozpoznanie.os_glowna()
    if glowna is None:
        return []
    plaskie = [(f, _normalna(f)) for f in ksztalt.Faces if isinstance(f.Surface, Part.Plane)]
    walce = [w for w in rozpoznanie.walce() if ta_sama_os(w['os'], glowna)]
    wynik = []
    for f, n in plaskie:
        if abs(_dot(n, glowna.kierunek)) > KAT:
            continue
        odl = _dot(tuple(a - b for a, b in zip(_v(f.Vertexes[0].Point), glowna.punkt)), n)
        w_piascie = odl < 0          # dno w piaście patrzy ku osi
        if abs(odl) < TOL:
            continue
        kierunek = tuple(-a for a in n) if w_piascie else n
        boki = _sciany_boczne(f, plaskie, _norm(_cross(glowna.kierunek, kierunek)), glowna)
        if len(boki) != 2 or abs(sum(boki)) > TOL:
            continue
        od, do = _zakres(f, glowna)
        strona = 'wewnetrzna' if w_piascie else 'zewnetrzna'
        pasujace = [w for w in walce if w['strona'] == strona and _obejmuje(w, glowna, od, do)
                    and (abs(odl) > w['r'] if w_piascie else abs(odl) < w['r'])]
        if not pasujace:
            continue
        d = 2 * (max if w_piascie else min)(w['r'] for w in pasujace)
        zaokraglony = any(isinstance(e.Curve, Part.Circle) for e in f.Edges)
        wynik.append(Rowek(glowna, kierunek, abs(boki[0] - boki[1]), abs(odl), (od, do), d, w_piascie, zaokraglony))
    return wynik if len(wynik) <= MAX_ROWKOW else []


def _w_rowku(f, r):
    for v in f.Vertexes:
        p = _v(v.Point)
        t = r.os.rzut(p)
        q = tuple(a - b for a, b in zip(p, r.os.punkt_na(t)))
        if not r.zakres[0] - TOL <= t <= r.zakres[1] + TOL or abs(_dot(q, r.bok)) > r.szerokosc / 2 + TOL or _dot(q, r.normalna) < r.dno - TOL:
            return False
    return True


def _toczona(f, os):
    import Part
    from rt_rozpoznanie_cech import Os, _kanon
    s = f.Surface
    if isinstance(s, Part.Plane):
        return abs(abs(_dot(_v(s.Axis), os.kierunek)) - 1) < KAT
    if isinstance(s, (Part.Cylinder, Part.Cone, Part.Toroid)):
        return ta_sama_os(Os(_v(s.Apex if isinstance(s, Part.Cone) else s.Center), _kanon(_v(s.Axis))), os)
    return isinstance(s, Part.Sphere) and os.odleglosc(_v(s.Center)) < TOL


def sam_walek(ksztalt, wpusty):
    """Czy poza rowkami część jest toczona, więc każdy rzut z boku wygląda tak samo."""
    os = wpusty[0].os
    return all(_toczona(f, os) or any(_w_rowku(f, r) for r in wpusty) for f in ksztalt.Faces)
