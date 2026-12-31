"""Głębokości wnęk o dowolnym obrysie na przekroju albo rzucie bocznym.

rt_kieszenie potwierdza tylko prostokątne kieszenie o ostrych brzegach.
Zaokrąglone naroże, sfazowany wlot albo otwór przecinający dno zostawiały
kieszeń bez głębokości. Tutaj wystarczą: płaskie dno z wolną drogą do wlotu,
wznosząca się przy nim ściana i płaska powierzchnia, od której wnękę wykonano.
"""
from collections import defaultdict
from dataclasses import dataclass, replace

from rt_objasnienia_cad import Uklad, _dot
from rt_promien_cad import Promienie
from rt_wyciagniecie import _normalna, _v, dna_wnek

TOL = 1e-5
TOL_RZUTU = .01
LIMIT = 8


@dataclass(frozen=True)
class Glebokosc:
    normalna: tuple     # od dna do wlotu
    dno: float          # poziomy wzdłuż normalnej
    wlot: float
    punkty: tuple       # wierzchołki dna w układzie modelu
    pod_dnem: float = 0.     # ile części jest za dnem sięgającym krawędzi części; 0 dla zamkniętej wnęki

    @property
    def wartosc(self):
        return self.wlot - self.dno


def _prostopadle(a, b):
    return abs(_dot(a, b)) <= TOL


def _kierunek_sciany(sasiad, n, dno):
    """Normalna wznoszącej się ściany wnęki albo None. Uznajemy też zaokrąglenie prostego brzegu dna.

    Walec równoległy do normalnej to otwór lub odsadzenie części toczonej;
    ich długości wymiaruje analiza otworów i stopni.
    """
    import Part
    s = sasiad.Surface
    if isinstance(s, Part.Plane):
        pasuje = _prostopadle(_normalna(sasiad), n)
    elif isinstance(s, Part.Cylinder):
        pasuje = _prostopadle(_v(s.Axis), n)
    else:
        return None
    if not pasuje or max(_dot(_v(v.Point), n) for v in sasiad.Vertexes) <= dno + TOL:
        return None
    return tuple(round(a, 5) + 0. for a in _normalna(sasiad))


def _sasiedztwo(ksztalt):
    """{krawędź: ściany}. Liczone raz, bo przeglądanie wszystkich krawędzi dla każdego dna trwało minuty."""
    wynik = defaultdict(list)
    for f in ksztalt.Faces:
        for e in f.Edges:
            wynik[e.hashCode()].append(f)
    return wynik


def _kierunki_scian(sasiedztwo, dno_sciana, n, poziom):
    sasiedzi = (f for e in dno_sciana.Edges for f in sasiedztwo[e.hashCode()] if not f.isSame(dno_sciana))
    return {_kierunek_sciany(f, n, poziom) for f in sasiedzi} - {None}


def _siega_brzegu(g, wierzcholki):
    """Podstawa kątownika i dno kanału kończą się na krawędzi części, a dno kieszeni nie."""
    osie = [i for i in range(3) if abs(g.normalna[i]) < TOL]
    return any(abs(p[i] - skraj(q[i] for q in wierzcholki)) < TOL for p in g.punkty for i in osie for skraj in (min, max))


def _bez_nadlewow(grupy, stopnie):
    """Pojedynczy stopień zostaje; para przeciwległych to boki nadlewu lub żebra, nie głębokości."""
    przeciwny = {k: tuple(-a + 0. for a in k[:3]) for k in stopnie}
    kierunki = {k[:3] for k in stopnie}
    return [g for k, g in grupy.items() if k not in stopnie or przeciwny[k] not in kierunki]


def _punkt_wewnatrz(sciana):
    """Środek największego trójkąta siatki; środek ciężkości dna z wyspą leżałby poza nim."""
    punkty, trojkaty = sciana.tessellate(.1)
    a, b, c = max(([punkty[i] for i in t] for t in trojkaty), key=lambda t: (t[1] - t[0]).cross(t[2] - t[0]).Length)
    return (a + b + c) / 3


def _odkryte(promienie, sciana, n, wysokosc):
    """Czy od dna do wlotu nie ma materiału. Boczna ściana kieszeni patrzy na
    przeciwległą, więc jej odległość od obrysu nie jest głębokością."""
    return promienie.wolna(_punkt_wewnatrz(sciana), n, wysokosc * .001, wysokosc * .999)


def glebokosci(ksztalt):
    """Potwierdzone głębokości, po jednej na poziom i kierunek."""
    import Part
    if len(ksztalt.Solids) != 1:
        return []   # w zespole najwyższa ściana należy zwykle do innej części niż dno
    sasiedztwo, promienie = _sasiedztwo(ksztalt), Promienie(ksztalt)
    plaskie = [(f, _normalna(f)) for f in ksztalt.Faces if isinstance(f.Surface, Part.Plane)]
    naroza = {}
    for f, m in plaskie:
        naroza.setdefault(tuple(_v(v.Point) for v in f.Vertexes), []).append((f, m))
    wierzcholki = [_v(v.Point) for v in ksztalt.Vertexes]
    grupy, stopnie = {}, set()
    for n, punkty in dna_wnek(ksztalt):
        poziom = _dot(punkty[0], n)
        wlot = max(_dot(p, n) for p in wierzcholki)
        if not any(_dot(m, n) > 1 - TOL and abs(_dot(p[0], n) - wlot) <= TOL for p, s in naroza.items() for _, m in s):
            continue  # rowek na walcu nie ma płaskiej bazy głębokości
        sciana = next(f for f, m in naroza[punkty] if _dot(m, n) > 1 - TOL)
        sciany = _kierunki_scian(sasiedztwo, sciana, n, poziom)
        if not sciany or not _odkryte(promienie, sciana, n, wlot - poziom):
            continue
        klucz = tuple(round(a, 5) + 0. for a in (*n, poziom))
        stare = grupy.get(klucz)
        if len(sciany) > 1:
            stopnie.discard(klucz)
        elif stare is None:
            stopnie.add(klucz)
        grupy[klucz] = Glebokosc(n, poziom, wlot, punkty + (stare.punkty if stare else ()))
    for klucz, g in grupy.items():
        if _siega_brzegu(g, wierzcholki):
            grupy[klucz] = replace(g, pod_dnem=g.dno - min(_dot(p, g.normalna) for p in wierzcholki))
    return sorted(_bez_nadlewow(grupy, stopnie), key=lambda g: (g.normalna, g.wartosc))


def _bez_grubosci(ksztalt, lista):
    """Podstawę kątownika i żebro opisuje ich grubość, a nie odległość od drugiego końca części; doda ją komplet wymiarów."""
    from rt_komplet_wymiarow_cad import boki_zeber
    zebra = boki_zeber(ksztalt)

    def bok_zebra(g):
        i = max(range(3), key=lambda k: abs(g.normalna[k]))
        return (i, round(g.dno * g.normalna[i], 2)) in zebra
    return [g for g in lista if not 0 < g.pod_dnem < g.wartosc - TOL_RZUTU and not bok_zebra(g)]


def _przekroj(v):
    return v.isDerivedFrom('TechDraw::DrawViewSection')


def _os_pomiaru(u, n):
    """0, gdy głębokość biegnie w rzucie poziomo, 1 — pionowo, None — w głąb rysunku."""
    for i, os in enumerate((u.x, u.y)):
        if abs(_dot(os, n)) > 1 - TOL:
            return i
    return None


def dopasuj(u, punkty, g):
    """(oś, wierzchołek dna, punkt, wierzchołek wlotu, punkt) o najkrótszych liniach pomocniczych."""
    i = _os_pomiaru(u, g.normalna)
    if i is None:
        return None
    rzuty = [u.rzut(p) for p in g.punkty]
    poziom = rzuty[0][i]
    wlot = poziom + g.wartosc * (1 if _dot((u.x, u.y)[i], g.normalna) > 0 else -1)
    # Przekrój nie musi przechodzić przez wierzchołki dna, więc wystarcza
    # punkt na jego poziomie i w jego zasięgu.
    od, do = min(p[1 - i] for p in rzuty), max(p[1 - i] for p in rzuty)
    dna = [(r, p) for r, p in punkty if abs(p[i] - poziom) <= TOL_RZUTU and od - TOL_RZUTU <= p[1 - i] <= do + TOL_RZUTU]
    wloty = [(r, p) for r, p in punkty if abs(p[i] - wlot) <= TOL_RZUTU]
    pary = [(abs(p[1 - i] - q[1 - i]), r, p, s, q) for r, p in dna for s, q in wloty]
    return (i, *min(pary)[1:]) if pary else None


def wymiary_glebokosci(page, widoki, ob, klucze):
    """Dodaje brakujące głębokości. Zwraca (liczba dodanych, uwagi raportu)."""
    from rt_bryla import ksztalt_globalny
    from rt_izometria import pomocnicza
    from rt_warsztat import punkty_widoku
    from rt_wymiary_szkicu_cad import _klucz_pomiaru, utworz
    ukladane = []
    # Na przekroju dno jest linią widoczną, dlatego ma pierwszeństwo.
    for v in sorted(widoki, key=lambda v: not _przekroj(v)):
        if pomocnicza(v) or v.isDerivedFrom('TechDraw::DrawViewDetail'):
            continue
        try:
            ukladane.append((v, Uklad(v), punkty_widoku(v)))
        except (ValueError, RuntimeError, AttributeError):
            continue
    na_widok, uwagi = {}, []
    ksztalt = ksztalt_globalny(ob)
    for g in _bez_grubosci(ksztalt, glebokosci(ksztalt))[:LIMIT]:
        for v, u, punkty in ukladane:
            trafienie = dopasuj(u, punkty, g)
            if trafienie is None:
                continue
            i, r, p, s, q = trafienie
            rodzaj = ('DistanceX', 'DistanceY')[i]
            klucz = _klucz_pomiaru(u, rodzaj, p, q)
            if not klucze.jest(*klucz):
                klucze.dodaj(*klucz)
                na_widok.setdefault(v.Name, (v, u, []))[2].append((rodzaj, (r, s), p, q, g.wartosc, 'Głębokość wnęki'))
            break
        else:
            uwagi.append(f'{page.Label}: głębokość {g.wartosc:g} mm wymaga przekroju — dodaj ją ręcznie.')
    dodano = 0
    for v, u, wpisy in na_widok.values():
        n, uw = utworz(v, u, wpisy)
        dodano += n
        uwagi += uw
    return dodano, uwagi
