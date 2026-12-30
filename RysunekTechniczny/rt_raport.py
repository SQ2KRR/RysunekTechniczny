"""Krótki raport z opracowania rysunku: co się nie udało, co sprawdzić, co zrobiono.

Pełny raport techniczny opisuje każdą ścianę w każdym rzucie. Dla prostej płytki to
ponad sto wierszy, w których ginie jedno ważne zdanie. Ten moduł łączy powtórzenia
i nadaje każdej uwadze jeden z trzech poziomów. Czyta polski tekst źródłowy, bo jest
wspólny dla wszystkich etapów; tłumaczenie następuje dopiero przy wyświetlaniu.
"""
import re
from collections import defaultdict

BLAD, SPRAWDZ, INFO = 'blad', 'sprawdz', 'info'
NAGLOWKI = {BLAD: 'NIE UDAŁO SIĘ', SPRAWDZ: 'SPRAWDŹ', INFO: 'INFORMACJE'}
LIMIT_SCIAN = 12

_BLEDY = re.compile(r'nieutworzona|nie powstał|nie utworzono|nieukończon|nie ukończono|pominięty (widok|szczegół)'
                    r'|KONFLIKT|błąd|nie uzyskano|nie wykonano|: pominięto wymiarowanie', re.I)
_INFORMACJE = re.compile(r'^Rozpoznane cechy|^Cechy –|^ISTNIEJE|^BAZA|^Pamięć BREP|^Izometria \(|^Isometric \('
                         r'|(wymiary ze szkicu|od krawędzi|głębokości wnęk|symetrii i otworów|linie niewidoczne) — '
                         r'|bez miejsca 0\.|poprawiono położenie|^Usunięto \d+ nadmiarowych|rzuty przesunięte'
                         r'|: odnośnik|zastąpiono oznaczeniem|^Gwint z historii')
# Uwagi o jednym rzucie: jeśli wymiaru naprawdę brakuje, mówi o tym osobna pozycja „DO UZUPEŁNIENIA”.
_POMIJANE = re.compile(r'^(Uwagi:|Pokrycie rozpoznanych cech.*|PO ZMIANIE WYGLĄDU:|)$'
                       r'|brak jednoznacznej widocznej krawędzi kołowej|wszystkich odrębnych środków grupy')
_PRZEJSCIE = re.compile(r'^([^:]+): \S+ Face(\d+): (zaokrąglenie|faza), ([\d.]+) mm')
_WALEC = re.compile(r'\((\d+(?:, ?\d+)*),?\): nierozstrzygnięta powierzchnia walcowa')
_PRZYCIETA = re.compile(r'\((\d+(?:, ?\d+)*),?\): (?:długość lub głębokość|położenie osi) przyciętej')
_POLOZENIE = re.compile(r'^DO UZUPEŁNIENIA: .*\((\d+(?:, ?\d+)*),?\): położenie osi od bazy')
_W_RZUCIE = re.compile(r'ściany \((\d+(?:, ?\d+)*),?\) — nierozstrzygnięte')
_TYP = re.compile(r'Face(\d+): typ (\w+) poza rozpoznawaniem')
_OBRZEZE = re.compile(r'/ Face(\d+) Ø[\d.]+: nakładające się obrzeża')
_NIEUKONCZONY = re.compile(r'^NIEZWERYFIKOWANE: Nie ukończono analizy widoku: (.+)$')


def _numery(zapis):
    return {int(n) for n in re.findall(r'\d+', zapis)}


def _sciany(numery):
    lista = sorted(numery)
    return ', '.join(f'Face{n}' for n in lista[:LIMIT_SCIAN]) + (' …' if len(lista) > LIMIT_SCIAN else '')


class _Zbior:
    """Wiersze o tych samych cechach, zebrane ze wszystkich rzutów."""

    def __init__(self):
        self.przejscia = defaultdict(lambda: defaultdict(set))  # rodzaj → wymiar → ściany bez wymiaru
        self.opisane = set()
        self.walce, self.przyciete, self.inne, self.obrzeza, self.polozenia = (set() for _ in range(5))

    def przyjmij(self, wiersz):
        """True, gdy wiersz trafił do zestawienia i nie trzeba go powtarzać."""
        p = _PRZEJSCIE.match(wiersz)
        if p:
            stan, sciana, rodzaj, wymiar = p.groups()
            self.opisane.add(int(sciana))
            if not stan.startswith(('ISTNIEJE', 'BAZA')):
                self.przejscia[rodzaj][float(wymiar)].add(int(sciana))
            return True
        for wzor, cel in ((_WALEC, self.walce), (_PRZYCIETA, self.przyciete), (_TYP, self.inne),
                          (_OBRZEZE, self.obrzeza), (_POLOZENIE, self.polozenia), (_W_RZUCIE, self.walce)):
            trafienie = wzor.search(wiersz)
            if trafienie:
                cel.update(_numery(trafienie[1]))
                return True
        return False

    def wpisy(self):
        znak = {'zaokrąglenie': 'R', 'faza': ''}
        nazwa = {'zaokrąglenie': 'Zaokrąglenia bez wymiaru', 'faza': 'Fazy bez wymiaru'}
        for rodzaj, wymiary in self.przejscia.items():
            lista = ', '.join(f'{len(s)} × {znak[rodzaj]}{w:g}' for w, s in sorted(wymiary.items()))
            yield SPRAWDZ, f'{nazwa[rodzaj]}: {lista}. Dodaj jeden wymiar albo uwagę ogólną, jeśli są potrzebne.'
        if self.polozenia:
            yield SPRAWDZ, f'Otwory bez wymiaru położenia od bazy: {_sciany(self.polozenia)}. Osie symetrii lub okrąg podziałowy mogą wystarczyć.'
        przyciete = self.przyciete - self.opisane
        if przyciete:
            yield SPRAWDZ, f'Otwory przecięte inną wnęką: sprawdź ich głębokość i położenie ({_sciany(przyciete)}).'
        walce = self.walce - self.opisane - przyciete
        if walce:
            yield SPRAWDZ, f'Powierzchnie walcowe nierozpoznane jako otwór ani wałek: {_sciany(walce)}.'
        if self.inne:
            # Torusy i kule przy zaokrągleniach to ich narożniki, a nie osobne cechy.
            narozniki = bool(self.przejscia or self.opisane)
            opis = 'Narożniki zaokrągleń' if narozniki else 'Powierzchnie spoza rozpoznawanych profili'
            yield INFO if narozniki else SPRAWDZ, f'{opis}: {len(self.inne)}.'


def _poziom(wiersz):
    if _INFORMACJE.search(wiersz):
        return INFO
    return BLAD if _BLEDY.search(wiersz) else SPRAWDZ


def wpisy(wiersze):
    """[(poziom, tekst)] bez powtórzeń, w kolejności: błędy, sprawdź, informacje."""
    wiersze = list(dict.fromkeys(w.strip() for tekst in wiersze for w in str(tekst).splitlines()))
    pominiete = {w.split(': pominięty widok')[0].split(': ')[-1] for w in wiersze if ': pominięty widok' in w}
    zbior, wynik = _Zbior(), []
    for w in wiersze:
        powtorzony = _NIEUKONCZONY.match(w)
        if _POMIJANE.search(w) or (powtorzony and powtorzony[1] in pominiete) or zbior.przyjmij(w):
            continue
        if not w.startswith(('ISTNIEJE', 'BAZA', 'Pamięć BREP')):  # poprawne wymiary i czasy są w pełnym raporcie
            wynik.append((_poziom(w), w.removeprefix('DO UZUPEŁNIENIA: ')))
    wynik.extend(zbior.wpisy())
    return sorted(wynik, key=lambda p: tuple(NAGLOWKI).index(p[0]))


def krotki(naglowek, wiersze, tr=lambda t: t):
    """Gotowy tekst krótkiego raportu."""
    pozycje = wpisy(wiersze)
    ile = {p: sum(q == p for q, _ in pozycje) for p in NAGLOWKI}
    linie = [tr(naglowek), '', tr(f'Nie udało się: {ile[BLAD]}. Do sprawdzenia: {ile[SPRAWDZ]}. Informacje: {ile[INFO]}.')]
    for poziom, tytul in NAGLOWKI.items():
        if ile[poziom]:
            linie += ['', tr(tytul)] + ['• ' + tr(t) for p, t in pozycje if p == poziom]
    return '\n'.join(linie)
