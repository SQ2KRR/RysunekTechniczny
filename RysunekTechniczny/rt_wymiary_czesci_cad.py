"""Wymiary potrzebne wykonawcy, których nie daje ogólny automat: stopnie wałka od czoła,
rowki wpustowe, otwór przecięty rowkiem i długość gwintu. Każdy jest natywnym wymiarem TechDraw.
"""
from dataclasses import dataclass, replace
from math import dist, pi

import FreeCAD as App

from rt_jezyk import tr
from rt_objasnienia_cad import Uklad, _dot

ROWNO = .02           # mm modelu
RODZAJE = ('DistanceX', 'DistanceY')
ODDECHY_PRZEKROJU = (34., 27., 20., 16.)   # mm wokół przekroju: litery śladu i jeden albo dwa pasy wymiarów
BLIZSZA = 'blizsza'


@dataclass(frozen=True)
class Pomiar:
    a: tuple            # punkty modelu
    b: tuple
    opis: str
    scisle: bool = False    # True: dokładnie te punkty; False: dowolny wierzchołek na tym samym poziomie
    strona: str = ''
    patrz: tuple = ()       # pożądany kierunek patrzenia
    w_przekroju: bool = False
    krotnosc: int = 1
    odcinek: tuple = ()     # końce rowka; przekrój opisuje go tylko wtedy, gdy przechodzi między nimi
    z_obu_stron: bool = False   # oś otworu widać z każdej strony i w przekroju, więc patrz wskazuje tylko pierwszeństwo


# ---------------------------------------------------------------- punkty zaczepienia

def wierzcholki(v):
    """Wszystkie wierzchołki rzutu, razem z dodanymi punktami pomocniczymi."""
    wynik = []
    for i in range(10000):
        try:
            p = v.getVertexByIndex(i).Point
        except Exception:  # TechDraw kończy listę wyjątkiem o różnym typie, zależnie od wydania
            return wynik
        wynik.append((f'Vertex{i}', (float(p.x), float(p.y))))
    return wynik


def punkt_pomocniczy(v, p):
    """Punkt na okręgu nie ma wierzchołka, a suwmiarka mierzy właśnie od niego."""
    from rt_proces_cad import gotowy
    from rt_zgodnosc import arkusz_widoku
    v.makeCosmeticVertex(App.Vector(p[0], p[1], 0))
    v.touch()
    v.Document.recompute()
    gotowy(arkusz_widoku(v))


def _dokladny(punkty, p):
    trafienia = [(dist(q, p), n, q) for n, q in punkty if dist(q, p) <= ROWNO]
    return min(trafienia)[1:] if trafienia else None


def _na_poziomie(punkty, p, i, strona):
    """Wierzchołek na poziomie p, najbliższy stronie, po której stanie wymiar."""
    znak = -1 if strona in ('dol', 'lewo') else 1
    trafienia = [(-znak * q[1 - i], n, q) for n, q in punkty if abs(q[i] - p[i]) <= ROWNO]
    return min(trafienia)[1:] if trafienia else None


def dopasuj(v, u, pomiar):
    """(oś, (ref, ref), punkt, punkt) albo None, gdy rzut nie pokazuje pomiaru."""
    a, b = u.rzut(pomiar.a), u.rzut(pomiar.b)
    roznice = [abs(p - q) for p, q in zip(a, b)]
    prawdziwa = dist(pomiar.a, pomiar.b)
    i = 0 if roznice[0] >= roznice[1] else 1
    if abs(roznice[i] - prawdziwa) > ROWNO or roznice[1 - i] > ROWNO:
        return None
    if pomiar.scisle:
        for p in (a, b):
            if _dokladny(wierzcholki(v), p) is None:
                punkt_pomocniczy(v, p)
        punkty = wierzcholki(v)
        trafienia = [_dokladny(punkty, p) for p in (a, b)]
    else:
        punkty = wierzcholki(v)
        trafienia = [_na_poziomie(punkty, p, i, pomiar.strona) for p in (a, b)]
    if None in trafienia:
        return None
    (na, pa), (nb, pb) = trafienia
    return i, (na, nb), pa, pb


def _ocena_rzutu(v, u, pomiar, od_czola, przekroj):
    """Najpierw rzut z widocznym obrysem mierzonego miejsca, potem przekrój, na końcu rzut od tyłu."""
    cel = u.rzut(pomiar.b)
    widac = any(dist(s, cel) < .05 for _, s, _ in okregi_z_nazwami(v)) or _dokladny(wierzcholki(v), cel) is not None
    if od_czola and not przekroj and (widac or _na_krawedzi(u, cel)):
        return 0
    return 1 if przekroj else 2


def _na_krawedzi(u, p):
    """Punkt leży na widocznym odcinku rzutu."""
    for a, b in u.odcinki():
        dl = dist(a, b)
        if dl > ROWNO and abs(dist(a, p) + dist(p, b) - dl) < 1e-3:
            return True
    return False


def _przecina_odcinek(v, odcinek):
    """Przekrój przez pierwszy rowek nie mówi nic o drugim, choć oba dałoby się na nim narysować."""
    if not odcinek:
        return True
    strony = [_dot(tuple(a - b for a, b in zip(p, tuple(v.SectionOrigin))), tuple(v.SectionNormal)) for p in odcinek]
    return strony[0] * strony[1] < 0


def _widoki_dla(widoki, pomiar):
    """Rzuty, w których pomiar ma prawdziwą długość, od najlepszego."""
    from rt_izometria import pomocnicza
    wynik = []
    for nr, v in enumerate(widoki):
        przekroj = v.isDerivedFrom('TechDraw::DrawViewSection')
        if pomocnicza(v) or v.isDerivedFrom('TechDraw::DrawViewDetail') or pomiar.w_przekroju and not przekroj:
            continue
        if pomiar.w_przekroju and not _przecina_odcinek(v, pomiar.odcinek):
            continue
        u = Uklad(v)
        zgodnosc = _dot(u.d, pomiar.patrz) if pomiar.patrz else 0.
        if pomiar.z_obu_stron:
            wynik.append((_ocena_rzutu(v, u, pomiar, abs(zgodnosc) > 1 - 1e-4, przekroj), nr, v, u))
            continue
        if pomiar.patrz and abs(zgodnosc) < 1 - 1e-4:
            continue
        if pomiar.patrz and not przekroj and zgodnosc < 0:
            continue   # rowek jest po drugiej stronie części
        wynik.append((przekroj and not pomiar.w_przekroju, nr, v, u))
    return [(v, u) for _, _, v, u in sorted(wynik, key=lambda w: w[:2])]


# ---------------------------------------------------------------- tworzenie

def _utworz(v, u, rodzaj, refs, a, b, wartosc, opis, ramiona=()):
    from rt_format_wymiaru import format_liczbowy
    from rt_plan_wymiarow import Wymiar
    from rt_warsztat import utworz_wymiary
    from rt_wymiary import obwiednia_z_geometrii, parametry_pisma
    napis, fmt = format_liczbowy(wartosc, rodzaj)
    s = u.s
    w = Wymiar(opis, rodzaj, tuple(x * s for x in a), tuple(x * s for x in b), wartosc,
               parametry_pisma()[0], napis, format_spec=fmt, ramiona=tuple(tuple(x * s for x in p) for p in ramiona))
    x0, x1, y0, y1 = obwiednia_z_geometrii(v)
    srodek = ((a[0] + b[0]) / 2 * s, (a[1] + b[1]) / 2 * s)
    # Ostateczne miejsce wyznaczy porządkowanie wymiarów; teraz liczy się tylko strona rzutu.
    xy = {'DistanceX': (srodek[0], y1 + 10), 'DistanceY': (x1 + 10, srodek[1])}.get(rodzaj, (x1 + 10, y1 + 6))
    return utworz_wymiary(v, [(w, tuple(refs), f'{opis}: {napis}')], {opis: xy})


def blizsza_strona(v, rodzaj, a, b):
    """Linie pomocnicze mają iść od rowka na zewnątrz, a nie przez cały otwór."""
    from rt_wymiary import obwiednia_z_geometrii
    i, s = (1, float(v.getScale())) if rodzaj == 'DistanceX' else (0, float(v.getScale()))
    obrys = obwiednia_z_geometrii(v)[2 * i:2 * i + 2]
    dalej = (a[i] + b[i]) * s >= sum(obrys)
    return (('lewo', 'prawo'), ('dol', 'gora'))[i][dalej]


def ustaw_po_stronie(v, d, strona):
    from rt_wymiary import obwiednia_z_geometrii, postaw
    x0, x1, y0, y1 = obwiednia_z_geometrii(v)
    x, y = float(d.X), float(d.Y)
    miejsca = {'gora': (x, y1 + 10), 'dol': (x, y0 - 10), 'prawo': (x1 + 10, y), 'lewo': (x0 - 10, y)}
    if strona in miejsca:
        postaw(d, miejsca[strona])


def dodaj(widoki, pomiary, klucze):
    """(nowe wymiary, uwagi). Pomiar, który już jest na arkuszu, nie powtarza się."""
    from rt_wymiary_szkicu_cad import _klucz_pomiaru
    nowe, uwagi = [], []
    for p in pomiary:
        for v, u in _widoki_dla(widoki, p):
            trafienie = dopasuj(v, u, p)
            if trafienie is None:
                continue
            i, refs, a, b = trafienie
            klucz = _klucz_pomiaru(u, RODZAJE[i], a, b)
            if not klucze.jest(*klucz):
                wymiar, = _utworz(v, u, RODZAJE[i], refs, a, b, abs(a[i] - b[i]), p.opis)
                if p.krotnosc > 1:
                    wymiar.FormatSpec = f'{p.krotnosc}×{wymiar.FormatSpec}'
                ustaw_po_stronie(v, wymiar, blizsza_strona(v, RODZAJE[i], a, b) if p.strona == BLIZSZA else p.strona)
                klucze.dodaj(*klucz)
                nowe.append(wymiar.Name)
            break
        else:
            uwagi.append(f'{p.opis}: brak rzutu, na którym widać ten wymiar. Dodaj go ręcznie.')
    return nowe, uwagi


# ---------------------------------------------------------------- co zwymiarować

def _na_osi(os, c):
    return tuple(sorted(os.rzut(c.os.punkt_na(t)) for t in c.zakres))


def rowki_klinowe(cechy):
    """Rowki pod pasek na części toczonej, położenia liczone wzdłuż jej osi."""
    from rt_rowki_pochyle import rowki_toczone
    czopy = [c for c in cechy if c.rodzaj == 'czop']
    stozki = []
    for c in cechy:
        if czopy and c.rodzaj == 'stozek' and c.os is not None and c.dane.get('promienie'):
            konce = sorted(zip((czopy[0].os.rzut(c.os.punkt_na(t)) for t in c.zakres), c.dane['promienie']))
            stozki.append((konce[0][0], konce[1][0], konce[0][1], konce[1][1]))
    return rowki_toczone(stozki, [c.srednica / 2 for c in czopy])


def stopnie_walka(cechy):
    from rt_dlugosci_walka import Stopien, polacz, rowki_poprzeczne, z_fazami
    czopy = [c for c in cechy if c.rodzaj == 'czop']
    if not czopy:
        return None, [], []
    os = czopy[0].os
    klinowe = rowki_klinowe(cechy)

    def na_osi(c):
        return _na_osi(os, c)

    def poza_klinem(c):
        od, do = na_osi(c)
        return not klinowe or od < klinowe[0].od - ROWNO or do > klinowe[-1].do + ROWNO
    czopy = [c for c in czopy if poza_klinem(c)]
    fazy = [c for c in cechy if c.rodzaj == 'faza' and c.os is not None]
    stozki = [c for c in cechy if c.rodzaj == 'stozek' and c.os is not None and c.dane.get('promienie') and poza_klinem(c)]
    stopnie = z_fazami([(*na_osi(c), c.srednica / 2) for c in czopy], [(*na_osi(c), c.srednica / 2) for c in fazy])
    # Stożek jest osobnym stopniem o promieniu między czopami, których dotyka.
    stopnie += [Stopien(*na_osi(c), sum(c.dane['promienie']) / 2) for c in stozki]
    stopnie += [Stopien(r.od, r.do, r.promien_dna, klinowy=True) for r in klinowe]
    glowne, rowki = rowki_poprzeczne(sorted(stopnie, key=lambda s: s.od))
    return os, polacz(glowne), rowki


def ciagly_profil(ksztalt, os, stopnie):
    """Czop, stożek i kula nie tworzą razem prostego łańcucha stopni; tam zostaje ogólny automat."""
    from rt_rozpoznanie_cech import _v
    t = [os.rzut(_v(v.Point)) for v in ksztalt.Vertexes]
    calosc = abs(min(t) - stopnie[0].od) < ROWNO and abs(max(t) - stopnie[-1].do) < ROWNO
    return calosc and all(abs(a.do - b.od) < ROWNO for a, b in zip(stopnie, stopnie[1:]))


def pomiary_stopni(os, stopnie, rowki):
    from rt_dlugosci_walka import do_podania
    wynik = [Pomiar(os.punkt_na(a), os.punkt_na(b), 'Długość stopnia', strona='dol') for a, b in do_podania(stopnie)]
    for r in rowki:
        czop = next(s for s in stopnie if s.od <= r.od and r.do <= s.do)
        # Rowek pod pierścień ustala ścianka, o którą pierścień się opiera, a klinowy leży symetrycznie: liczy się bliższy brzeg.
        pary = ((r.od, czop.od), (r.do, czop.do)) if r.klinowy else ((r.od, czop.do), (r.do, czop.od))
        dalszy, brzeg = min(pary, key=lambda p: abs(p[0] - p[1]))
        wynik += [Pomiar(os.punkt_na(r.od), os.punkt_na(r.do), 'Szerokość rowka', strona='gora'),
                  Pomiar(os.punkt_na(dalszy), os.punkt_na(brzeg), 'Położenie rowka', strona='dol')]
    return wynik


def pomiary_szesciokata(cechy):
    """Rozstaw boków, czyli rozmiar klucza. Szukamy osi modelu prostopadłej do boków, bo tylko wtedy wymiar nie jest skośny."""
    from rt_komplet_wymiarow_cad import OSIE
    wynik = []
    for c in cechy:
        if not c.dane.get('szesciokat'):
            continue
        srodek, pol = c.os.punkt_na(sum(c.zakres) / 2), c.dane['d_min'] / 2
        boki = [n for n in c.dane['normalne'] if any(abs(abs(_dot(n, a)) - 1) < 1e-6 for a in OSIE)]
        if boki:
            konce = [tuple(p + z * pol * n for p, n in zip(srodek, boki[0])) for z in (-1, 1)]
            wynik.append(Pomiar(*konce, 'Rozmiar klucza', strona=BLIZSZA, patrz=c.os.kierunek, z_obu_stron=True))
    return wynik


def pomiary_rowka(r, ksztalt, odsadzenia=()):
    """Szerokość i głębokość w przekroju, długość i położenie w rzucie od strony rowka."""
    from rt_rozpoznanie_cech import _v
    od, do = r.zakres
    srodek = (od + do) / 2
    pol, konce = r.szerokosc / 2, () if r.w_piascie else (r.punkt(od, 0), r.punkt(do, 0))
    glebokosc = Pomiar(r.punkt(srodek, r.dno), r.punkt(srodek, -r.srednica / 2), 'Głębokość rowka', scisle=True,
                       strona='prawo', w_przekroju=not r.w_piascie, odcinek=konce)
    szerokosc = Pomiar(r.punkt(srodek, r.dno, -pol), r.punkt(srodek, r.dno, pol), 'Szerokość rowka', scisle=True,
                       strona=BLIZSZA, w_przekroju=not r.w_piascie, odcinek=konce)
    if r.w_piascie:
        # Szerokość rowka w piaście czyta się od czoła, gdzie widać jego kształt.
        return [replace(p, patrz=r.os.kierunek, z_obu_stron=True) for p in (szerokosc, glebokosc)]
    czola = [r.os.rzut(_v(v.Point)) for v in ksztalt.Vertexes]
    # Odsadzenie przy rowku jest lepszą bazą niż daleki koniec wałka: od niego ustawia się frez i piastę.
    brzegi = [*odsadzenia, min(czola), max(czola)]
    przed, za = max(t for t in brzegi if t <= od + ROWNO), min(t for t in brzegi if t >= do - ROWNO)
    baza = min((przed, za), key=lambda t: min(abs(t - od), abs(t - do)))
    blizszy = min(r.zakres, key=lambda t: abs(t - baza))
    wynik = [szerokosc, glebokosc,
             Pomiar(r.punkt(od, 0), r.punkt(do, 0), 'Długość rowka', scisle=True, strona='gora', patrz=r.normalna)]
    if abs(blizszy - baza) > ROWNO:
        wynik.append(Pomiar(r.punkt(baza, 0), r.punkt(blizszy, 0), 'Położenie rowka', scisle=True, strona='gora', patrz=r.normalna))
    return wynik


def _ma_srednice(widoki, d):
    """Średnica podana na okręgu albo między tworzącymi; sama wartość 25 mm to jeszcze nie Ø25."""
    from rt_warsztat import wymiary_widoku
    return any(abs(abs(float(w.getRawValue())) - d) < 1e-3 and 'Ø' in str(w.FormatSpec)
               or str(w.Type) == 'Diameter' and abs(float(w.getRawValue()) - d) < 1e-3
               for v in widoki for w in wymiary_widoku(v))


def _srednica_na_kole(v, u, c):
    from rt_objasnienia_cad import widoczny_okrag
    srodek = widoczny_okrag(u, c.os.punkt_na(max(c.zakres, key=lambda t: u.glebia(c.os.punkt_na(t)))), c.srednica / 2)
    krawedz = _krawedz_okregu(v, srodek, c.srednica / 2) if srodek else None
    if not krawedz:
        return None
    return _utworz(v, u, 'Diameter', (krawedz,), srodek, (srodek[0] + c.srednica / 2, srodek[1]), c.srednica, 'Średnica otworu')[0]


def _srednica_w_przekroju(v, u, c):
    for t in c.zakres:
        for srednica, pomiar in pomiary_srednic(c.os, [c], u, t):
            trafienie = dopasuj(v, u, pomiar)
            if trafienie is not None:
                return _srednica_liniowa(v, u, trafienie, srednica, 'Średnica otworu')
    return None


def _srednica_liniowa(v, u, trafienie, srednica, opis):
    i, refs, a, b = trafienie
    d, = _utworz(v, u, RODZAJE[i], refs, a, b, srednica, opis)
    d.FormatSpec = 'Ø' + str(d.FormatSpec)
    return d


def srednice_otworow(widoki, cechy):
    """Otwory, które ogólny automat pominął: przecięte rowkiem, stopniowane, w osi części."""
    from rt_izometria import pomocnicza
    nowe = []
    for c in cechy:
        pelny = c.dane.get('kat', 0) >= 2 * pi - 1e-6
        if c.rodzaj != 'otwor' or not (pelny or c.dane.get('osiowy')) or _ma_srednice(widoki, c.srednica):
            continue
        rzuty = [(v, Uklad(v), v.isDerivedFrom('TechDraw::DrawViewSection')) for v in widoki if not pomocnicza(v)]
        for v, u, przekroj in sorted(rzuty, key=lambda x: not x[2]):
            wzdluz = abs(_dot(u.d, c.os.kierunek))
            d = None
            if przekroj and pelny and wzdluz < 1e-4:
                d = _srednica_w_przekroju(v, u, c)
            elif not przekroj and abs(wzdluz - 1) <= 1e-4:
                d = _srednica_na_kole(v, u, c)
            if d is not None:
                nowe.append(d.Name)
                break
    return nowe


def pomiary_srednic(os, walce, u, t=None):
    """Średnice między tworzącymi na rzucie wzdłużnym; t to miejsce wzdłuż osi walca, zwykle jego koniec."""
    w_bok = next((a for a in (u.x, u.y) if abs(_dot(a, os.kierunek)) < 1e-4), None)
    if w_bok is None:
        return   # oś leży na rysunku ukośnie, a wymiar poziomy lub pionowy nie byłby średnicą
    for c in walce:
        s = os.punkt_na(os.rzut(c.os.punkt_na(max(c.zakres) if t is None else t)))
        yield c.srednica, Pomiar(*(tuple(p + z * c.srednica / 2 * k for p, k in zip(s, w_bok)) for z in (-1, 1)), 'Średnica czopu')


def brakujace_srednice(widoki, os, cechy):
    """Ogólny automat pomija średnicę, gdy nie znajdzie dla niej miejsca; miejsce wyznaczy porządkowanie."""
    from rt_izometria import pomocnicza
    brak = {round(c.srednica, 4): c for c in cechy if c.rodzaj == 'czop' and not _ma_srednice(widoki, c.srednica)}
    v = next((v for v in widoki if not pomocnicza(v) and not v.isDerivedFrom('TechDraw::DrawViewSection')
              and abs(_dot(Uklad(v).d, os.kierunek)) < 1e-4), None)
    if not brak or v is None:
        return []
    u, nowe = Uklad(v), []
    for srednica, pomiar in pomiary_srednic(os, brak.values(), u):
        trafienie = dopasuj(v, u, pomiar)
        if trafienie is None:
            continue
        nowe.append(_srednica_liniowa(v, u, trafienie, srednica, 'Średnica czopu').Name)
    return nowe


def scal_srednice(page, widoki, r, nowe):
    """Jednakowe słupki i otwory o równoległych osiach opisuje jeden wymiar z krotnością: „4×Ø8”."""
    from collections import Counter
    from rt_warsztat import wymiary_widoku
    osie = Counter(round(2 * w['r'], 3) for w in r.walce() if w['kat'] > 2 * pi - 1e-3)
    podane = [(v, d) for v in widoki for d in wymiary_widoku(v) if d.Name in nowe and str(d.FormatSpec).startswith('Ø')]
    for srednica, ile in osie.items():
        rowne = [(v, d) for v, d in podane if abs(abs(float(d.getRawValue())) - srednica) < 1e-3]
        if ile < 2 or len(rowne) < 2:
            continue
        # Tylko gdy jeden rzut pokazuje wszystkie okręgi; współosiowe czopy mają każdy swój wymiar.
        glowny = next((d for v, d in rowne if str(d.Type) == 'Diameter' and _ile_okregow(v, srednica / 2) == ile), None)
        if glowny is None:
            continue
        glowny.FormatSpec = f'{ile}×{glowny.FormatSpec}'
        usun(page, [d.Name for _, d in rowne if d is not glowny])


def _ile_okregow(v, r):
    srodki = []
    for _, s, q in okregi_z_nazwami(v):
        if abs(q - r) < ROWNO and all(dist(s, t) > .05 for t in srodki):
            srodki.append(s)
    return len(srodki)


def powtorzone_srednice(widoki, stopnie, nowe):
    """Dwa kołnierze rozdzielone samym rowkiem mają jedną średnicę: drugi taki sam wymiar jest powtórzeniem."""
    from collections import Counter
    from rt_warsztat import wymiary_widoku
    ile = Counter(round(2 * s.promien, 2) for s in stopnie)
    wynik = []
    for v in widoki:
        podane = Counter()
        for d in wymiary_widoku(v):
            if d.Name not in nowe or not str(d.FormatSpec).startswith('Ø') or str(d.Type) not in RODZAJE:
                continue
            srednica = round(abs(float(d.getRawValue())), 2)
            podane[srednica] += 1
            if ile[srednica] and podane[srednica] > ile[srednica]:
                wynik.append(d.Name)
    return wynik


def gabaryty_w_poprzek(widoki, os, srednica, nowe):
    """Wymiary całkowite powtarzające średnicę zewnętrzną."""
    from rt_warsztat import wymiary_widoku
    from rt_wymiary_szkicu_cad import klucz_wymiaru
    wynik = []
    for v in widoki:
        for d in wymiary_widoku(v):
            if d.Name not in nowe or not getattr(d, 'RTGabaryt', '') or abs(float(d.getRawValue()) - srednica) > 1e-3:
                continue
            klucz = klucz_wymiaru(v, Uklad(v), d)
            if klucz is not None and abs(_dot(klucz[0], os.kierunek)) < 1e-4:
                wynik.append(d.Name)
    return wynik


def okregi_z_nazwami(v):
    """[(nazwa krawędzi, środek, promień)] w mm modelu."""
    import Part
    wynik = []
    for i in range(10000):
        try:
            e = v.getEdgeByIndex(i)
        except Exception:  # jak przy wierzchołkach: koniec listy to wyjątek
            return wynik
        if isinstance(e.Curve, (Part.Circle, Part.ArcOfCircle)):
            s = e.Curve.Center
            wynik.append((f'Edge{i}', (float(s.x), float(s.y)), float(e.Curve.Radius)))
    return wynik


def _krawedz_okregu(v, srodek, r):
    return next((n for n, s, q in okregi_z_nazwami(v) if dist(s, srodek) < .05 and abs(q - r) < ROWNO), None)


def pomiar_gwintu(g, ksztalt):
    from rt_rozpoznanie_cech import _v
    od, do = g.zakres
    czola = [g.os.rzut(_v(v.Point)) for v in ksztalt.Vertexes]
    strona = 'gora'
    wynik = [Pomiar(g.os.punkt_na(od), g.os.punkt_na(do), 'Długość gwintu', scisle=True, strona=strona)]
    if min(abs(t - c) for t in g.zakres for c in czola) > ROWNO:
        baza = min(czola, key=lambda c: min(abs(c - od), abs(c - do)))
        blizszy = min(g.zakres, key=lambda t: abs(t - baza))
        wynik.append(Pomiar(g.os.punkt_na(baza), g.os.punkt_na(blizszy), 'Położenie gwintu', scisle=True, strona=strona))
    return wynik


# ---------------------------------------------------------------- przekrój przez rowek

def przekroje_rowkow(page, zrodlo):
    """Przekrój poprzeczny wałka i wzdłużny piasty, zanim automat zacznie wymiarować."""
    from rt_bryla import ksztalt_globalny
    from rt_rozpoznanie_cech import rozpoznaj
    from rt_rowki import rowki
    ksztalt = ksztalt_globalny(zrodlo)
    uwagi, zrobione = [], set()
    for r in rowki(ksztalt, rozpoznaj(zrodlo)):
        klucz = r.w_piascie, round(sum(r.zakres), 2)
        if klucz in zrobione:
            continue   # kilka rowków na jednym odcinku widać w jednym przekroju
        zrobione.add(klucz)
        front = next(g.Anchor for g in page.Views if g.TypeId == 'TechDraw::DrawProjGroup')
        if r.w_piascie and _przeciecie_osiowe(page, r):
            continue
        try:
            uwagi.append(_przekroj(page, front, zrodlo, ksztalt, r))
        except (ValueError, RuntimeError) as e:
            uwagi.append(f'Przekrój przez rowek pominięty: {e}')
    return uwagi


def _przeciecie_osiowe(page, r):
    return any(v.isDerivedFrom('TechDraw::DrawViewSection') and abs(_dot(tuple(v.SectionNormal), r.os.kierunek)) < 1e-4
               for v in page.Views)


def _baza_przekroju(page, normalna):
    """Rzut, na którym płaszczyzna cięcia jest linią."""
    from rt_warsztat import widoki_strony
    from rt_izometria import pomocnicza
    for v in widoki_strony(page):
        if not pomocnicza(v) and not v.isDerivedFrom('TechDraw::DrawViewSection') and abs(_dot(Uklad(v).d, normalna)) < 1e-4:
            return v
    raise ValueError('żaden rzut nie pokazuje płaszczyzny cięcia.')


def _strona_przekroju(r, ksztalt):
    """Patrzymy ku cieńszemu końcowi: grubszy kołnierz zasłaniałby tło przekroju."""
    from rt_rozpoznanie_cech import _v
    srodek = sum(r.zakres) / 2
    punkty = [(r.os.rzut(_v(v.Point)), r.os.odleglosc(_v(v.Point))) for v in ksztalt.Vertexes]
    przed = max((p for t, p in punkty if t < srodek), default=0)
    za = max((p for t, p in punkty if t > srodek), default=0)
    return tuple(a * (1 if przed <= za else -1) for a in r.os.kierunek)


def _miejsce_przekroju(page, v, szer, wys, slad):
    """Jak najbliżej śladu, żeby czytelnik nie szukał przekroju po całym arkuszu, ale z miejscem na litery i wymiary między rzutami."""
    from rt_dodatkowe_cad import czekaj_na_arkusz
    from rt_dodatkowe_widoki import miejsce
    from rt_wiecej_miejsca_cad import na_wiekszy
    for gotowy_arkusz in (lambda: True, lambda: na_wiekszy(page)):
        if not gotowy_arkusz():
            return None
        granice, zajete = czekaj_na_arkusz(v)
        for oddech in ODDECHY_PRZEKROJU:
            xy = miejsce(granice, zajete, szer + 2 * oddech, wys + 2 * oddech, slad)
            if xy is not None:
                return xy
    return None


def _przekroj(page, front, zrodlo, ksztalt, r):
    from rt_bryla import obwiednia_rzutu
    from rt_dodatkowe_cad import na_arkusz
    from rt_kontrola_rzutow_cad import dopasuj_przekroj
    from rt_polecenia import sekcja
    from rt_proces_cad import gotowy
    from rt_szczegoly_model import symbol
    # Normalna przekroju wskazuje obserwatora, czyli stronę, której nie rysujemy.
    normalna = r.bok if r.w_piascie else _strona_przekroju(r, ksztalt)
    poziom = r.os.kierunek if r.w_piascie else r.bok
    v = _baza_przekroju(page, normalna)
    u = Uklad(v)
    s = u.s
    n, x = App.Vector(*normalna), App.Vector(*poziom)
    if not r.w_piascie and n.cross(x).dot(App.Vector(*r.normalna)) < 0:
        x = -x         # rowek u góry przekroju
    (w, h, _), _ = obwiednia_rzutu([ksztalt], n, x)
    xy = _miejsce_przekroju(page, v, w * s, h * s, tuple(a * s for a in u.rzut(r.punkt(sum(r.zakres) / 2, 0))))
    if xy is None:
        raise ValueError('brak wolnego miejsca na arkuszu.')
    doc = page.Document
    nazwa = symbol([str(getattr(q, 'SectionSymbol', '')) for q in page.Views] + [str(getattr(q, 'Reference', '')) for q in page.Views])
    doc.openTransaction(tr('Przekrój przez rowek'))
    try:
        d = sekcja(doc, page, v, [zrodlo], n, x, App.Vector(*r.punkt(sum(r.zakres) / 2, 0)), nazwa, *na_arkusz(v, xy), s)
        gotowy(page)
        dopasuj_przekroj(d, transakcja=False)
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return f'Przekrój {nazwa}–{nazwa} przez rowek wpustowy.'


# ---------------------------------------------------------------- całość

def usun(page, nazwy):
    for n in nazwy:
        d = page.Document.getObject(n)
        page.removeView(d)
        page.Document.removeObject(n)


def _dlugosci_od_faz(widoki, os, stopnie, cechy, nowe):
    """Automatyczne wymiary między brzegami faz i czopów; zastąpią je długości stopni od czoła."""
    from rt_warsztat import wymiary_widoku
    from rt_wymiary_szkicu_cad import klucz_wymiaru
    brzegi = [os.rzut(c.os.punkt_na(t)) for c in cechy if c.rodzaj in ('czop', 'faza') and c.os is not None for t in c.zakres]
    wynik = []
    for v in widoki:
        if v.isDerivedFrom('TechDraw::DrawViewSection'):
            continue   # w przekroju te same położenia mogą opisywać głębokość otworu
        u = Uklad(v)
        for d in wymiary_widoku(v):
            klucz = klucz_wymiaru(v, u, d) if d.Name in nowe else None
            if klucz is None or abs(abs(_dot(klucz[0], os.kierunek)) - 1) > 1e-4:
                continue
            konce = [os.rzut(tuple(k * a for a in klucz[0])) for k in klucz[1:]]
            if all(any(abs(k - b) < .1 for b in brzegi) for k in konce):
                wynik.append(d.Name)
    return wynik


def _od_brzegu_fazy(widoki, ksztalt, os, cechy, nowe):
    """Wymiary do krawędzi między czopem a fazą. Warsztat mierzy od płaszczyzny, a fazę opisuje odnośnik."""
    from rt_gwint_zewnetrzny import plaszczyzny_osiowe
    from rt_warsztat import wymiary_widoku
    from rt_wymiary_szkicu_cad import klucz_wymiaru
    plaszczyzny = plaszczyzny_osiowe(ksztalt, os)
    brzegi = [os.rzut(c.os.punkt_na(t)) for c in cechy if c.rodzaj == 'faza' and c.os is not None and c.zakres for t in c.zakres]
    brzegi = [b for b in brzegi if all(abs(b - p) > .02 for p in plaszczyzny)]
    wynik = []
    for v in widoki if brzegi else ():
        u = Uklad(v)
        for d in wymiary_widoku(v):
            klucz = klucz_wymiaru(v, u, d) if d.Name in nowe and 'Ø' not in str(d.FormatSpec) else None
            if klucz is None or abs(abs(_dot(klucz[0], os.kierunek)) - 1) > 1e-4:
                continue
            konce = [os.rzut(tuple(k * a for a in klucz[0])) for k in klucz[1:]]
            if any(abs(k - b) < .02 for k in konce for b in brzegi):
                wynik.append(d.Name)
    return wynik


def katy_rowkow(widoki, ksztalt, os, cechy):
    """Kąt jednego z jednakowych rowków wystarcza; pozostałe mają tę samą szerokość i dno."""
    from rt_rowki_pochyle_cad import dodaj_kat, rowki_frezowane
    nazwy, opisane = [], set()
    for k in rowki_klinowe(cechy)[:1]:
        # Długości wałka stoją przy rzucie głównym; na przekroju nad rowkiem jest wolne miejsce.
        for v in sorted(widoki, key=lambda v: not v.isDerivedFrom('TechDraw::DrawViewSection')):
            r = k.przekroj(os, _w_gore(v, os)) if _w_gore(v, os) else None
            nazwa = r and dodaj_kat([v], r, 'Kąt rowka')
            if nazwa:
                nazwy.append(nazwa)
                break
    for r, _ in rowki_frezowane(ksztalt):
        klucz = round(r.szerokosc, 3), round(r.kat, 3)
        if klucz not in opisane:
            opisane.add(klucz)
            nazwy.append(dodaj_kat(widoki, r, 'Kąt rowka'))
    return [n for n in nazwy if n]


def _w_gore(v, os):
    """Kierunek od osi ku górze rzutu; None, gdy rzut patrzy wzdłuż osi albo ukośnie."""
    from rt_izometria import pomocnicza
    if pomocnicza(v):
        return None
    u = Uklad(v)
    return next((a for a in (u.y, u.x) if abs(_dot(a, os.kierunek)) < 1e-4), None) if abs(_dot(u.d, os.kierunek)) < 1e-4 else None


def uzupelnij(page, widoki, zrodlo, r, nowe):
    """Zwraca (nazwy wymiarów koniecznych, uwagi raportu)."""
    from rt_bryla import ksztalt_globalny
    from rt_gwint_zewnetrzny import gwint_obiektu
    from rt_komplet_wymiarow_cad import po_narozach, promienie_koncow, uzupelnij_komplet, zbedne_przy_lukach
    from rt_rowki import rowki
    from rt_wymiary_szkicu_cad import klucze_arkusza
    ksztalt = ksztalt_globalny(zrodlo)
    pomiary = []
    os, stopnie, rowki_pierscieni = stopnie_walka(r.cechy)
    ciagly = bool(stopnie) and ciagly_profil(ksztalt, os, stopnie)
    if ciagly:
        pomiary += pomiary_stopni(os, stopnie, rowki_pierscieni)
        zastapione = _dlugosci_od_faz(widoki, os, stopnie, r.cechy, nowe)
    else:
        zastapione = []
    if os is not None:
        zastapione += [n for n in _od_brzegu_fazy(widoki, ksztalt, os, r.cechy, nowe) if n not in zastapione]
    usun(page, zastapione)
    wpusty = rowki(ksztalt, r)
    for rowek in wpusty:
        pomiary += pomiary_rowka(rowek, ksztalt, [rowek.os.rzut(os.punkt_na(t)) for s in stopnie for t in (s.od, s.do)] if ciagly else ())
    gwint = gwint_obiektu(zrodlo)
    if gwint is not None:
        pomiary += pomiar_gwintu(gwint, ksztalt)
    pomiary += pomiary_szesciokata(r.cechy)
    page.Document.recompute()
    dodane, uwagi = dodaj(widoki, pomiary, klucze_arkusza(page))
    usun(page, [*zbedne_przy_lukach(widoki, ksztalt, r, nowe), *po_narozach(widoki, ksztalt, r, nowe)])
    dodane += promienie_koncow(widoki, ksztalt, r)
    page.Document.recompute()
    komplet, braki = uzupelnij_komplet(widoki, ksztalt, r, wpusty, klucze_arkusza(page))
    dodane += komplet
    uwagi += braki
    dodane += katy_rowkow(widoki, ksztalt, os, r.cechy)
    dodane += srednice_otworow(widoki, r.cechy)
    if stopnie:
        dodane += brakujace_srednice(widoki, os, r.cechy)
        if ciagly:
            usun(page, powtorzone_srednice(widoki, stopnie, nowe))
        najwieksza = max(s.promien for s in stopnie) * 2
        if _ma_srednice(widoki, najwieksza):
            usun(page, gabaryty_w_poprzek(widoki, os, najwieksza, nowe))
    istniejace = {o.Name for o in page.Views}
    scal_srednice(page, widoki, r, {*nowe, *dodane} & istniejace)
    return [n for n in dodane if page.Document.getObject(n) is not None], uwagi
