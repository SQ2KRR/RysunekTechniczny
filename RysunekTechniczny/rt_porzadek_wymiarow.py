"""Porządek wymiarów według PN-EN ISO 129-1: bez powtórzeń, krótsze bliżej części. Czyste liczby."""
from dataclasses import dataclass

TOL = .05             # mm modelu
STYK = .5             # mm papieru: wymiary w szeregu mają wspólną linię pomocniczą
PIERWSZY_MM = 10.
KROK_MM = 7.
GROT_MM = 7.          # grot z ogonkiem poza liniami pomocniczymi
CIASNO = (8., 5.6)    # gdy na arkuszu brakuje miejsca; 5,6 mm to nadal 1,6 wysokości pisma 3,5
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
    obok: bool = False  # ASME: napis wpisany w linię, a za krótka linia odsyła go na zewnątrz grotów

    @property
    def zajete(self):
        """Napis dłuższy od wymiaru wystaje na boki i też potrzebuje miejsca."""
        if self.obok:
            return self.od - GROT_MM, self.do + GROT_MM + self.napis
        s, pol = (self.od + self.do) / 2, self.napis / 2
        return min(self.od, s - pol), max(self.do, s + pol)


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


def odleglosci(numery, pierwszy=PIERWSZY_MM, krok=KROK_MM):
    return {n: pierwszy + nr * krok for n, nr in numery.items()}
