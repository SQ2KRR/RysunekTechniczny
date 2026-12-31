"""Wszystkie granice liczenia w jednym miejscu: jawne, opisane i do zmiany w oknie „Granice liczenia”.

FreeCAD nie potrafi przerwać raz zaczętego rzutu, więc przed bardzo dużym modelem trzeba się zatrzymać.
Dobra wartość zależy jednak od komputera i cierpliwości, dlatego decyduje użytkownik, a nie stała w kodzie.
"""
from dataclasses import dataclass

USTAWIENIA = 'User parameter:BaseApp/Preferences/Mod/RysunekTechniczny'
GDZIE = '☰ → Granice liczenia'


@dataclass(frozen=True)
class Granica:
    klucz: str
    nazwa: str
    domyslna: int
    najmniej: int
    najwiecej: int
    jednostka: str
    opis: str


GRANICE = {g.klucz: g for g in (
    Granica('umownie_od', 'Molet i siatka umownie od', 150, 0, 1000000, 'ścian',
            'Od tylu ścian molet i siatka z drutów stają się gładkim zarysem z cienkim wzorem. Mniejsze modele pokazują każdy ząbek i drut.'),
    Granica('pytaj_od', 'Pytanie przed liczeniem od', 5000, 500, 1000000, 'ścian',
            'Powyżej tej liczby dodatek podaje orientacyjny czas i pyta, czy liczyć. Liczy się model już po uproszczeniu moletu.'),
    Granica('podglad', 'Podgląd na żywo do', 6000, 500, 1000000, 'ścian',
            'Większy model nie pokazuje się w podglądzie panelu, żeby nie blokować FreeCAD przy każdej zmianie. Rysunek i tak powstanie.'),
    Granica('wymiary', 'Pełne wymiary do', 2000, 100, 100000, 'ścian',
            'Większy model dostaje rzuty, izometrię i wymiary gabarytowe. Pełne wymiarowanie trwa wtedy wiele minut.'),
    Granica('czesci_zespolu', 'Wymiary części w zespole do', 4, 1, 10000, 'części',
            'Większy zespół dostaje rysunek złożeniowy z gabarytami. Pełne wymiary mają rysunki pojedynczych części. '
            'Dotyczy ustawienia „Wymiary: Auto”.'),
    Granica('wymiary_dodane', 'Dodatkowe wymiary położenia do', 14, 0, 200, 'wymiarów',
            'Tyle brakujących położeń dodatek dopisze sam. Większa liczba zaciera rysunek.'),
    Granica('kreski', 'Linie umownego wzoru do', 600, 0, 20000, 'odcinków na rzut',
            'Gdy wzór potrzebuje więcej linii, rozrzedza się. Zero wyłącza wzór i zostawia sam zarys.'),
    Granica('cieniowanie', 'Kolor i światłocień do', 40000, 500, 1000000, 'ścian',
            'Większy model na planszy i plakacie zostaje rysunkiem liniowym.'),
    Granica('trojkaty', 'Dokładność koloru do', 250000, 10000, 5000000, 'trójkątów',
            'Siatka do kolorowania. Więcej trójkątów to gładsze przejścia i dłuższe liczenie. Kontury zawsze są dokładne.'),
    Granica('punkty', 'Kontury planszy do', 200000, 20000, 5000000, 'punktów',
            'Łączna długość konturów jednej figury planszy lub plakatu.'),
)}

TRYBY_MOLETU = {
    'auto': ('Automatycznie', 'Umownie, gdy model przekracza granicę „Molet i siatka umownie od”, a uproszczenie skraca liczenie.'),
    'zawsze': ('Zawsze umownie', 'Każdy rozpoznany molet i każda siatka jest gładkim zarysem z cienkim wzorem, jak na rysunku warsztatowym.'),
    'pytaj': ('Pytaj', 'Przy dużym modelu dodatek pokaże obie możliwości z czasem.'),
    'nigdy': ('Każdy ząbek i drut', 'Rysunek zawsze pokazuje pełną geometrię. Duże modele liczą się długo.')}


def _preferencje():
    try:
        import FreeCAD
        return FreeCAD.ParamGet(USTAWIENIA)
    except (ImportError, AttributeError):   # testy liczb i proces w tle działają bez FreeCAD
        return None


def granica(klucz):
    g, p = GRANICE[klucz], _preferencje()
    if p is None:
        return g.domyslna
    return min(g.najwiecej, max(g.najmniej, p.GetInt('Granica_' + klucz, g.domyslna)))


def ustaw(klucz, wartosc):
    p = _preferencje()
    if int(wartosc) == GRANICE[klucz].domyslna:
        p.RemInt('Granica_' + klucz)      # nowa wersja może mieć lepszą wartość domyślną
    else:
        p.SetInt('Granica_' + klucz, int(wartosc))


def tryb_moletu():
    p = _preferencje()
    tryb = p.GetString('TrybMoletu', 'auto') if p is not None else 'auto'
    return tryb if tryb in TRYBY_MOLETU else 'auto'


def ustaw_tryb_moletu(tryb):
    _preferencje().SetString('TrybMoletu', tryb)


def zmieniona(klucz):
    return granica(klucz) != GRANICE[klucz].domyslna


def przekroczona(klucz, wartosc):
    """Zdanie, które mówi, co zatrzymało pracę i gdzie to zmienić."""
    return f'Granica „{GRANICE[klucz].nazwa}” to {granica(klucz)}, a jest {wartosc} (zmienisz ją w {GDZIE}).'
