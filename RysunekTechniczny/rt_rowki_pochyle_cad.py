"""Rowki o pochyłych ściankach odczytane z bryły i ich kąt na rysunku."""
from collections import defaultdict
from itertools import combinations
from math import dist, radians

from rt_objasnienia_cad import Uklad, _dot
from rt_rowki_pochyle import rowek
from rt_rozpoznanie_cech import _cross, _norm, _v

KAT = 1e-5
TOL = 1e-3
KAT_W_ROWKU_MM = (14., 11., 18., 22., 9.)
KROK_LINII_MM = 1.5
ODSTEPY_KATA_MM = (9., 13., 17., 22., 28., 34., 40.)    # napis kąta za obrysem rzutu


def _normalna(f):
    u0, u1, v0, v1 = f.ParameterRange
    return _norm(_v(f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)))


# ---------------------------------------------------------------- rozpoznanie

def _konce_sciany(f, kierunek):
    """Dwie krawędzie ściany biegnące wzdłuż rowka: ich środki."""
    import Part
    wzdluz = [e for e in f.Edges if isinstance(e.Curve, (Part.Line, Part.LineSegment))
              and abs(abs(_dot(_norm(_v(e.Curve.Direction)), kierunek)) - 1) < KAT]
    return [(e, _v(e.CenterOfMass)) for e in wzdluz] if len(wzdluz) == 2 else []


def rowki_frezowane(ksztalt):
    """[(RowekPochyly, kierunek rowka)]: dwie ściany pochylone lustrzanie po obu stronach wspólnego płaskiego dna."""
    from rt_glebokosci_cad import _sasiedztwo
    sasiedztwo = _sasiedztwo(ksztalt)

    def sasiad(krawedz, sciana):
        return next((f for f in sasiedztwo[krawedz.hashCode()] if not f.isSame(sciana)), None)
    wynik = []
    for dno in ksztalt.Faces:
        # Idziemy od dna po krawędziach. Porównywanie każdego skosu z każdym na kratce wentylacyjnej trwałoby minuty.
        if not _plaska_wzdluz_osi(dno):
            continue
        naprzeciw = defaultdict(list)
        for e in dno.Edges:
            klucz = _klucz_krawedzi(e)
            f = sasiad(e, dno) if klucz else None
            if f is not None and _pochyla(f):
                naprzeciw[klucz].append((e, f))
        for grupa in naprzeciw.values():
            pary = (_para(e, f, d, g, sasiad) for (e, f), (d, g) in combinations(grupa, 2))
            wynik += [r for r in pary if r is not None]
    return wynik


def _klucz_krawedzi(e):
    """Obie krawędzie dna są równoległe do osi modelu, tak samo długie i leżą naprzeciw siebie."""
    import Part
    if not isinstance(e.Curve, (Part.Line, Part.LineSegment)):
        return None
    a, b = (_v(v.Point) for v in e.Vertexes)
    i = max(range(3), key=lambda k: abs(a[k] - b[k]))
    if any(abs(a[k] - b[k]) > TOL for k in range(3) if k != i):
        return None
    return i, *sorted((round(a[i], 2), round(b[i], 2)))


def _plaska_wzdluz_osi(f):
    import Part
    return isinstance(f.Surface, Part.Plane) and max(abs(a) for a in _v(f.Surface.Axis)) > 1 - KAT


def _pochyla(f):
    import Part
    return isinstance(f.Surface, Part.Plane) and sum(abs(a) > KAT for a in _v(f.Surface.Axis)) == 2


def _para(e, f, d, g, sasiad):
    kierunek = _cross(_normalna(f), _normalna(g))
    if dist(kierunek, (0, 0, 0)) < KAT or f.isSame(g):
        return None
    kierunek = _norm(kierunek)
    kf, kg = _konce_sciany(f, kierunek), _konce_sciany(g, kierunek)
    if sum(abs(a) > KAT for a in kierunek) != 1 or not kf or not kg:
        return None
    gora_f, gora_g = (next((k for k in konce if not k[0].isSame(przy_dnie)), None) for konce, przy_dnie in ((kf, e), (kg, d)))
    if gora_f is None or gora_g is None:
        return None
    # Sześciokąt nakrętki ma dalej następny skos, a rowek i jaskółczy ogon wychodzą na płaską powierzchnię.
    if not all(s is not None and _plaska_wzdluz_osi(s) for s in (sasiad(gora_f[0], f), sasiad(gora_g[0], g))):
        return None
    # Jednakowa długość ścian: inaczej to przypadkowe skosy, a nie jeden rowek.
    if abs(_dot(gora_f[1], kierunek) - _dot(gora_g[1], kierunek)) > TOL:
        return None
    r = rowek((gora_f[1], gora_g[1]), (_v(e.CenterOfMass), _v(d.CenterOfMass)))
    return None if r is None else (r, kierunek)


# ---------------------------------------------------------------- wymiar kąta

def dodaj_kat(widoki, r, opis):
    """Nazwa nowego wymiaru kąta albo None, gdy żaden rzut nie pokazuje ścianek z profilu."""
    from rt_izometria import pomocnicza
    from rt_katy import wartosc_kata
    from rt_wymiary_czesci_cad import _dokladny, _na_krawedzi, _utworz, punkt_pomocniczy, wierzcholki
    for v in widoki:
        if pomocnicza(v) or v.isDerivedFrom('TechDraw::DrawViewDetail'):
            continue
        u = Uklad(v)
        punkty = [u.rzut(p) for p in r.ramiona]
        profil = abs(dist(u.rzut(r.gora[0]), u.rzut(r.gora[1])) - r.szerokosc) < TOL
        srodek_sciany = tuple(sum(p) / 2 for p in zip(u.rzut(r.gora[0]), u.rzut(r.dno[0])))
        if not profil or abs(wartosc_kata(*punkty) - r.kat) > .01 or not _na_krawedzi(u, srodek_sciany):
            continue
        for p in punkty:
            if _dokladny(wierzcholki(v), p) is None:
                punkt_pomocniczy(v, p)
        znane = wierzcholki(v)
        refs = [_dokladny(znane, p) for p in punkty]
        if None in refs:
            continue
        prawdziwe = [q for _, q in refs]
        d, = _utworz(v, u, 'Angle3Pt', [n for n, _ in refs], prawdziwe[0], prawdziwe[2], wartosc_kata(*prawdziwe), opis, ramiona=prawdziwe)
        d.addProperty('App::PropertyVectorList', 'RTRamiona', 'Rysunek techniczny', 'Ramiona i wierzchołek kąta')
        import FreeCAD as App
        d.RTRamiona = [App.Vector(x, y, 0) for x, y in prawdziwe]
        d.setEditorMode('RTRamiona', 1)
        ustaw_kat(v, d)
        return d.Name
    return None


def ustaw_kat(v, d, obce=(), granice=None, napisy=()):
    """Napis na dwusiecznej: za obrysem rzutu, a kąt przy dnie rowka wewnątrz niego."""
    from rt_kolizje_linii import Linia, przecina_prostokat
    from rt_katy import wartosc_kata
    from rt_porzadek_cad import GROT_W_LINII_MM
    from rt_plan_wymiarow import obrys_napisu, przecina, zawiera
    from rt_warsztat import opis_istniejacego
    from rt_wymiary import obwiednia_z_geometrii, postaw
    s = float(v.getScale())
    a, w, b = [(p.x * s, p.y * s) for p in d.RTRamiona]
    kierunek = _norm(tuple(x + y for x, y in zip(_jednostka(a, w), _jednostka(b, w))) + (0.,))[:2]
    obrys = obwiednia_z_geometrii(v)
    kandydaci = KAT_W_ROWKU_MM if _wewnatrz(a, w, b, obrys) else [_do_brzegu(w, kierunek, obrys) + o for o in ODSTEPY_KATA_MM]
    opis, luk = opis_istniejacego(d), radians(wartosc_kata(a, w, b))
    krawedzie = [Linia(*(tuple(x * s for x in p) for p in o), 'krawedz') for o in Uklad(v).odcinki()]

    def koszt(nr_r):
        xy = tuple(p + k * nr_r[1] for p, k in zip(w, kierunek))
        pole = obrys_napisu(opis, xy)
        ramiona = [Linia(p, tuple(x + (y - x) * nr_r[1] / dist(p, w) for x, y in zip(w, p)), 'pomocnicza') for p in (a, b)]
        zasloniete = sum(przecina(pole, q) for q in obce) + sum(przecina_prostokat(k, pole) for k in krawedzie)
        zasloniete += sum(przecina_prostokat(k, q) for k in ramiona for q in napisy)
        # Napis ASME przerywa łuk, więc po obu stronach musi zostać kawałek linii z grotem.
        zasloniete += opis.napis_poziomo and luk * nr_r[1] < pole[1] - pole[0] + 2 * GROT_W_LINII_MM
        return zasloniete + 5 * (granice is not None and not zawiera(granice, pole)), nr_r[0]
    _, r = min(enumerate(kandydaci), key=koszt)
    postaw(d, tuple(p + k * r for p, k in zip(w, kierunek)))


def _jednostka(p, w):
    dl = dist(p, w)
    return tuple((x - y) / dl for x, y in zip(p, w))


def _wewnatrz(a, w, b, obrys):
    """Kąt jaskółczego ogona mieści się w pustce rowka; klinowy otwiera się na zewnątrz obrysu."""
    return not any(abs(p[i // 2] - g) < .05 and abs(q[i // 2] - g) < .05 for i, g in enumerate(obrys) for p, q in ((a, b),))


def _do_brzegu(p, kierunek, obrys):
    t = [((obrys[1] if k > 0 else obrys[0]) - x) / k if i == 0 else ((obrys[3] if k > 0 else obrys[2]) - x) / k
         for i, (x, k) in enumerate(zip(p, kierunek)) if abs(k) > 1e-6]
    return max(0., min(t))


def ustaw_katy(page, nowe):
    """Po rozstawieniu linii wymiarowych napisy kątów szukają miejsca, w którym niczego nie zasłonią."""
    from rt_plan_wymiarow import obrys_napisu
    from rt_porzadek_cad import _nowe_wymiary, _pas
    from rt_warsztat import geometria_strony, opis_istniejacego
    for v, wymiary in _nowe_wymiary(page, nowe):
        katy = [d for d in wymiary if 'RTRamiona' in d.PropertiesList]
        if not katy:
            continue
        przeszkody, granice = geometria_strony(v)
        obce = [r for _, r in przeszkody] + [r for d in wymiary if d not in katy for r in _pas(d)]
        napisy = [obrys_napisu(opis_istniejacego(d), (float(d.X), float(d.Y))) for d in wymiary if d not in katy]
        for d in katy:
            ustaw_kat(v, d, obce, granice, napisy)


def obszary_katow(v):
    """Napis kąta i jego linie pomocnicze jako małe prostokąty: linie wymiarowe mają je ominąć."""
    from rt_plan_wymiarow import obrys_napisu
    from rt_warsztat import opis_istniejacego, wymiary_widoku
    s, wynik = float(v.getScale()), []
    for d in wymiary_widoku(v):
        if 'RTRamiona' not in d.PropertiesList:
            continue
        xy = float(d.X), float(d.Y)
        wynik.append(obrys_napisu(opis_istniejacego(d), xy))
        a, w, b = [(p.x * s, p.y * s) for p in d.RTRamiona]
        for p in (a, b):
            dl, r = dist(p, w), dist(xy, w)
            for i in range(int(max(0., r - dl) / KROK_LINII_MM)):
                x, y = (q + (p_ - q) * (dl + i * KROK_LINII_MM) / dl for q, p_ in zip(w, p))
                wynik.append((x - .5, x + .5, y - .5, y + .5))
    return wynik
