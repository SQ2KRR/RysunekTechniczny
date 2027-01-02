"""Porządek na gotowym arkuszu: zbędne rzuty i wymiary, pasy wymiarowe, kierunki średnic.

Ruszamy tylko wymiary utworzone w bieżącej operacji. Wymiary użytkownika zostają na miejscu.
"""
from collections import defaultdict
from itertools import combinations, product
from math import atan2, cos, degrees, dist, hypot, radians, sin

from rt_jezyk import tr
from rt_objasnienia_cad import Uklad, _dot
from rt_warsztat import napis_poziomo
from rt_porzadek_wymiarow import CIASNO, KROK_MM, LUZ_NAPISU, PIERWSZY_MM, Linia, Odcinek, mijanka, odleglosci, pasy, przesuniecia, srodek_napisu, zbedne

PRZECIWNA = {'gora': 'dol', 'dol': 'gora', 'lewo': 'prawo', 'prawo': 'lewo'}
KATY_SREDNICY = (45, 30, 60, 135, 150, 120, 315, 330, 225, 210, 0, 180)   # bez pionu: napis stałby do góry nogami
PUNKTY_KRAWEDZI = 5
OKRAGLE = ('Diameter', 'Radius')
LIMIT_KRAWEDZI = 400
LUZNO = (PIERWSZY_MM, KROK_MM)
ZA_LITERA = (16., KROK_MM)   # razem z SLAD_MM omija literę przekroju
ZA_LITERA_CIASNO = (16., CIASNO[1])
GROT_W_LINII_MM = 5.5   # tyle linii z grotem musi zostać po każdej stronie napisu ASME
SLAD_MM = 4.          # tyle pasa zajmuje strzałka śladu przekroju
PRZEZ_PODPIS_MM = 25.  # tyle linii w części jest mniejszym złem niż przecięty podpis przekroju
POD_PODPISEM_MM = 17.   # podpis „Przekrój A–A” zajmuje 1–13 mm pod przekrojem, a nad linią stoi jeszcze liczba
LITERA_MM = 14.5
ODSTEP_TABLICZKI_MM = 2.
TABLICZKA = 'Tabliczka rysunkowa'   # nazwa z rt_warsztat.geometria_strony
KOLIZJA_MM = 25.       # tyle linii pomocniczej w poprzek części jest warte ominięcie jednego napisu
WAGA_RAMKI = 5         # wejście na inny rzut, tabliczkę albo ramkę jest gorsze niż ciasnota przy literze przekroju
ROZNICA_RZUTOW = .05   # mm modelu


# ---------------------------------------------------------------- zbędny rzut

def _obraz(v):
    """Widoczne i niewidoczne krawędzie w mm modelu, każde osobno."""
    s = float(v.getScale())
    return [[[(float(p.x) / s, float(p.y) / s) for p in e.discretize(PUNKTY_KRAWEDZI)] for e in krawedzie]
            for krawedzie in (v.getVisibleEdges(), v.getHiddenEdges())]


def _lezy_na(p, krawedzie):
    return any(_odleglosc_odcinka(p, a, b) <= ROZNICA_RZUTOW for k in krawedzie for a, b in zip(k, k[1:]))


def _odleglosc_odcinka(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dl = dx * dx + dy * dy
    t = 0 if dl == 0 else max(0., min(1., ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / dl))
    return hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def ten_sam_obraz(a, b):
    """Podział krawędzi bywa inny, więc porównujemy położenie linii, a nie ich spis."""
    for x, y in zip(a, b):
        if bool(x) != bool(y) or len(x) + len(y) > LIMIT_KRAWEDZI:
            return False
        if not all(_lezy_na(p, y) for k in x for p in k) or not all(_lezy_na(p, x) for k in y for p in k):
            return False
    return True


def _wolny_gorny(page):
    """(grupa, rzut z góry), jeżeli nic się jeszcze na tym rzucie nie opiera."""
    from rt_warsztat import wymiary_widoku
    grupa = next(g for g in page.Views if g.TypeId == 'TechDraw::DrawProjGroup')
    gorny = next((v for v in grupa.Views if str(v.Type) == 'Top'), None)
    bazowe = {v.BaseView.Name for v in page.Views if v.isDerivedFrom('TechDraw::DrawViewSection') and v.BaseView}
    zajety = gorny is None or gorny.Name in bazowe or wymiary_widoku(gorny)
    return grupa, None if zajety else gorny


def usun_rowny_rzut(page):
    """Widok wałka z góry jest taki sam jak z przodu; norma każe go pominąć."""
    from rt_proces_cad import gotowy
    gotowy(page)
    grupa, gorny = _wolny_gorny(page)
    if gorny is None or not ten_sam_obraz(_obraz(grupa.Anchor), _obraz(gorny)):
        return []
    _usun_gorny(page, grupa)
    return ['Pominięto widok z góry, bo jest taki sam jak rzut główny.']


def usun_rzut_walka(page, zrodlo):
    """Wałek z rowkami zwróconymi do rzutu głównego: długość rowka widać z przodu, głębokość w przekroju,
    więc widok z góry niczego nie wnosi, a zabiera miejsce na przekroje."""
    from rt_bryla import ksztalt_globalny
    from rt_rowki import rowki, sam_walek
    from rt_rozpoznanie_cech import rozpoznaj
    grupa, gorny = _wolny_gorny(page)
    if gorny is None:
        return []
    ksztalt = ksztalt_globalny(zrodlo)
    wpusty = [r for r in rowki(ksztalt, rozpoznaj(zrodlo)) if not r.w_piascie]
    kierunek = Uklad(grupa.Anchor).d
    if not wpusty or any(_dot(kierunek, r.normalna) < 1 - 1e-4 for r in wpusty) or not sam_walek(ksztalt, wpusty):
        return []
    _usun_gorny(page, grupa)
    return ['Pominięto widok z góry: rowki pokazują rzut główny i przekroje.']


def zastap_przekrojem(page):
    """Przekrój poziomy, który pokazuje wszystko, co widok z góry, staje na jego miejscu, w rzucie."""
    from rt_bryla import ten_sam
    from rt_proces_cad import gotowy
    gotowy(page)
    grupa, gorny = _wolny_gorny(page)
    # Otwór widoczny z góry zostawia widok, bo tam stoją jego średnica i położenie. Linie niewidoczne
    # automat włącza dla cech poza płaszczyzną cięcia, więc przekrój ich nie zastąpi.
    if gorny is None or getattr(gorny, 'HardHidden', False) or Uklad(gorny).okregi():
        return []
    for s in page.Views:
        if not s.isDerivedFrom('TechDraw::DrawViewSection') or not ten_sam(s.BaseView, grupa.Anchor):
            continue
        a, b = Uklad(gorny), Uklad(s)
        if _dot(a.d, b.d) < 1 - 1e-6 or _dot(a.x, b.x) < 1 - 1e-6 or not zawiera_obraz(_obraz(s), _obraz(gorny)):
            continue
        x, y = float(grupa.X) + float(gorny.X), float(grupa.Y) + float(gorny.Y)
        _usun_gorny(page, grupa, (s, x, y))
        return ['Pominięto widok z góry: to samo pokazuje przekrój, który stoi teraz na jego miejscu.']
    return []


def zawiera_obraz(przekroj, rzut):
    """Czy każda linia rzutu, także niewidoczna, leży na widocznej linii przekroju."""
    widoczne, linie = przekroj[0], [*rzut[0], *rzut[1]]
    return bool(linie) and len(widoczne) + len(linie) <= LIMIT_KRAWEDZI and all(_lezy_na(p, widoczne) for k in linie for p in k)


def _usun_gorny(page, grupa, zastepca=None):
    from rt_proces_cad import gotowy
    doc = page.Document
    doc.openTransaction(tr('Pominięcie zbędnego rzutu'))
    try:
        grupa.removeProjection('Top')
        if zastepca:
            s, s.X, s.Y = zastepca
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    gotowy(page)


# ---------------------------------------------------------------- zbędne wymiary

def _nowe_wymiary(page, nowe):
    from rt_warsztat import widoki_strony, wymiary_widoku
    return [(v, [d for d in wymiary_widoku(v) if d.Name in nowe]) for v in widoki_strony(page)]


def _kanon(klucz):
    os, a, b = klucz
    znak = next(1 if x > 0 else -1 for x in os if abs(x) > 1e-6)
    return tuple(round(x * znak, 4) + 0. for x in os), *sorted((a * znak, b * znak))


def odcinki(page, nowe, konieczne):
    """Wymiary długości w układzie modelu. Średnica podana między tworzącymi nie jest długością."""
    from rt_wymiary_szkicu_cad import klucz_wymiaru
    wynik = []
    for v, wymiary in _nowe_wymiary(page, nowe):
        u = Uklad(v)
        for d in wymiary:
            klucz = klucz_wymiaru(v, u, d)
            if klucz is None or 'Ø' in str(d.FormatSpec) or getattr(d, 'RTGwint', ''):
                continue
            waga = 0 if getattr(d, 'RTGabaryt', '') else 1 if d.Name in konieczne else 2
            wynik.append(Odcinek(d.Name, *_kanon(klucz), waga))
    return wynik


def usun_zbedne(page, nowe, konieczne):
    from rt_wymiary_czesci_cad import usun
    nazwy = zbedne(odcinki(page, nowe, konieczne))
    if not nazwy:
        return []
    usun(page, nazwy)
    page.Document.recompute()
    return [f'Pominięto {len(nazwy)} wymiarów, które wynikały z pozostałych.']


# ---------------------------------------------------------------- pasy wymiarowe

def _punkty(d):
    """Końce pomiaru w mm papieru, oś Y w górę."""
    return [(float(p.x), -float(p.y)) for p in d.getLinearPoints()[:2]]


def poziomy(d):
    """True, False albo None dla wymiaru skośnego, średnicy i kąta."""
    if str(d.Type) in ('DistanceX', 'DistanceY'):
        return str(d.Type) == 'DistanceX'
    if str(d.Type) != 'Distance':
        return None
    (ax, ay), (bx, by) = _punkty(d)
    return True if abs(ay - by) < .01 else False if abs(ax - bx) < .01 else None


def _pod_napisem(d):
    """X i Y wymiaru to środek napisu; linia wymiarowa biegnie pod nim (zmierzone: 0,77 wysokości pisma).
    Napis ASME stoi w samej linii."""
    if napis_poziomo(d):
        return 0.
    return .8 * float(d.ViewObject.Fontsize)


def _strona(d):
    if poziomy(d):
        return 'gora' if float(d.Y) > 0 else 'dol'
    return 'prawo' if float(d.X) > 0 else 'lewo'


def _linia(d):
    from rt_plan_wymiarow import obrys_napisu
    from rt_warsztat import opis_istniejacego
    i = 0 if poziomy(d) else 1
    od, do = sorted(p[i] for p in _punkty(d))
    r = obrys_napisu(opis_istniejacego(d), (0, 0))
    napis = r[2 * i + 1] - r[2 * i]
    # ISO 129-1: na zbyt krótkiej linii napis stoi za grotem, bo inaczej przecinałyby go linie pomocnicze.
    luz = 2 * GROT_W_LINII_MM if napis_poziomo(d) else 1.
    return Linia(d.Name, od, do, napis, do - od < napis + luz)


def _szerokosc(d):
    from rt_plan_wymiarow import obszar_napisu
    from rt_warsztat import opis_istniejacego
    r = obszar_napisu(opis_istniejacego(d), (0, 0))
    return r[1] - r[0]


def _slady(v):
    """[(czy pionowy, położenie w mm papieru)] śladów płaszczyzn cięcia na rzucie."""
    from rt_bryla import ten_sam
    from rt_zgodnosc import arkusz_widoku
    u, wynik = Uklad(v), []
    for q in arkusz_widoku(v).Views:
        if not q.isDerivedFrom('TechDraw::DrawViewSection') or not q.BaseView or not ten_sam(q.BaseView, v):
            continue
        x, y = u.rzut(tuple(q.SectionOrigin))
        pion = abs(_dot(tuple(q.SectionNormal), u.x)) > .5
        wynik.append((pion, (x if pion else y) * u.s))
    return wynik


def strony_sladow(v):
    slady = _slady(v)
    return {s for pion, _ in slady for s in (('gora', 'dol') if pion else ('lewo', 'prawo'))}


def obszary_sladow(v):
    """Litery i strzałki po obu końcach śladu przekroju."""
    from rt_wymiary import obwiednia_z_geometrii
    x0, x1, y0, y1 = obwiednia_z_geometrii(v)
    wynik = []
    for pion, p in _slady(v):
        if pion:
            wynik += [(p - LITERA_MM, p + LITERA_MM, y1, y1 + LITERA_MM), (p - LITERA_MM, p + LITERA_MM, y0 - LITERA_MM, y0)]
        else:
            wynik += [(x0 - LITERA_MM, x0, p - LITERA_MM, p + LITERA_MM), (x1, x1 + LITERA_MM, p - LITERA_MM, p + LITERA_MM)]
    return wynik


def podpisy_przekrojow(page, v):
    """Podpis „Przekrój A–A” pod każdym przekrojem, w układzie rzutu v."""
    from rt_dodatkowe_cad import na_arkusz
    from rt_warsztat import widoki_strony
    from rt_wymiary import obwiednia_z_geometrii
    x, y = na_arkusz(v, (0, 0))
    wynik = []
    for q in widoki_strony(page):
        if not q.isDerivedFrom('TechDraw::DrawViewSection'):
            continue
        qx, qy = na_arkusz(q, (0, 0))
        x0, x1, y0, _ = obwiednia_z_geometrii(q)
        srodek, pol = qx - x + (x0 + x1) / 2, max(22., len(q.Label) * 1.4)
        wynik.append((srodek - pol, srodek + pol, qy - y + y0 - 13, qy - y + y0 - 1))
    return wynik


class UkladPasow:
    """Położenia wymiarów jednego rzutu dla wybranych stron i odstępów."""

    def __init__(self, v, wymiary):
        from rt_wymiary import obwiednia_z_geometrii
        self.obrys = obwiednia_z_geometrii(v)
        self.wymiary = {d.Name: d for d in wymiary}
        self.linie = {d.Name: _linia(d) for d in wymiary}
        odcinki_rzutu = [tuple((x * float(v.getScale()), y * float(v.getScale())) for x, y in o) for o in Uklad(v).odcinki()]
        self.wejscie = {d.Name: _wejscie_w_czesc(d, self.obrys, odcinki_rzutu) for d in wymiary}
        # Litery i strzałki śladu przekroju stoją przy obrysie i potrzebują własnego pasa.
        self.slady = strony_sladow(v)
        self.przekroj = v.isDerivedFrom('TechDraw::DrawViewSection')
        # Poziomy napis pionowego wymiaru zajmuje pas o szerokości całej liczby.
        self.zapas = GROT_W_LINII_MM if any(map(napis_poziomo, wymiary)) else LUZ_NAPISU
        self.szerokosci = {d.Name: _szerokosc(d) for d in wymiary if napis_poziomo(d) and not poziomy(d)}

    def polozenia(self, strony, odstepy):
        x0, x1, y0, y1 = self.obrys
        wynik = {}
        for strona in PRZECIWNA:
            pierwszy, krok = odstepy.get(strona, LUZNO)
            linie = [self.linie[n] for n, s in strony.items() if s == strona]
            pierwszy += SLAD_MM if strona in self.slady else 0.
            if strona == 'dol' and self.przekroj:
                pierwszy = max(pierwszy, POD_PODPISEM_MM)
            szer = max((self.szerokosci.get(l.nazwa, 0.) for l in linie), default=0.)
            numery, ruchy = pasy(linie), None
            if szer:
                if krok == CIASNO[1] and max(numery.values()) > 0:
                    pismo = max(float(self.wymiary[n].ViewObject.Fontsize) for n in numery)
                    ruchy = mijanka(linie, numery, pismo, GROT_W_LINII_MM)
                pierwszy, krok = pierwszy + max(0., szer / 2 - 4.), szer / 2 + 2. if ruchy else szer + 2.
            ruchy = ruchy or przesuniecia(linie, self.zapas)
            for n, odl in odleglosci(numery, pierwszy, krok).items():
                srodek = srodek_napisu(self.linie[n]) + (ruchy.get(n) or 0.)
                wynik[n] = {'gora': (srodek, y1 + odl), 'dol': (srodek, y0 - odl),
                            'prawo': (x1 + odl, srodek), 'lewo': (x0 - odl, srodek)}[strona]
        return wynik

    def przeciete(self, strony):
        """Napisy przecięte liniami pomocniczymi dalszych wymiarów, na przykład „8” linią szerokości wnęki."""
        ruchy = [przesuniecia([self.linie[n] for n, s in strony.items() if s == strona], self.zapas) for strona in PRZECIWNA]
        # Napis przesunięty ze środka jest czytelny, więc kosztuje dużo mniej niż przecięty.
        return sum(1. if r is None else .2 for grupa in ruchy for r in grupa.values())

    def zajete(self, n, xy):
        """Pas razem z napisem: tu nie może stać nic obcego."""
        a, b = self.linie[n].zajete
        d = self.wymiary[n]
        if n in self.szerokosci:
            pol = self.szerokosci[n] / 2 + 1
            return xy[0] - pol, xy[0] + pol, a, b
        napis = float(d.ViewObject.Fontsize) / 2 + 1
        linia = napis if napis_poziomo(d) else _pod_napisem(d) + 1
        return (a, b, xy[1] - linia, xy[1] + napis) if poziomy(d) else (xy[0] - napis, xy[0] + linia, a, b)


def _kolizje(uklad, polozenia, przeszkody, granice):
    """przeszkody: [(prostokąt, waga)]."""
    from rt_plan_wymiarow import przecina, zawiera
    r = [uklad.zajete(n, xy) for n, xy in polozenia.items()]
    poza = WAGA_RAMKI * sum(not zawiera(granice, a) for a in r) if granice else 0
    return poza + sum(waga for a in r for b, waga in przeszkody if przecina(a, b))


def _przez_czesc(uklad, strony):
    """Ile mm linii pomocniczych biegnie przez część. Wymiar ma stać po stronie tego, co opisuje.
    Pod przekrojem linie przecinałyby jeszcze jego podpis."""
    podpis = PRZEZ_PODPIS_MM * uklad.przekroj * sum(s == 'dol' for s in strony.values())
    return podpis + sum(uklad.wejscie[n][s] for n, s in strony.items())


def _popraw_strony(koszt, strony):
    """Przestawia po jednym wymiarze, dopóki to zmniejsza koszt."""
    najlepszy = koszt(strony)
    while True:
        proby = [{**strony, n: PRZECIWNA[s]} for n, s in strony.items()]
        if not proby:
            return najlepszy, strony
        ocena, nr = min((koszt(p), i) for i, p in enumerate(proby))
        if ocena >= najlepszy:
            return najlepszy, strony
        najlepszy, strony = ocena, proby[nr]


def najlepsze_polozenia(uklad, strony, para, obce, granice):
    """Mało kolizji i krótkie linie pomocnicze; przy remisie wygodne odstępy."""
    wyniki = []
    # Czwarty odstęp ma sens tylko z mijanką napisów ASME; dla ISO dałby te same pasy co trzeci.
    mozliwe = (LUZNO, CIASNO, ZA_LITERA, ZA_LITERA_CIASNO)[:4 if uklad.szerokosci else 3]
    for nr, odstepy in enumerate(product(mozliwe, repeat=2)):
        odstepy = dict(zip(para, odstepy))

        def koszt(s):
            kolizje = _kolizje(uklad, uklad.polozenia(s, odstepy), obce, granice) + uklad.przeciete(s)
            return round(KOLIZJA_MM * kolizje + _przez_czesc(uklad, s))
        ocena, ustalone = _popraw_strony(koszt, strony)
        wyniki.append((ocena, nr, uklad.polozenia(ustalone, odstepy)))
    return min(wyniki, key=lambda w: w[:2])[2]


def rozdziel_jednakowe(linie, konce, strony):
    """Dwa czopy tej samej średnicy: dwa takie same wymiary obok siebie wyglądają na pomyłkę,
    więc ten z dalszego końca części przechodzi na swoją stronę."""
    wynik = dict(strony)
    for a, b in combinations(sorted(strony), 2):
        if wynik[a] != wynik[b] or dist((linie[a].od, linie[a].do), (linie[b].od, linie[b].do)) > .1:
            continue
        znak = 1 if wynik[a] in ('prawo', 'gora') else -1
        dalszy = min((a, b), key=lambda n: znak * konce[n])
        wynik[dalszy] = PRZECIWNA[wynik[dalszy]]
    return wynik


def _wzdluz_krawedzi(p, i, znak, odcinki):
    """Dokąd dojdzie linia pomocnicza, biegnąc po krawędzi części. Taki odcinek nic nie zasłania."""
    t = p[i]
    for _ in odcinki:
        dalej = [max(znak * a[i], znak * b[i]) for a, b in odcinki
                 if abs(a[1 - i] - p[1 - i]) < .05 and abs(b[1 - i] - p[1 - i]) < .05
                 and min(a[i], b[i]) - .05 <= t <= max(a[i], b[i]) + .05]
        nowe = max(dalej, default=znak * t)
        if nowe <= znak * t + .05:
            break
        t = znak * nowe
    return t


def _wejscie_w_czesc(d, obrys, odcinki):
    """{strona: mm linii pomocniczych prowadzonych przez rzut, a nie po jego krawędzi}."""
    i = 1 if poziomy(d) else 0
    lo, hi = obrys[2 * i:2 * i + 2]
    strony = (('lewo', 'prawo'), ('dol', 'gora'))[i]
    return {strony[0]: sum(_wzdluz_krawedzi(p, i, -1, odcinki) - lo for p in _punkty(d)) / 2,
            strony[1]: sum(hi - _wzdluz_krawedzi(p, i, 1, odcinki) for p in _punkty(d)) / 2}


def _glebokosc_zaczepienia(d):
    """Średnie położenie punktów zaczepienia w poprzek linii wymiarowej."""
    i = 1 if poziomy(d) else 0
    return sum(p[i] for p in _punkty(d)) / 2


def _przeszkody(page, v, na_arkuszu):
    """[(prostokąt, waga)] i ramka. W próbie „bez arkusza” tabliczka się nie liczy,
    bo cały rysunek można jeszcze przesunąć."""
    from rt_dodatkowe_widoki import powieksz
    from rt_rowki_pochyle_cad import obszary_katow
    from rt_warsztat import geometria_strony
    znane, granice = geometria_strony(v)
    stale = [r for nazwa, r in znane if nazwa != TABLICZKA]
    if na_arkuszu:
        stale += [powieksz(r, ODSTEP_TABLICZKI_MM) for nazwa, r in znane if nazwa == TABLICZKA]
    napisy = podpisy_przekrojow(page, v) + obszary_sladow(v) + obszary_katow(v)
    return [(r, WAGA_RAMKI) for r in stale] + [(r, 1) for r in napisy], granice if na_arkuszu else None


def ustaw_pasy(page, nowe, na_arkuszu=True):
    from rt_plan_wymiarow import obszar_napisu
    from rt_warsztat import opis_istniejacego
    from rt_wymiary import postaw
    zmieniono = 0
    for v, wszystkie in _nowe_wymiary(page, nowe):
        wymiary = [d for d in wszystkie if poziomy(d) is not None]
        if not wymiary:
            continue
        uklad = UkladPasow(v, wymiary)
        obce, granice = _przeszkody(page, v, na_arkuszu)
        strony = rozdziel_jednakowe(uklad.linie, {d.Name: _glebokosc_zaczepienia(d) for d in wymiary},
                                    {d.Name: _strona(d) for d in wymiary})
        for para in (('gora', 'dol'), ('lewo', 'prawo')):
            czesc = {n: s for n, s in strony.items() if s in para}
            for n, xy in najlepsze_polozenia(uklad, czesc, para, obce, granice).items():
                d = uklad.wymiary[n]
                if napis_poziomo(d):
                    # Napis odesłany poza groty potrafi wejść w róg, który zajmie druga para stron.
                    obce.append((obszar_napisu(opis_istniejacego(d), xy), 1))
                zmieniono += dist((float(d.X), float(d.Y)), xy) > .01
                postaw(d, xy)
    page.Document.recompute()
    return zmieniono


def _droga_w_obrysie(srodek, r, kat, obrys):
    """Ile linii wymiarowej biegnie przez część poza opisywanym okręgiem."""
    dx, dy = cos(radians(kat)), sin(radians(kat))
    t = [((obrys[1] if dx > 0 else obrys[0]) - srodek[0]) / dx] if abs(dx) > 1e-9 else []
    t += [((obrys[3] if dy > 0 else obrys[2]) - srodek[1]) / dy] if abs(dy) > 1e-9 else []
    return max(0., min(t) - r)


def _polozenia_srednicy(srodek, r, obrys, szer, katy=KATY_SREDNICY):
    for kat in katy:
        droga = _droga_w_obrysie(srodek, r, kat, obrys)
        for zapas in (8, 14, 22):
            odl = r + droga + zapas + szer / 2
            yield droga + zapas / 4, (srodek[0] + odl * cos(radians(kat)), srodek[1] + odl * sin(radians(kat)))


def _katy_luku(v, nazwa, srodek):
    """Promień wychodzi przez własny łuk, a nie przez przedłużenie okręgu."""
    p = v.getEdgeBySelection(nazwa).discretize(3)[1]
    kat = degrees(atan2(float(p.y) - srodek[1], float(p.x) - srodek[0]))
    return kat, kat + 20, kat - 20


def _przecina_linie(a, b, r):
    return any(r[0] < a[0] + (b[0] - a[0]) * i / 30 < r[1] and r[2] < a[1] + (b[1] - a[1]) * i / 30 < r[3] for i in range(3, 31))


def ustaw_srednice(page, nowe):
    """Średnicę i promień opisujemy z tego z jednakowych łuków, przy którym jest wolne miejsce."""
    from rt_plan_wymiarow import przecina, prostokat, zawiera
    from rt_warsztat import geometria_strony, opis_istniejacego
    from rt_wymiary import obwiednia_z_geometrii, postaw
    from rt_wymiary_czesci_cad import okregi_z_nazwami
    for v, wymiary in _nowe_wymiary(page, nowe):
        srednice = [d for d in wymiary if str(d.Type) in OKRAGLE and not d.Arbitrary]
        if not srednice:
            continue
        s, obrys = float(v.getScale()), obwiednia_z_geometrii(v)
        przeszkody, granice = geometria_strony(v)
        obce = [r for _, r in przeszkody] + [r for d in wymiary if str(d.Type) not in OKRAGLE for r in _pas(d)]
        obce += podpisy_przekrojow(page, v) + obszary_sladow(v)
        okregi = okregi_z_nazwami(v)
        for d in srednice:
            to_promien = str(d.Type) == 'Radius'
            promien = float(d.getRawValue()) / (1 if to_promien else 2)
            opis = opis_istniejacego(d)
            szer = (len(opis.napis) + 1) * .7 * opis.pismo
            kandydaci = []
            for nazwa, c, r in okregi:
                if abs(r - promien) > 1e-3:
                    continue
                katy = _katy_luku(v, nazwa, c) if to_promien else KATY_SREDNICY
                c = (c[0] * s, c[1] * s)
                for ocena, xy in _polozenia_srednicy(c, r * s, obrys, szer, katy):
                    pole = prostokat(xy, szer, max(2.4 * opis.pismo, szer * .75))
                    if not zawiera(granice, pole):
                        continue
                    kara = 40 * sum(przecina(pole, q) for q in obce) + 15 * sum(_przecina_linie(c, xy, q) for q in obce)
                    kandydaci.append((ocena + kara, nazwa, xy, pole))
            if not kandydaci:
                continue
            _, nazwa, xy, pole = min(kandydaci)
            d.References2D = [(v, [nazwa])]
            postaw(d, xy)
            obce.append(pole)
    page.Document.recompute()


def scal_promienie(page, nowe):
    """Jednakowe zaokrąglenia opisuje jeden wymiar z krotnością, jak otwory: „4×R5”."""
    from rt_plan_wymiarow import przecina
    from rt_wymiary_czesci_cad import usun
    for _, wymiary in _nowe_wymiary(page, nowe):
        grupy, zywe = {}, {d.Name for d in wymiary}
        for d in wymiary:
            if str(d.Type) == 'Radius' and not d.Arbitrary:
                grupy.setdefault((round(float(d.getRawValue()), 3), str(d.FormatSpec)), []).append(d)
        for (_, zapis), grupa in grupy.items():
            if len(grupa) < 2:
                continue
            pola = {d.Name: _pas(d)[0] for d in grupa}
            # Poprzednia grupa promieni mogła już stracić część wymiarów, a do usuniętego nie wolno sięgać.
            obce = [r for d in wymiary if d.Name in zywe and d not in grupa for r in _pas(d)]
            zostaje = min(grupa, key=lambda d: (sum(przecina(pola[d.Name], r) for r in obce), -float(d.X), -float(d.Y)))
            zostaje.FormatSpec = f'{len(grupa)}×{zapis}'
            zbedne_nazwy = pola.keys() - {zostaje.Name}
            zywe -= zbedne_nazwy
            usun(page, sorted(zbedne_nazwy))
    page.Document.recompute()


def _pas(d):
    """Napis, linia wymiarowa i linie pomocnicze."""
    from rt_plan_wymiarow import obszar_napisu
    from rt_warsztat import opis_istniejacego
    x, y = float(d.X), float(d.Y)
    wynik = [obszar_napisu(opis_istniejacego(d), (x, y))]
    if poziomy(d) is None:
        return wynik
    (ax, ay), (bx, by) = _punkty(d)
    if poziomy(d):
        y -= _pod_napisem(d)
        wynik += [(min(ax, bx), max(ax, bx), y - .5, y + .5)]
        return wynik + [(p - .5, p + .5, min(q, y), max(q, y)) for p, q in ((ax, ay), (bx, by))]
    x += _pod_napisem(d)
    wynik += [(x - .5, x + .5, min(ay, by), max(ay, by))]
    return wynik + [(min(p, x), max(p, x), q - .5, q + .5) for p, q in ((ax, ay), (bx, by))]


# ---------------------------------------------------------------- zaokrąglone końce rowka

def konce_rowkow(widoki, rowki):
    """TechDraw 26.3 rysuje krzywą przenikania dwóch walców jako cięciwę, przez co rowek ma ostre końce.

    Z góry krzywa jest łukiem o promieniu b/2, a w przekroju leży na obwodzie wałka.
    Kładziemy więc właściwy łuk i ukrywamy błędny odcinek.
    """
    from rt_izometria import pomocnicza
    for r in (r for r in rowki if r.zaokraglony and not r.w_piascie):
        pol = r.szerokosc / 2
        for v in widoki:
            if pomocnicza(v):
                continue
            u = Uklad(v)
            if _dot(u.d, r.normalna) > 1 - 1e-4:
                for t in (r.zakres[0] + pol, r.zakres[1] - pol):
                    zastap_luki(v, u.rzut(r.punkt(t, 0)), pol)
            elif v.isDerivedFrom('TechDraw::DrawViewSection') and abs(_dot(u.d, r.os.kierunek)) > 1 - 1e-4:
                zastap_luki(v, u.rzut(r.os.punkt), r.srednica / 2)


def otwory_na_walcu(widoki, cechy):
    """Brzeg otworu wierconego w wałku jest krzywą przenikania, a TechDraw 26.3 rysuje ją w strzępach.
    Patrząc wzdłuż wiertła, widać dokładny okrąg, więc rysujemy go zamiast nich."""
    from rt_izometria import pomocnicza
    from rt_objasnienia_cad import luk_kosmetyczny
    otwory = [c for c in cechy if c.rodzaj in ('otwor', 'gwint') and c.os is not None and c.srednica and c.dane.get('kat', 0) > 6.28]
    for v in widoki:
        if pomocnicza(v) or v.isDerivedFrom('TechDraw::DrawViewSection'):
            continue
        u = Uklad(v)
        for c in otwory:
            if abs(_dot(u.d, c.os.kierunek)) < 1 - 1e-4:
                continue
            srodek, r = u.rzut(c.os.punkt_na(c.zakres[0])), c.srednica / 2
            strzepy = _strzepy_okregu(v, srodek, r)
            if strzepy:
                for i in strzepy:
                    v.formatGeometricEdge(i, 1, .5, (0., 0., 0.), False)
                luk_kosmetyczny(v, srodek, r, 0., 360., .5)


def _strzepy_okregu(v, srodek, r):
    """Numery krawędzi leżących w obrysie otworu; pusta lista, gdy brzeg jest zwykłym okręgiem albo otworu nie widać."""
    import Part
    wynik, na_brzegu = [], False
    for i, e in _krawedzie(v):
        if isinstance(e.Curve, (Part.Circle, Part.ArcOfCircle)):
            if abs(e.Curve.Radius - r) < ROZNICA_RZUTOW and dist(srodek, (e.Curve.Center.x, e.Curve.Center.y)) < ROZNICA_RZUTOW:
                return []
            continue
        odleglosci = [dist(srodek, (p.x, p.y)) for p in e.discretize(7)]
        if max(odleglosci) < r + ROZNICA_RZUTOW:
            wynik.append(i)
            na_brzegu = na_brzegu or min(odleglosci) > .9 * r
    return wynik if na_brzegu else []


def ukryj_szwy(widoki, ksztalt):
    """Walec w modelu ma szew, czyli krawędź, której na części nie ma. W rzucie TechDraw ją pomija, ale w przekroju
    otworu rysuje grubą linię, często dokładnie na osi."""
    from rt_rozpoznanie_cech import _v
    szwy, prawdziwe = _szwy_i_krawedzie(ksztalt)
    for v in widoki if szwy else ():
        if not v.isDerivedFrom('TechDraw::DrawViewSection'):
            continue
        u, n, o = Uklad(v), tuple(v.SectionNormal), tuple(v.SectionOrigin)

        def rzut(e):
            return tuple(u.rzut(_v(w.Point)) for w in e.Vertexes)
        # Szew leżący w płaszczyźnie cięcia pokrywa się z brzegiem otworu, więc jego linia zostaje.
        w_glebi = [rzut(e) for e in szwy if abs(_dot(tuple(a - b for a, b in zip(_v(e.CenterOfMass), o)), n)) > ROZNICA_RZUTOW]
        inne = [rzut(e) for e in prawdziwe]
        for i, e in list(_krawedzie(v)):
            konce = [(float(w.Point.x), float(w.Point.y)) for w in e.Vertexes]
            if not _prosta(e) or not any(_na_odcinku(konce, q) for q in w_glebi) or any(_na_odcinku(konce, q) for q in inne):
                continue
            v.formatGeometricEdge(i, 1, .5, (0., 0., 0.), False)


def _prosta(e):
    """Po sklejeniu bryły OCCT zapisuje prosty szew jako krzywą, więc patrzymy na długość, a nie na rodzaj krzywej."""
    return len(e.Vertexes) == 2 and abs(e.Length - e.Vertexes[0].Point.distanceToPoint(e.Vertexes[1].Point)) < 1e-4


def _szwy_i_krawedzie(ksztalt):
    """Proste krawędzie bryły: osobno szwy walców i stożków, osobno prawdziwe."""
    przy_krawedzi, szwy, prawdziwe = defaultdict(list), [], []
    for f in ksztalt.Faces:
        for e in f.Edges:
            przy_krawedzi[e.hashCode()].append((e, f))
    for pary in przy_krawedzi.values():
        e, f = pary[0]
        if not _prosta(e):
            continue
        szew = e.isSeam(f) or len(pary) == 2 and _ten_sam_walec(f.Surface, pary[1][1].Surface)
        (szwy if szew else prawdziwe).append(e)
    return szwy, prawdziwe


def _ten_sam_walec(a, b):
    """Otwór złożony z dwóch połówek ma między nimi krawędź tak samo umowną jak szew."""
    import Part
    if not isinstance(a, Part.Cylinder) or not isinstance(b, Part.Cylinder) or abs(a.Radius - b.Radius) > 1e-4:
        return False
    return a.Axis.cross(b.Axis).Length < 1e-6 and (a.Center - b.Center).cross(a.Axis).Length < 1e-4


def _na_odcinku(konce, odcinek):
    return all(_odleglosc_odcinka(p, *odcinek) < ROZNICA_RZUTOW for p in konce)


def zastap_luki(v, srodek, promien):
    from rt_objasnienia_cad import luk_kosmetyczny
    for i, e in list(_krawedzie(v)):
        if not _krzywa_na_luku(e, srodek, promien):
            continue
        v.formatGeometricEdge(i, 1, .5, (0., 0., 0.), False)
        katy = [degrees(atan2(p.y - srodek[1], p.x - srodek[0])) for p in e.discretize(3)]
        # Środkowa próbka mówi, którą stroną biegnie łuk.
        od, do = (katy[0], katy[2]) if (katy[1] - katy[0]) % 360 < (katy[2] - katy[0]) % 360 else (katy[2], katy[0])
        luk_kosmetyczny(v, srodek, promien, od, od + (do - od) % 360, .5)


def _krawedzie(v):
    for i in range(10000):
        try:
            yield i, v.getEdgeByIndex(i)
        except Exception:  # koniec listy krawędzi
            return


def _krzywa_na_luku(e, srodek, r):
    import Part
    if isinstance(e.Curve, (Part.Line, Part.LineSegment, Part.Circle, Part.ArcOfCircle)):
        return False
    return all(abs(hypot(p.x - srodek[0], p.y - srodek[1]) - r) < .05 for p in e.discretize(7))


def wymiary_na_arkuszu(page):
    """Prostokąty napisów i linii wszystkich wymiarów w mm arkusza."""
    from rt_dodatkowe_cad import na_arkusz
    from rt_warsztat import widoki_strony, wymiary_widoku
    wynik = []
    for v in widoki_strony(page):
        x, y = na_arkusz(v, (0, 0))
        wynik += [(a + x, b + x, c + y, d + y) for w in wymiary_widoku(v) for a, b, c, d in _pas(w)]
    return wynik


# ---------------------------------------------------------------- całość

def _w_transakcji(page, nazwa, czynnosc):
    page.Document.openTransaction(tr(nazwa))
    try:
        wynik = czynnosc()
        page.Document.commitTransaction()
    except Exception:
        page.Document.abortTransaction()
        raise
    return wynik


def uporzadkuj(strony, nowe, konieczne):
    """Najpierw dobry układ wokół rzutów, bez oglądania się na ramkę: rysunek można jeszcze przesunąć."""
    uwagi = []
    for page in strony:
        def krok(page=page):
            wynik = usun_zbedne(page, nowe, konieczne)
            ustaw_pasy(page, nowe, na_arkuszu=False)
            return wynik
        uwagi += _w_transakcji(page, 'Porządek wymiarów', krok)
    return uwagi


def dopasuj_do_arkusza(strony, nowe):
    """Po przesunięciu rysunku: poprawki przy ramce i tabliczce, potem kąty, średnice i promienie."""
    from rt_rowki_pochyle_cad import ustaw_katy
    for page in strony:
        def krok(page=page):
            ustaw_pasy(page, nowe)
            ustaw_katy(page, nowe)
            scal_promienie(page, nowe)
            ustaw_srednice(page, nowe)
        _w_transakcji(page, 'Porządek wymiarów', krok)
    return []
