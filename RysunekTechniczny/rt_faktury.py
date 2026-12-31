"""Molet i inne faktury jako ogólny zarys z umownym wzorem. Czyste liczby, bez FreeCAD.

Każdy ząbek moletu to kilka ścian, więc rzut pokrętła liczyłby się minutami, a na papierze
dałby czarną plamę. Norma ISO 6413 i tak każe rysować wzór umownie: gładki zarys i cienkie linie.
Tutaj jest opis takiego wzoru: gdzie leży, w którą stronę biegnie i z jaką podziałką.

Punkt na fakturze ma współrzędne rozwinięcia (x, y): na płaszczyźnie zwykłe, a na powierzchni
obrotowej x biegnie wzdłuż osi, y po obwodzie.
"""
from dataclasses import asdict, dataclass, replace
from math import atan2, ceil, cos, degrees, floor, hypot, pi, radians, sin, sqrt
from statistics import median

PLASZCZYZNA, OBROT = 'plaszczyzna', 'obrot'
PROG_WYDLUZENIA = 1.8     # element dłuższy niż 1,8 swojej szerokości to prążek, krótszy to romb lub punkt
CZOLOWO = .15             # przy samym zarysie walca linie zlewają się, więc tam ich nie rysujemy


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def suma(p, *skladniki):
    """p + Σ k·v"""
    return tuple(a + sum(k * v[i] for k, v in skladniki) for i, a in enumerate(p))


@dataclass(frozen=True)
class Faktura:
    typ: str
    poczatek: tuple
    os: tuple          # płaszczyzna: normalna na zewnątrz; obrót: oś
    x: tuple           # płaszczyzna: oś x rozwinięcia; obrót: kierunek y = 0
    y: tuple
    pola: tuple        # wielokąty w rozwinięciu
    rodziny: tuple     # ((kąt w stopniach od osi x, odstęp w mm), ...)
    wysokosc: float
    promien: float = 0.
    profil: tuple = () # obrót: ((t, r), ...) zarysu, rosnąco po t
    znak: int = 1      # -1: faktura wewnątrz otworu
    bryla: int = 0     # numer bryły w zespole
    rodzaj: str = 'molet'

    def r(self, t):
        p = self.profil
        if t <= p[0][0]:
            return p[0][1]
        for (t0, r0), (t1, r1) in zip(p, p[1:]):
            if t <= t1:
                return r0 + (r1 - r0) * (t - t0) / max(t1 - t0, 1e-12)
        return p[-1][1]

    def punkt(self, x, y):
        """(punkt, normalna) w przestrzeni."""
        if self.typ == PLASZCZYZNA:
            return suma(self.poczatek, (x, self.x), (y, self.y)), self.os
        fi = y / self.promien
        radialny = suma((0., 0., 0.), (cos(fi), self.x), (sin(fi), self.y))
        return suma(self.poczatek, (x, self.os), (self.r(x), radialny)), tuple(self.znak * q for q in radialny)

    def przeksztalc(self, punkt, wektor):
        """Ta sama faktura w innym układzie, na przykład w osiach rzutu."""
        return replace(self, poczatek=punkt(self.poczatek), os=wektor(self.os), x=wektor(self.x), y=wektor(self.y))

    @property
    def podzialka(self):
        return min(o for _, o in self.rodziny)

    @property
    def nazwa(self):
        if len(self.rodziny) > 1:
            return 'krzyżowy'
        kat = abs(self.rodziny[0][0]) % 180
        if self.typ == PLASZCZYZNA or min(abs(kat - 90), 90 - abs(kat - 90)) < 3:
            return 'prosty'
        return 'skośny'


def do_slownika(f):
    return asdict(f)


def ze_slownika(d):
    def krotki(v):
        return tuple(map(krotki, v)) if isinstance(v, (list, tuple)) else v
    return Faktura(**{k: krotki(v) for k, v in d.items()})


# ---------------------------------------------------------------- wzór z położenia ząbków

def otoczka(punkty):
    """Wypukły wielokąt przeciwnie do ruchu wskazówek zegara."""
    p = sorted(set((round(x, 6), round(y, 6)) for x, y in punkty))
    if len(p) < 3:
        return tuple(p)

    def polowa(kolejne):
        w = []
        for q in kolejne:
            while len(w) > 1 and ((w[-1][0] - w[-2][0]) * (q[1] - w[-2][1]) - (w[-1][1] - w[-2][1]) * (q[0] - w[-2][0])) <= 0:
                w.pop()
            w.append(q)
        return w
    return tuple(polowa(p)[:-1] + polowa(p[::-1])[:-1])


def zarys_gorny(punkty):
    """Górna krawędź otoczki (t, r): kształt, który zostałby po dotknięciu części linijką."""
    def nad(a, b, c):
        """O ile b wystaje nad odcinek a–c; mikrometry to szum obliczeń, a nie kształt."""
        return b[1] - a[1] - (c[1] - a[1]) * (b[0] - a[0]) / (c[0] - a[0])
    poziomy = []
    for t, r in sorted(punkty):
        if poziomy and t - poziomy[-1][0] < 1e-3:
            poziomy[-1][1] = max(poziomy[-1][1], r)
        else:
            poziomy.append([t, r])
    poziomy[-1][0] = max(p[0] for p in punkty)
    wynik = []
    for q in poziomy:
        while len(wynik) > 1 and nad(wynik[-2], wynik[-1], q) < 2e-3:
            wynik.pop()
        wynik.append(tuple(q))
    return tuple(wynik) if len(wynik) > 1 else ()


def kierunek_i_wydluzenie(punkty):
    """(kąt dłuższej osi w stopniach, długość / szerokość) śladu jednego ząbka."""
    n = len(punkty)
    sx, sy = sum(p[0] for p in punkty) / n, sum(p[1] for p in punkty) / n
    a = sum((p[0] - sx) ** 2 for p in punkty)
    b = sum((p[1] - sy) ** 2 for p in punkty)
    c = sum((p[0] - sx) * (p[1] - sy) for p in punkty)
    kat = atan2(2 * c, a - b) / 2
    def rozpietosc(k):
        w = [(p[0] - sx) * cos(k) + (p[1] - sy) * sin(k) for p in punkty]
        return max(w) - min(w)
    dl, szer = rozpietosc(kat), rozpietosc(kat + pi / 2)
    return degrees(kat), dl / max(szer, 1e-9)


def _najblizsze_roznice(srodki, ile=60):
    """Różnice położeń sąsiadów, po jednym zwrocie z każdej pary."""
    wynik = []
    krok = max(1, len(srodki) // ile)
    for a in srodki[::krok]:
        d = sorted((hypot(b[0] - a[0], b[1] - a[1]), b[0] - a[0], b[1] - a[1]) for b in srodki if b is not a)[:8]
        wynik += [(l, dx, dy) if (dx, dy) > (0, 0) else (l, -dx, -dy) for l, dx, dy in d if l > 1e-6]
    return sorted(wynik)


def _wektory_siatki(srodki):
    """Dwa najkrótsze niezależne wektory siatki ząbków."""
    roznice = _najblizsze_roznice(srodki)
    if not roznice:
        return ()
    l1, x1, y1 = roznice[len([r for r in roznice if r[0] < 1.05 * roznice[0][0]]) // 2]
    for l2, x2, y2 in roznice:
        if abs(x1 * y2 - x2 * y1) > .3 * l1 * l2:
            return (x1, y1), (x2, y2)
    return ((x1, y1),)


def _odstep_wzdluz(srodki, kat):
    """Odstęp równoległych rzędów o kierunku kat."""
    nx, ny = -sin(radians(kat)), cos(radians(kat))
    k = sorted(p[0] * nx + p[1] * ny for p in srodki)
    skok = [b - a for a, b in zip(k, k[1:])]
    prog = .2 * max(skok, default=0.)
    skok = [s for s in skok if s > prog]
    return median(skok) if skok else 0.


def rodziny(srodki, slad):
    """Kierunki i odstępy linii umownego wzoru. slad: punkty obrysu jednego ząbka."""
    kat, wydluzenie = kierunek_i_wydluzenie(slad)
    if wydluzenie > PROG_WYDLUZENIA:
        odstep = _odstep_wzdluz(srodki, kat)
        return ((round(kat, 2), odstep),) if odstep > 0 else ()
    wektory = _wektory_siatki(srodki)
    if len(wektory) < 2:
        return ()
    (x1, y1), (x2, y2) = wektory
    pole = abs(x1 * y2 - x2 * y1)
    return tuple((round(degrees(atan2(y, x)), 2), pole / hypot(x, y)) for x, y in wektory)


# ---------------------------------------------------------------- linie wzoru

def _przetnij(wielokat, kx, ky, k):
    """Odcinki prostej {-ky·x + kx·y = k} wewnątrz wielokąta."""
    def strona(p):
        return -ky * p[0] + kx * p[1] - k
    trafienia = []
    for a, b in zip(wielokat, (*wielokat[1:], wielokat[0])):
        sa, sb = strona(a), strona(b)
        if (sa < 0) == (sb < 0):
            continue
        w = sa / (sa - sb)
        trafienia.append((a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w))
    trafienia.sort(key=lambda p: p[0] * kx + p[1] * ky)
    return list(zip(trafienia[::2], trafienia[1::2]))


def odcinki(faktura, odstep_min):
    """Linie wzoru w rozwinięciu. Zbyt gęstą podziałkę rozrzedzamy całkowitą wielokrotnością."""
    wynik = []
    for kat, odstep in faktura.rodziny:
        krok = odstep * max(1, ceil(odstep_min / odstep - 1e-9))
        kx, ky = cos(radians(kat)), sin(radians(kat))
        for pole in faktura.pola:
            k = [-ky * x + kx * y for x, y in pole]
            for j in range(ceil(min(k) / krok), floor(max(k) / krok) + 1):
                wynik += _przetnij(pole, kx, ky, (j + .5) * krok if len(faktura.rodziny) == 1 else j * krok)
    return wynik


def uprosc_linie(p, tol):
    """Mniej punktów przy odchyłce do tol (Douglas–Peucker)."""
    if len(p) < 3:
        return tuple(p)
    (ax, ay), (bx, by) = p[0], p[-1]
    dl = hypot(bx - ax, by - ay)
    def odl(q):
        if dl < 1e-12:
            return hypot(q[0] - ax, q[1] - ay)
        return abs((bx - ax) * (q[1] - ay) - (by - ay) * (q[0] - ax)) / dl
    i = max(range(1, len(p) - 1), key=lambda i: odl(p[i]))
    if odl(p[i]) <= tol:
        return (p[0], p[-1])
    return uprosc_linie(p[:i + 1], tol)[:-1] + uprosc_linie(p[i:], tol)


class FakturaRzutu:
    """Faktura w osiach rzutu (Z do widza) i to, co ją zasłania."""

    def __init__(self, faktura, widoczny, dokladnosc):
        self.faktura = faktura
        self.widoczny = widoczny        # funkcja (x, y, z) → bool
        self.dokladnosc = dokladnosc

    def linie(self, odstep_min):
        """Widoczne linie wzoru: łamane 2D w mm modelu."""
        wynik = []
        for a, b in odcinki(self.faktura, odstep_min):
            n = max(6, min(160, ceil(hypot(b[0] - a[0], b[1] - a[1]) / self.dokladnosc)))
            biezaca = []
            for i in range(n + 1):
                p, norm = self.faktura.punkt(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                if norm[2] > CZOLOWO and self.widoczny(*p):
                    biezaca.append((p[0], p[1]))
                    continue
                wynik.append(biezaca)
                biezaca = []
            wynik.append(biezaca)
        return [uprosc_linie(l, self.dokladnosc / 12) for l in wynik if len(l) > 1]


def linie_w_granicy(faktury, odstep_min, granica):
    """(linie, odstęp): gdy odcinków jest więcej niż granica, wzór się rozrzedza, a nie urywa."""
    odstep = odstep_min
    for _ in range(12):
        linie = [l for f in faktury for l in f.linie(odstep)]
        if sum(len(l) - 1 for l in linie) <= granica:
            return linie, odstep
        odstep *= sqrt(2)
    return [], odstep


def napis(f):
    """(nazwa, podziałka) do odnośnika na arkuszu: tyle da się zmierzyć na bryle."""
    if f.rodzaj == 'siatka':
        return 'Siatka z drutów', round(f.podzialka, 1)
    return ('Molet ' + f.nazwa if f.typ == OBROT else 'Faktura powierzchni'), round(f.podzialka, 1)
