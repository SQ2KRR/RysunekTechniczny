"""Ocena rysunku części wzorcowej. Czyste dane, bez FreeCAD i Qt.

Porównujemy odczytany rysunek z listą wymiarów, których potrzebuje wykonawca, oraz z zasadami
norm rysunkowych. Ocena nie korzysta z rozpoznawania cech ani z planu wymiarów dodatku,
bo program sprawdzany własną logiką zawsze wypadłby dobrze.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import re

TOL = .02            # mm modelu
TOL_POLOZENIA = .15  # mm modelu: TechDraw środkuje rzut z niewielkim zapasem
OSIE_MODELU = {'x': (1., 0., 0.), 'y': (0., 1., 0.), 'z': (0., 0., 1.)}
TA_SAMA_LINIA = .5   # mm papieru: wymiary w jednym szeregu
ODSTEP_W_PISMACH = 1.5
MIN_PISMO = 2.5
MIN_STOSUNEK_LINII = 1.9
BLAD, UWAGA, POSREDNI = 'BŁĄD', 'UWAGA', 'POŚREDNIO'

WYMIARY, RZUTOWANIE, RZUTY = 'PN-EN ISO 129-1', 'PN-EN ISO 5456-2', 'PN-EN ISO 128-3'
PODZIALKI, PISMO, LINIE, GWINTY = 'PN-EN ISO 5455', 'PN-EN ISO 3098-1', 'PN-EN ISO 128-2', 'PN-EN ISO 6410-1'
ARKUSZE = 'PN-EN ISO 5457'


@dataclass(frozen=True)
class Oczekiwany:
    rodzaj: str          # 'dlugosc', 'srednica', 'promien', 'gwint', 'faza', 'kat'
    wartosc: float
    opis: str
    liczba: int = 1
    os: str = ''         # 'x', 'y' albo 'z' modelu; dla długości i kąta
    zakres: tuple = ()   # (od, do) wzdłuż osi: sama wartość myliłaby grubość 10 z odległością 10


@dataclass(frozen=True)
class Wymiar:
    nazwa: str
    widok: str
    wartosc: float
    napis: str
    kierunek: str = ''            # 'poziom', 'pion' albo '' dla skośnych i średnic na okręgu
    os: tuple = ()                # kierunek pomiaru w przestrzeni
    zakres: tuple = ()            # (od, do) wzdłuż tej osi, mm modelu
    zakres_papieru: tuple = ()    # (od, do) wzdłuż linii wymiarowej, mm papieru
    linia: float = 0.             # odległość linii od środka rzutu, mm papieru
    pismo: float = 3.5

    @property
    def srednica(self):
        return bool(re.match(r'(\d+\s*[×x]\s*)?[Ø⌀]', self.napis))

    @property
    def promien(self):
        return bool(re.match(r'(\d+\s*[×x]\s*)?R', self.napis))


@dataclass(frozen=True)
class Rzut:
    nazwa: str
    typ: str                      # 'Front', 'Top', 'Left', 'Przekroj', 'Pomocniczy'
    x: float
    y: float
    obrys: tuple                  # (szerokość, wysokość) mm papieru
    podpis: tuple                 # skrót widocznych krawędzi; równe podpisy to ten sam obraz
    osie: int
    prosty: bool = True           # patrzy wzdłuż osi modelu; części wzorcowe stoją w układzie prosto


@dataclass(frozen=True)
class Rysunek:
    metoda: str
    symbol: str
    skala: float
    rzuty: tuple
    wymiary: tuple
    opisy: tuple                  # teksty odnośników i adnotacji
    zasloniete: tuple = ()
    poza_ramka: tuple = ()        # napisy i rzuty wystające z pola rysunku
    kontur: float = .5
    cienka: float = .25


@dataclass(frozen=True)
class Wpis:
    stan: str
    zasada: str
    opis: str


def rowne(a, b, tol=TOL):
    return abs(a - b) <= tol


def zapis(wartosc):
    return f'{wartosc:g}'.replace('.', ',')


def krotnosc(tekst):
    m = re.match(r'\s*(\d+)\s*[×x]\s*(?=\D|\d+(?:[.,]\d+)?\s*[×x])', tekst)
    return int(m[1]) if m else 1


# ---------------------------------------------------------------- komplet wymiarów

def liniowe(rysunek):
    return [w for w in rysunek.wymiary if not w.srednica and not w.promien]


def na_osi(wymiary, os):
    """Wymiary mierzone wzdłuż wskazanej osi modelu."""
    return [w for w in wymiary if w.zakres and all(rowne(a, b) for a, b in zip(w.os, OSIE_MODELU[os]))]


def obok(a, b):
    return rowne(a, b, TOL_POLOZENIA)


def polaczone(poczatek, wymiary):
    """Położenia, do których da się dojść łańcuchem wymiarów z położenia początkowego."""
    znane, nowe = [], [poczatek]
    while nowe:
        p = nowe.pop()
        znane.append(p)
        for w in wymiary:
            for a, b in (w.zakres, w.zakres[::-1]):
                if obok(a, p) and not any(obok(b, q) for q in (*znane, *nowe)):
                    nowe.append(b)
    return znane


def stan_dlugosci(rysunek, o):
    """None, gdy długość podano wprost; inaczej wpis o wymiarze pośrednim albo brakującym."""
    wymiary = na_osi(liniowe(rysunek), o.os)
    if any(obok(w.zakres[0], o.zakres[0]) and obok(w.zakres[1], o.zakres[1]) for w in wymiary):
        return None
    if any(obok(p, o.zakres[1]) for p in polaczone(o.zakres[0], wymiary)):
        return Wpis(POSREDNI, WYMIARY, f'{zapis(o.wartosc)} ({o.opis}): do policzenia z innych wymiarów')
    return Wpis(BLAD, WYMIARY, f'brak {zapis(o.wartosc)} ({o.opis})')


def policz(rysunek, rodzaj, wartosc):
    """Ile razy rysunek podaje średnicę, promień, gwint albo fazę o danej wartości."""
    teksty = [*rysunek.opisy, *(w.napis for w in rysunek.wymiary)]
    if rodzaj == 'srednica':
        return sum(krotnosc(w.napis) for w in rysunek.wymiary if w.srednica and rowne(w.wartosc, wartosc))
    if rodzaj == 'promien':
        return sum(krotnosc(w.napis) for w in rysunek.wymiary if w.promien and rowne(w.wartosc, wartosc))
    if rodzaj == 'gwint':
        return sum(krotnosc(t) for t in teksty if re.search(rf'M{zapis(wartosc)}(?![\d,.])', t.replace('.', ',')))
    if rodzaj == 'kat':
        return sum(bool(re.search(rf'(?<![\d,×]){re.escape(zapis(wartosc))}°', t.replace('.', ','))) for t in teksty)
    wzor = rf'(?<![\d,]){re.escape(zapis(wartosc))}\s*×\s*45°'
    return sum(krotnosc(t) for t in teksty if re.search(wzor, t.replace('.', ',')))


ZNAKI = {'srednica': 'Ø{}', 'promien': 'R{}', 'gwint': 'M{}', 'faza': '{} × 45°', 'kat': '{}°'}


def komplet(rysunek, oczekiwane):
    """Każda potrzebna cecha jest zwymiarowana, a powtarzalna ma podaną liczbę."""
    zuzyte = Counter()
    for o in oczekiwane:
        if o.rodzaj == 'dlugosc':
            wpis = stan_dlugosci(rysunek, o)
            if wpis:
                yield wpis
            continue
        # Pochylenie ściany określa kąt albo szerokość na drugim końcu; norma dopuszcza oba zapisy.
        if o.rodzaj == 'kat' and stan_dlugosci(rysunek, o) is None:
            continue
        napis = ZNAKI[o.rodzaj].format(zapis(o.wartosc))
        zasada = GWINTY if o.rodzaj == 'gwint' else WYMIARY
        klucz = (o.rodzaj, o.wartosc)
        zostalo = policz(rysunek, *klucz) - zuzyte[klucz]
        zuzyte[klucz] += o.liczba
        if zostalo >= o.liczba:
            continue
        if zostalo > 0:
            yield Wpis(BLAD, zasada, f'{napis} ({o.opis}): podano {zostalo} z {o.liczba}')
        else:
            yield Wpis(BLAD, zasada, f'brak {napis} ({o.opis})')


# ---------------------------------------------------------------- zasady wymiarowania

def powtorzenia(rysunek):
    """Każdy wymiar podaje się raz, a łańcuch nie może być zamknięty."""
    pierwsze, zbiory = {}, defaultdict(list)
    for w in sorted(liniowe(rysunek), key=lambda w: w.wartosc):
        if not w.zakres:
            continue
        a, b = (round(z, 1) for z in w.zakres)
        if (w.os, a, b) in pierwsze:
            yield Wpis(BLAD, WYMIARY, f'wymiar {zapis(w.wartosc)} podany dwa razy')
            continue
        pierwsze[w.os, a, b] = w
        z_a = next((z for z in zbiory[w.os] if a in z), {a})
        z_b = next((z for z in zbiory[w.os] if b in z), {b})
        if z_a is z_b:
            yield Wpis(BLAD, WYMIARY, f'zamknięty łańcuch: {zapis(w.wartosc)} wynika z pozostałych wymiarów')
            continue
        zbiory[w.os] = [z for z in zbiory[w.os] if z is not z_a and z is not z_b] + [z_a | z_b]


def jednakowe_okregi(rysunek):
    """Cztery takie same promienie w jednym rzucie opisuje jeden wymiar z krotnością, a nie cztery odnośniki."""
    ile = Counter((w.widok, w.napis) for w in rysunek.wymiary if (w.srednica or w.promien) and not w.kierunek and krotnosc(w.napis) == 1)
    for (_, napis), n in ile.items():
        if n > 1:
            yield Wpis(BLAD, WYMIARY, f'{napis} podano {n} razy osobno; wystarczy jeden wymiar z krotnością')


def zapisy_liczb(rysunek):
    """Zera końcowe sugerują dokładność, której nikt nie zamawiał."""
    for w in rysunek.wymiary:
        if re.search(r'[.,]\d*0(?!\d)', w.napis):
            yield Wpis(BLAD, WYMIARY, f'{w.napis}: zbędne zero na końcu liczby')


def podwojne_fazy(rysunek, oczekiwane):
    for o in oczekiwane:
        if o.rodzaj != 'faza' or not policz(rysunek, 'faza', o.wartosc):
            continue
        nogi = [w for w in liniowe(rysunek) if rowne(w.wartosc, o.wartosc)]
        if nogi:
            yield Wpis(BLAD, WYMIARY, f'faza {zapis(o.wartosc)} × 45° ma odnośnik i jeszcze {len(nogi)} osobne wymiary')


def pary_rownolegle(rysunek):
    """Pary równoległych wymiarów po tej samej stronie rzutu, których zakresy zachodzą na siebie."""
    w = [w for w in rysunek.wymiary if w.kierunek and w.zakres_papieru]
    for i, a in enumerate(w):
        for b in w[i + 1:]:
            if (a.widok, a.kierunek) != (b.widok, b.kierunek) or a.linia * b.linia <= 0:
                continue
            if min(a.zakres_papieru[1], b.zakres_papieru[1]) - max(a.zakres_papieru[0], b.zakres_papieru[0]) > TOL:
                yield a, b


def kolejnosc(rysunek):
    """Krótszy wymiar leży bliżej części, inaczej linie pomocnicze przecinają linie wymiarowe."""
    for a, b in pary_rownolegle(rysunek):
        maly, duzy = sorted((a, b), key=lambda w: w.zakres_papieru[1] - w.zakres_papieru[0])
        w_srodku = duzy.zakres_papieru[0] - TOL <= maly.zakres_papieru[0] and maly.zakres_papieru[1] <= duzy.zakres_papieru[1] + TOL
        if w_srodku and abs(maly.linia) > abs(duzy.linia) + TA_SAMA_LINIA:
            yield Wpis(BLAD, WYMIARY, f'{maly.napis} leży dalej od części niż dłuższy wymiar {duzy.napis}')


def odstepy(rysunek):
    for a, b in pary_rownolegle(rysunek):
        odstep = abs(a.linia - b.linia)
        potrzebny = ODSTEP_W_PISMACH * max(a.pismo, b.pismo)
        if odstep < potrzebny - TOL:
            yield Wpis(BLAD, WYMIARY, f'linie wymiarów {a.napis} i {b.napis} są {zapis(round(odstep, 1))} mm od siebie; '
                                      f'napis potrzebuje {zapis(round(potrzebny, 1))} mm')


def napisy(rysunek):
    for para in rysunek.zasloniete:
        yield Wpis(UWAGA, WYMIARY, f'napis może być zasłonięty: {para}')
    for w in rysunek.wymiary:
        if w.pismo < MIN_PISMO:
            yield Wpis(BLAD, PISMO, f'napis {w.napis} ma {zapis(w.pismo)} mm wysokości')


# ---------------------------------------------------------------- rzuty i arkusz

def polozenie_rzutow(rysunek):
    """Miejsce rzutu mówi, z której strony patrzymy, więc musi zgadzać się z metodą i symbolem."""
    znak = 1 if rysunek.metoda == 'E' else -1
    rzuty = {r.typ: r for r in rysunek.rzuty}
    glowny = rzuty.get('Front')
    if glowny is None:
        yield Wpis(BLAD, RZUTOWANIE, 'brak rzutu głównego')
        return
    if rysunek.symbol != rysunek.metoda:
        yield Wpis(BLAD, RZUTOWANIE, 'symbol w tabliczce nie odpowiada położeniu rzutów')
    gora, lewy = rzuty.get('Top'), rzuty.get('Left')
    if gora and ((glowny.y - gora.y) * znak <= 0 or not rowne(gora.x, glowny.x, TA_SAMA_LINIA)):
        yield Wpis(BLAD, RZUTOWANIE, 'widok z góry leży po złej stronie albo nie w linii z głównym')
    if lewy and ((lewy.x - glowny.x) * znak <= 0 or not rowne(lewy.y, glowny.y, TA_SAMA_LINIA)):
        yield Wpis(BLAD, RZUTOWANIE, 'widok z lewej leży po złej stronie albo nie w linii z głównym')


def zbedne_rzuty(rysunek):
    znane = {}
    for r in rysunek.rzuty:
        if r.typ not in ('Front', 'Top', 'Left'):
            continue
        if r.podpis in znane:
            yield Wpis(BLAD, RZUTY, f'rzut {r.nazwa} jest taki sam jak {znane[r.podpis]}; wystarczy jeden')
        znane.setdefault(r.podpis, r.nazwa)


def ustawienie(rysunek):
    for r in rysunek.rzuty:
        if not r.prosty:
            yield Wpis(BLAD, RZUTY, f'rzut {r.nazwa} pokazuje część ukośnie, więc jej wymiary są skrócone')


def przekroje(rysunek, potrzebne):
    """Każdy rowek wpustowy potrzebuje własnego przekroju; wymiary drugiego na przekroju pierwszego mylą wykonawcę."""
    ile = sum(r.typ == 'Przekroj' for r in rysunek.rzuty)
    if ile < potrzebne:
        yield Wpis(BLAD, RZUTY, f'przekrojów jest {ile}, a część potrzebuje {potrzebne}')


def osie(rysunek, obrotowa):
    if not obrotowa:
        return
    for r in rysunek.rzuty:
        if r.typ != 'Pomocniczy' and not r.osie:
            yield Wpis(BLAD, LINIE, f'rzut {r.nazwa} części obrotowej nie ma osi')


def arkusz(rysunek):
    from math import floor, log10
    podstawa = rysunek.skala / 10 ** floor(log10(rysunek.skala))
    if not any(rowne(podstawa, p, 1e-6) for p in (1, 2, 5, 10)):
        yield Wpis(UWAGA, PODZIALKI, f'podziałka {zapis(rysunek.skala)} spoza szeregu')
    for nazwa in rysunek.poza_ramka:
        yield Wpis(BLAD, ARKUSZE, f'{nazwa} wychodzi poza ramkę')
    if rysunek.kontur < MIN_STOSUNEK_LINII * rysunek.cienka:
        yield Wpis(BLAD, LINIE, 'linia gruba powinna być dwa razy grubsza od cienkiej')


def ocen(rysunek, oczekiwane, obrotowa=False, potrzebne_przekroje=0):
    """Wszystkie uwagi do rysunku, w kolejności ważności."""
    wpisy = [*komplet(rysunek, oczekiwane), *podwojne_fazy(rysunek, oczekiwane), *powtorzenia(rysunek),
             *jednakowe_okregi(rysunek), *zapisy_liczb(rysunek), *ustawienie(rysunek), *przekroje(rysunek, potrzebne_przekroje),
             *kolejnosc(rysunek), *odstepy(rysunek), *napisy(rysunek), *polozenie_rzutow(rysunek),
             *zbedne_rzuty(rysunek), *osie(rysunek, obrotowa), *arkusz(rysunek)]
    waga = (BLAD, UWAGA, POSREDNI)
    return sorted(dict.fromkeys(wpisy), key=lambda w: waga.index(w.stan))


# ---------------------------------------------------------------- raport

def bledy(wpisy):
    return sum(w.stan == BLAD for w in wpisy)


def raport(wyniki, naglowek, tr=str):
    """Tekst do przeczytania i wysłania. wyniki: [(nazwa wzorca, wpisy albo tekst błędu)]; tr tłumaczy zdania."""
    udane = [n for n, w in wyniki if not isinstance(w, str) and not bledy(w)]
    wiersze = [naglowek, tr(f'Bez błędów: {len(udane)} z {len(wyniki)} części.'), '']
    for nazwa, wpisy in wyniki:
        if isinstance(wpisy, str):
            wiersze += [f'✗ {tr(nazwa)}', '   ' + tr(f'RYSUNEK NIE POWSTAŁ: {wpisy}'), '']
            continue
        wiersze.append(f'{"✗" if bledy(wpisy) else "✓"} {tr(nazwa)}')
        wiersze += [f'   {tr(w.stan)} · {tr(w.opis)} · {w.zasada}' for w in wpisy]
        wiersze.append('')
    return '\n'.join(wiersze)
