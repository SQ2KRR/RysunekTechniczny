"""Większy arkusz w tej samej podziałce, gdy wymiary nie mieszczą się czytelnie na dobranym automatycznie.

Format wybieramy przed wymiarowaniem, kiedy nie wiadomo jeszcze, ile linii wymiarowych stanie
wokół rzutów. Dlatego po wymiarowaniu sprawdzamy wynik i w razie potrzeby bierzemy następny arkusz.
Arkusza wybranego przez użytkownika nie zmieniamy.
"""
from math import dist

from rt_jezyk import tr

WIEKSZY = {'A4': 'A3', 'ANSIA': 'ANSIB'}
ODDECH_MM = 26.       # o tyle rosną odstępy między rzutami: miejsce na dwa dodatkowe pasy wymiarów
NAJMNIEJSZY_ODDECH_MM = 6.
REZERWY_MM = ((34., 50.), (27., 40.), (20., 30.))    # (wokół rzutów, między rzutami) od wygodnych do koniecznych


def oznacz(strony, format_wybrany):
    """Zapamiętuje, że format dobrał program; tylko taki wolno potem zmienić."""
    from rt_uklad import SZEREGI
    if format_wybrany not in SZEREGI:
        return
    for page in strony:
        if 'RTFormatAuto' not in page.PropertiesList:
            page.addProperty('App::PropertyBool', 'RTFormatAuto', 'Rysunek techniczny', 'Format arkusza dobrany automatycznie')
        page.RTFormatAuto = True


def wiekszy_format(page):
    from rt_szablony import rozpoznaj_szablon
    if not getattr(page, 'RTFormatAuto', False):
        return None
    return WIEKSZY.get(rozpoznaj_szablon(page.Template.Template)[0])


def _ruchome(page):
    """Grupa rzutów i widoki spoza niej. Rzuty w grupie mają współrzędne względem niej."""
    return [o for o in page.Views if o.TypeId == 'TechDraw::DrawProjGroup'
            or o.isDerivedFrom('TechDraw::DrawViewPart') and o.TypeId != 'TechDraw::DrawProjGroupItem']


def na_wiekszy(page):
    """Wymienia arkusz na następny z szeregu. Rysunek zostaje tak samo daleko od górnej krawędzi."""
    from rt_dodatkowe_cad import otworz
    from rt_proces_cad import gotowy
    from rt_szablony import rozpoznaj_szablon
    from rt_uklad import FORMATY
    from rt_zmiana_metody_cad import wymien_tabliczke
    nowy = wiekszy_format(page)
    if nowy is None:
        return False
    stary, _, orientacja, _ = rozpoznaj_szablon(page.Template.Template)
    bok = 0 if orientacja == 'P' else 1
    wyzej = FORMATY[nowy][bok] - FORMATY[stary][bok]
    wymien_tabliczke(page, nowy)
    for o in _ruchome(page):
        o.Y = float(o.Y) + wyzej
    page.Document.recompute()
    gotowy(page)
    otworz(page)
    return True


def _odstep(a, b):
    """Odległość dwóch obrysów; ujemnej nie ma, bo rzuty się nie nakładają."""
    return max(a[0] - b[1], b[0] - a[1], a[2] - b[3], b[2] - a[3], 0.)


def rozsun(page, oddech):
    """Odsuwa rzuty od głównego proporcjonalnie do odległości, więc krawędzie rzutów powiązanych dalej leżą w linii."""
    from rt_dodatkowe_cad import na_arkusz
    from rt_izometria import pomocnicza
    from rt_audyt_ukladu import przesun_prostokat
    from rt_warsztat import widoki_strony
    from rt_wymiary import obwiednia_z_geometrii
    from rt_zmiana_metody_cad import grupy_rzutow, przesun
    glowny = grupy_rzutow(page)[0].Anchor
    widoki = [v for v in widoki_strony(page) if not pomocnicza(v)]
    srodki = {v.Name: na_arkusz(v, (0, 0)) for v in widoki}
    obrysy = {v.Name: przesun_prostokat(obwiednia_z_geometrii(v), srodki[v.Name]) for v in widoki}
    x, y = srodki[glowny.Name]
    inne = [n for n in srodki if n != glowny.Name]
    if not inne:
        return
    najblizszy = min(inne, key=lambda n: _odstep(obrysy[glowny.Name], obrysy[n]))
    k = oddech / max(1., dist(srodki[najblizszy], (x, y)))
    przesun(page, {n: ((a - x) * k, (b - y) * k) for n, (a, b) in srodki.items()}, glowny.Name)
    page.Document.recompute()


def _od_nowa(page, nowy):
    """Pełne rozplanowanie na większym arkuszu. Rysunek 1:2 z A4 na A3 zwykle mieści się już w 1:1.
    False, gdy arkusz ma układ, którego planowanie nie obsługuje, na przykład dwa przekroje."""
    from rt_arkusz import dane_arkusza, zastosuj
    from rt_uklad import uklad_zwarty
    try:
        dane = dane_arkusza(page)
    except ValueError:
        return False
    _, _, rozmiary, lewy, gora, przekroj, nazwa = dane
    for rezerwa, odstep in REZERWY_MM:
        try:
            plan = uklad_zwarty(*rozmiary, lewy, gora, przekroj, nowy, nazwa[1], nazwa[2] == 'P', None, False, rezerwa, odstep)
        except ValueError:
            continue
        if plan['skala'] >= float(page.Scale) - 1e-9:
            zastosuj(page, dane, plan)
            return True
    return False


def _rozstaw(page, nowe):
    from rt_dopasowanie_ramki_cad import dosun_do_ramki
    from rt_porzadek_cad import ustaw_pasy, ustaw_srednice
    from rt_proces_cad import gotowy
    from rt_rowki_pochyle_cad import ustaw_katy
    for krok in (lambda: ustaw_pasy(page, nowe, na_arkuszu=False), lambda: dosun_do_ramki(page),
                 lambda: ustaw_pasy(page, nowe), lambda: ustaw_katy(page, nowe), lambda: ustaw_srednice(page, nowe)):
        gotowy(page)
        krok()
    gotowy(page)


def daj_miejsce(page, nowe):
    """Zdanie do raportu po zmianie arkusza albo pusty tekst, gdy rysunek był czytelny."""
    from rt_zmiana_metody_cad import _bloki, grupy_rzutow, liczba_zaslonietych, mieszcza_sie
    nowy = wiekszy_format(page)
    if nowy is None or len(grupy_rzutow(page)) != 1 or not liczba_zaslonietych(page):
        return ''
    if _od_nowa(page, nowy):
        _rozstaw(page, nowe)
        return _opis(page, nowy)
    doc = page.Document
    doc.openTransaction(tr('Większy arkusz'))
    try:
        na_wiekszy(page)
        oddech = ODDECH_MM
        rozsun(page, oddech)
        _rozstaw(page, nowe)
        while oddech > NAJMNIEJSZY_ODDECH_MM and not mieszcza_sie(page, _bloki(page)[0]):
            oddech /= 2
            rozsun(page, -oddech)
            _rozstaw(page, nowe)
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return _opis(page, nowy)


def _opis(page, nowy):
    return f'{page.Label}: arkusz {nowy} zamiast mniejszego, bo wymiary nie mieściły się czytelnie.'
