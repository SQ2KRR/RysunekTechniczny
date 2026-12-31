"""Rowek o pochyłych ściankach: klinowy pod pasek, trapezowy i na jaskółczy ogon. Czyste liczby, bez FreeCAD.

Takiego rowka nie opisują same położenia krawędzi: wykonawca ustawia nóż albo frez pod kątem,
więc rysunek podaje szerokość przy powierzchni i kąt, a szerokość dna z nich wynika.
"""
from dataclasses import dataclass
from math import acos, degrees, hypot

TOL = 1e-3


@dataclass(frozen=True)
class RowekPochyly:
    gora: tuple     # dwa punkty modelu na krawędziach przy powierzchni
    dno: tuple      # dwa punkty modelu na krawędziach dna

    @property
    def szerokosc(self):
        return _odl(*self.gora)

    @property
    def szerokosc_dna(self):
        return _odl(*self.dno)

    @property
    def jaskolczy(self):
        """Dno szersze od wlotu; kąt podaje się wtedy przy dnie, a nie między ściankami."""
        return self.szerokosc_dna > self.szerokosc

    @property
    def ramiona(self):
        """(ramię, wierzchołek, ramię) mierzonego kąta w punktach modelu."""
        (a, b), (c, d) = self.gora, self.dno
        if self.jaskolczy:
            return a, c, d
        k = self.szerokosc / (self.szerokosc - self.szerokosc_dna)
        return a, tuple(p + (q - p) * k for p, q in zip(a, c)), b

    @property
    def kat(self):
        a, w, b = self.ramiona
        return _kat(a, w, b)


def _odl(p, q):
    return hypot(*(a - b for a, b in zip(p, q)))


def _kat(a, w, b):
    u, v = (tuple(x - y for x, y in zip(p, w)) for p in (a, b))
    return degrees(acos(max(-1., min(1., sum(x * y for x, y in zip(u, v)) / (hypot(*u) * hypot(*v))))))


def rowek(gora, dno):
    """RowekPochyly albo None, gdy ścianki są prostopadłe do dna lub pochylone niejednakowo."""
    r = RowekPochyly(tuple(gora), tuple(dno))
    if min(r.szerokosc, r.szerokosc_dna, abs(r.szerokosc - r.szerokosc_dna)) < TOL:
        return None
    srodki = [tuple((p + q) / 2 for p, q in zip(*para)) for para in (gora, dno)]
    kierunek = [(q - p) / r.szerokosc for p, q in zip(*gora)]
    przesuniecie = sum((a - b) * k for a, b, k in zip(*srodki, kierunek))
    return r if abs(przesuniecie) < TOL else None


# ---------------------------------------------------------------- rowek na obwodzie

@dataclass(frozen=True)
class RowekToczony:
    """Klinowy rowek na obwodzie, położenia wzdłuż osi części."""
    od: float
    do: float
    promien: float
    dno_od: float
    dno_do: float
    promien_dna: float

    def przekroj(self, os, w_bok):
        def p(t, r):
            return tuple(a + r * b for a, b in zip(os.punkt_na(t), w_bok))
        return rowek((p(self.od, self.promien), p(self.do, self.promien)), (p(self.dno_od, self.promien_dna), p(self.dno_do, self.promien_dna)))


def rowki_toczone(stozki, czopy):
    """Dwa kolejne stożki: schodzący do dna i wychodzący z niego. stozki: [(od, do, promień na początku, promień na końcu)],
    czopy: promienie walców; koło wielorowkowe ma dna wszystkich rowków opisane jednym czopem."""
    wynik = []
    stozki = sorted(stozki)
    for a, c in zip(stozki, stozki[1:]):
        dno = a[3]
        if a[2] > dno + TOL and abs(c[2] - dno) < TOL and abs(a[2] - c[3]) < TOL and any(abs(r - dno) < TOL for r in czopy):
            wynik.append(RowekToczony(a[0], c[1], a[2], a[1], c[0], dno))
    return wynik
