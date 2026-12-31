"""Porządek wymiarów według PN-EN ISO 129-1: bez powtórzeń, krótsze bliżej części. Czyste liczby."""
from dataclasses import dataclass

TOL = .05             # mm modelu
STYK = .5             # mm papieru: wymiary w szeregu mają wspólną linię pomocniczą
PIERWSZY_MM = 10.
KROK_MM = 7.
GROT_MM = 7.          # grot z ogonkiem poza liniami pomocniczymi
GROTY_NA_ZEWNATRZ_MM = 10.   # krótszą linię TechDraw wymiaruje grotami z zewnątrz
CIASNO = (8., 5.6)    # gdy na arkuszu brakuje miejsca; 5,6 mm to nadal 1,6 wysokości pisma 3,5
LUZ_NAPISU = .8       # mm między napisem a linią pomocniczą
MIJANKA = .95         # wysokości pisma: o tyle napisy sąsiednich pasów schodzą ze środka linii


@dataclass(frozen=True)
class Odcinek:
    nazwa: str
    os: tuple           # kierunek w modelu
    od: float
    do: float
    waga: int           # mniejsza zostaje: 0 gabaryt, 1 wymiar potrzebny wykonawcy, 2 reszta


@dataclass(frozen=True)
class Linia:
    nazwa: str
    od: float           # mm papieru wzdłuż linii wymiarowej
    do: float
    napis: float        # długość napisu na papierze
    obok: bool = False  # napis nie mieści się między liniami pomocniczymi, więc stoi za grotem

    @property
    def zajete(self):
        """Napis dłuższy od wymiaru wystaje na boki i też potrzebuje miejsca."""
        if self.obok:
            return self.od - GROT_MM, self.do + GROT_MM + self.napis
        a, b = self.pole_napisu
        groty = GROT_MM if self.do - self.od < GROTY_NA_ZEWNATRZ_MM else 0.
        return min(self.od - groty, a), max(self.do + groty, b)

    @property
    def pole_napisu(self):
        s = srodek_napisu(self)
        return s - self.napis / 2, s + self.napis / 2


def srodek_napisu(l):
    return l.do + GROT_MM + l.napis / 2 if l.obok else (l.od + l.do) / 2


def mijanka(linie, numery, wysokosc, zapas):
    """{nazwa: przesunięcie napisu wzdłuż linii} dla ciasnych pasów ASME: napisy stoją na przemian
    wyżej i niżej, więc pas nie musi mieć szerokości całej liczby. None, gdy linia jest na to za krótka."""
    ruch = MIJANKA * wysokosc
    if any(l.obok or l.do - l.od < 2 * (ruch + wysokosc / 2 + zapas) for l in linie):
        return None
    return {l.nazwa: ruch if numery[l.nazwa] % 2 else -ruch for l in linie}


def zbedne(odcinki):
    """Nazwy wymiarów, które powtarzają inny albo zamykają łańcuch."""
    grupy, wynik = {}, []
    for o in sorted(odcinki, key=lambda o: (o.waga, o.do - o.od)):
        zbiory = grupy.setdefault(o.os, [])
        a, b = (next((z for z in zbiory if any(abs(p - q) <= TOL for q in z)), None) for p in (o.od, o.do))
        if a is not None and a is b:
            wynik.append(o.nazwa)
            continue
        nowy = [*(a or [o.od]), *(b or [o.do])]
        grupy[o.os] = [z for z in zbiory if z is not a and z is not b] + [nowy]
    return wynik


def pasy(linie):
    """{nazwa: numer pasa od części}. Dłuższy wymiar zawsze stoi dalej niż objęty nim krótszy."""
    wynik, ustawione = {}, []
    for l in sorted(linie, key=lambda l: (l.do - l.od, l.od)):
        pod = [wynik[k.nazwa] for k in ustawione
               if min(l.zajete[1], k.zajete[1]) - max(l.zajete[0], k.zajete[0]) > STYK]
        wynik[l.nazwa] = max(pod, default=-1) + 1
        ustawione.append(l)
    return wynik


def _w_poprzek(l, linie, numery):
    """Położenia linii pomocniczych dalszych wymiarów, które przechodzą przez pas tego wymiaru."""
    return [p for k in linie if numery[k.nazwa] > numery[l.nazwa] for p in (k.od, k.do)]


def przesuniecia(linie, zapas=LUZ_NAPISU):
    """{nazwa: o ile przesunąć napis wzdłuż jego linii}, żeby nie przecinała go linia pomocnicza dalszego wymiaru.
    None, gdy na linii nie ma na to miejsca. zapas: odstęp napisu od końców własnej linii."""
    numery, wynik = pasy(linie), {}
    for l in linie:
        a, b = l.pole_napisu
        linie_obce = _w_poprzek(l, linie, numery)

        def wolny(ruch):
            return not any(a + ruch < p < b + ruch for p in linie_obce)
        if wolny(0.):
            continue
        ruchy = [r for p in linie_obce for r in (p - b - LUZ_NAPISU, p - a + LUZ_NAPISU)]
        dobre = [r for r in ruchy if wolny(r) and (l.obok and r > 0 or l.od + zapas < a + r and b + r < l.do - zapas)]
        wynik[l.nazwa] = min(dobre, key=abs) if dobre else None
    return wynik


def odleglosci(numery, pierwszy=PIERWSZY_MM, krok=KROK_MM):
    return {n: pierwszy + nr * krok for n, nr in numery.items()}
