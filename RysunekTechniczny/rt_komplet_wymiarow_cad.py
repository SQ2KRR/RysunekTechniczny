"""Uzupełnia wymiary, bez których do jakiegoś miejsca części nie da się dojść od jej brzegu."""
from collections import Counter
from dataclasses import dataclass
from math import dist

from rt_komplet_wymiarow import TOL, Miejsce, braki
from rt_rozpoznanie_cech import KAT_CZOPU, _v

OSIE = ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))
MIN_OTWOROW_NA_OKREGU = 3
LIMIT_ZEBER = 150     # kratka wentylacyjna ma setki żeber; ich grubości nikt nie wymiaruje po jednej


def _os_modelu(kierunek):
    return next((i for i in range(3) if abs(abs(kierunek[i]) - 1) < 1e-6), None)


def _brzegi(ksztalt):
    b = ksztalt.optimalBoundingBox(False, False)
    return (b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax)




@dataclass(frozen=True)
class Luk:
    """Zaokrąglony koniec części: ucho dźwigni, łapa, podstawa owalna."""
    os: int            # oś modelu równoległa do osi walca
    srodek: tuple
    promien: float


def luki_koncowe(ksztalt, brzegi):
    """{(oś, 0 albo 1): Luk} dla końców, które wyznacza łuk, a nie płaszczyzna."""
    import Part
    luki = []
    for f in ksztalt.Faces:
        if not isinstance(f.Surface, Part.Cylinder):
            continue
        u0, u1, v0, v1 = f.ParameterRange
        k = _os_modelu(_v(f.Surface.Axis))
        p, c = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2), f.Surface.Center
        na_zewnatrz = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2).dot(p - f.Surface.Axis * (p - c).dot(f.Surface.Axis) - c) > 0
        if k is not None and na_zewnatrz and u1 - u0 < KAT_CZOPU:
            luki.append((f, Luk(k, _v(c), float(f.Surface.Radius))))
    wynik = {}
    for i in range(3):
        for strona, znak in ((0, -1), (1, 1)):
            t = brzegi[i][strona]
            pasujace = [q for f, q in luki if q.os != i and abs(q.srodek[i] + znak * q.promien - t) < TOL and _siega(f, i, t)]
            if pasujace and not any(_na_poziomie(f, i, t) for f in ksztalt.Faces if isinstance(f.Surface, Part.Plane)):
                wynik[i, strona] = pasujace[0]
    return wynik


def _siega(f, i, t):
    b = f.optimalBoundingBox(False, False)
    return min(abs(x - t) for x in ((b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax))[i]) < TOL


def _na_poziomie(f, i, t):
    return _os_modelu(_v(f.Surface.Axis)) == i and abs(_v(f.Surface.Position)[i] - t) < TOL


def _plaskie(ksztalt):
    """[(ściana, oś modelu, zwrot normalnej)] ścian równoległych do płaszczyzn układu."""
    import Part
    wynik = []
    for f in ksztalt.Faces:
        if not isinstance(f.Surface, Part.Plane):
            continue
        u0, u1, v0, v1 = f.ParameterRange
        n = _v(f.normalAt((u0 + u1) / 2, (v0 + v1) / 2))
        i = _os_modelu(n)
        if i is not None:
            wynik.append((f, i, 1 if n[i] > 0 else -1))
    return wynik


def _okragly(obrys):
    import Part
    return all(isinstance(e.Curve, Part.Circle) for e in obrys.Edges) and len(
        {tuple(round(x, 3) for x in (*_v(e.Curve.Center), e.Curve.Radius)) for e in obrys.Edges}) == 1


@dataclass(frozen=True)
class Wneka:
    """Nieokrągły otwór albo kieszeń widziana jako wewnętrzny obrys płaskiej ściany."""
    os: int               # oś modelu prostopadła do obrysu
    zwrot: int
    zakres: tuple         # ((xmin, xmax), (ymin, ymax), (zmin, zmax))
    zaokraglona: bool     # fasolka: końce są półkolami

    @property
    def boki(self):
        return tuple(a for a in range(3) if a != self.os)

    @property
    def rozmiar(self):
        return self.os, self.zaokraglona, *(round(self.zakres[a][1] - self.zakres[a][0], 3) for a in self.boki)

    def obejmuje(self, cecha):
        """Łuk końca fasolki i naroża kieszeni wygląda jak część otworu, ale otworem nie jest."""
        return (cecha.rodzaj == 'otwor' and cecha.dane.get('kat', 7.) < 6.28 and cecha.os is not None
                and _os_modelu(cecha.os.kierunek) == self.os
                and all(self.zakres[a][0] < cecha.os.punkt[a] < self.zakres[a][1] for a in self.boki))

    def miejsca(self, krotnosc):
        dlugosci = [self.zakres[a][1] - self.zakres[a][0] for a in self.boki]
        srodek = tuple(sum(z) / 2 for z in self.zakres)
        patrz = tuple(self.zwrot * x for x in OSIE[self.os])
        return [Miejsce(a, *self.zakres[a], 'wnęka', srodek, patrz, self.zaokraglona and dl == min(dlugosci), krotnosc)
                for a, dl in zip(self.boki, dlugosci)]


def _polkola(obrys, zakres, boki):
    import Part
    luki = [e.Curve.Radius for e in obrys.Edges if isinstance(e.Curve, Part.Circle)]
    return bool(luki) and abs(2 * max(luki) - min(zakres[a][1] - zakres[a][0] for a in boki)) < TOL


def wneki(ksztalt):
    wynik = {}
    for f, k, zwrot in _plaskie(ksztalt):
        if len(f.Wires) < 2:
            continue
        obrys = f.OuterWire
        for w in f.Wires:
            if w.isSame(obrys) or _okragly(w):
                continue
            b = w.optimalBoundingBox(False, False)
            zakres = (b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax)
            boki = [a for a in range(3) if a != k]
            klucz = (k, *(round(x, 3) for a in boki for x in zakres[a]))
            wynik.setdefault(klucz, Wneka(k, zwrot, zakres, _polkola(w, zakres, boki)))
    return list(wynik.values())


def miejsca_wnek(puste):
    """Rozmiar jednakowych wnęk podajemy raz, z krotnością; położenie przy każdej."""
    wynik, opisane = [], set()
    ile = Counter(w.rozmiar for w in puste)
    for w in puste:
        wynik += w.miejsca(0 if w.rozmiar in opisane else ile[w.rozmiar])
        opisane.add(w.rozmiar)
    return wynik


def _na_okregu(cechy):
    """Środki otworów opisanych okręgiem podziałowym, a nie rozstawem wzdłuż boków."""
    osie = {}
    for c in cechy:
        if c.rodzaj in ('otwor', 'gwint') and c.os is not None and c.srednica:
            osie.setdefault((tuple(round(abs(x), 6) for x in c.os.kierunek), round(c.srednica, 3)), []).append(c)
    wynik = []
    for (kierunek, _), grupa in osie.items():
        k = _os_modelu(kierunek)
        if k is None or len(grupa) < MIN_OTWOROW_NA_OKREGU:
            continue
        i, j = (a for a in range(3) if a != k)
        punkty = [c.os.punkt for c in grupa]
        siatka = len({round(p[i], 2) for p in punkty}) * len({round(p[j], 2) for p in punkty}) <= len(punkty)
        srodek = tuple(sum(p[a] for p in punkty) / len(punkty) for a in range(3))
        promienie = [dist((p[i], p[j]), (srodek[i], srodek[j])) for p in punkty]
        if not siatka and max(promienie) - min(promienie) < .05:
            wynik += punkty
    return wynik


def obrotowa(os, cechy, brzegi):
    """Oś modelu części toczonej albo None. Śruba z łbem sześciokątnym też ma wymiary tylko wzdłuż osi."""
    if os is None or _os_modelu(os.kierunek) is None:
        return None
    k = _os_modelu(os.kierunek)
    najwieksza = max((c.srednica for c in cechy if c.rodzaj == 'czop'), default=0)
    w_poprzek = [brzegi[a] for a in range(3) if a != k]
    symetryczna = all(abs(sum(b) / 2 - os.punkt[a]) < TOL for a, b in zip((a for a in range(3) if a != k), w_poprzek))
    szer = [b[1] - b[0] for b in w_poprzek]
    sama_walcowa = max(szer) - najwieksza < TOL
    szesciokat = any(c.rodzaj == 'wielowypust' for c in cechy) and max(szer) / min(szer) < 1.16
    return k if symetryczna and (sama_walcowa or szesciokat) else None


def os_czesci(r):
    """Oś części toczonej albo sześciokątnej: nakrętka nie ma żadnego walca na zewnątrz."""
    return r.os_glowna() or next((c.os for c in r.cechy if c.dane.get('szesciokat') and not c.dane['wewnetrzne']), None)


def osie_cech(cechy, wpusty, os_obrotu):
    """Położenia osi otworów i nadlewów."""
    pominiete, wynik = _na_okregu(cechy), []
    for c in cechy:
        if c.rodzaj not in ('otwor', 'gwint', 'czop') or c.os is None or any(w.obejmuje(c) for w in wpusty):
            continue
        k = _os_modelu(c.os.kierunek)
        if k is None or c.dane.get('kat', 7.) < 6.28 or any(dist(c.os.punkt, p) < .01 for p in pominiete):
            continue   # łuk naroża kieszeni opisuje sama kieszeń
        srodek = c.os.punkt_na(sum(c.zakres) / 2) if c.zakres else c.os.punkt
        wynik += [Miejsce(a, srodek[a], srodek[a], 'oś', srodek, OSIE[k]) for a in range(3)
                  if a != k and (os_obrotu is None or a == os_obrotu)]
    return wynik


def poziomy(plaskie, zajete):
    """Płaszczyzny schodków, den i czół, poza ściankami wnęk opisanych własnym rozmiarem."""
    wynik = {}
    for f, k, _ in plaskie:
        t = _v(f.Vertexes[0].Point)[k] if f.Vertexes else _v(f.CenterOfMass)[k]
        if not any(m.os == k and (abs(m.od - t) < TOL or abs(m.do - t) < TOL) for m in zajete):
            wynik.setdefault((k, round(t, 3)), Miejsce(k, t, t, 'poziom'))
    return list(wynik.values())


def miejsca_pochyle(ksztalt):
    """Szerokość przy powierzchni i położenie rowka o pochyłych ściankach; dno wynika z kąta."""
    from rt_rowki_pochyle_cad import rowki_frezowane
    wynik = []
    for r, kierunek in rowki_frezowane(ksztalt):
        a, b = r.gora
        i = max(range(3), key=lambda k: abs(a[k] - b[k]))
        od, do = sorted((a[i], b[i]))
        srodek = tuple((p + q) / 2 for p, q in zip(a, b))
        wynik.append(Miejsce(i, od, do, 'rowek', srodek, kierunek))
    return wynik


def _rozlaczne(zebra, puste):
    """Materiał między dwiema wnękami to nie żebro, jeżeli jego boki opisują już same wnęki."""
    return [z for z in zebra if not any(m.os == z.os and (abs(m.od - z.do) < TOL or abs(m.do - z.od) < TOL) for m in puste)]


def miejsca_zeber(ksztalt, plaskie, brzegi):
    """Żebro i nadlew: dwie płaszczyzny z materiałem między nimi. Rysunek podaje ich grubość i położenie,
    a nie dwie odległości od obu krawędzi części."""
    from rt_glebokosci_cad import _punkt_wewnatrz
    from rt_promien_cad import Promienie
    if len(plaskie) > LIMIT_ZEBER:
        return []
    promienie, wynik = Promienie(ksztalt), {}
    for f, k, zwrot in plaskie:
        t0 = _v(f.Vertexes[0].Point)[k] if f.Vertexes else _v(f.CenterOfMass)[k]
        if zwrot > 0 or t0 - brzegi[k][0] < TOL:
            continue
        t1 = t0 + (promienie.wyjscie(_punkt_wewnatrz(f), OSIE[k]) or 0.)
        poziom = any(j == k and z > 0 and abs(_v(g.Vertexes[0].Point)[k] - t1) < TOL for g, j, z in plaskie if g.Vertexes)
        if t1 - t0 > TOL and brzegi[k][1] - t1 > TOL and poziom:
            wynik.setdefault((k, round(t0, 3), round(t1, 3)), Miejsce(k, t0, t1, 'żebro'))
    return list(wynik.values())


def boki_zeber(ksztalt):
    """{(oś modelu, położenie)} płaszczyzn po obu stronach żebra."""
    return {(z.os, round(t, 2)) for z in miejsca_zeber(ksztalt, _plaskie(ksztalt), _brzegi(ksztalt)) for t in (z.od, z.do)}


def miejsca(ksztalt, r, wpusty, os_obrotu):
    plaskie = _plaskie(ksztalt)
    puste = [*miejsca_wnek(wneki(ksztalt)), *miejsca_pochyle(ksztalt)]
    puste += _rozlaczne(miejsca_zeber(ksztalt, plaskie, _brzegi(ksztalt)) if os_obrotu is None else (), puste)
    w_rowku = [t for w in wpusty for t in w.zakres]
    wszystkie = [*puste, *osie_cech(r.cechy, wpusty, os_obrotu), *poziomy(plaskie, puste)]
    if os_obrotu is None:
        return wszystkie
    return [m for m in wszystkie if m.os == os_obrotu and not any(abs(m.od - t) < TOL for t in w_rowku)]


def _pomiar(b, brzegi):
    from rt_wymiary_czesci_cad import BLIZSZA, Pomiar
    m, i = b.miejsce, b.miejsce.os
    if m.opis in ('poziom', 'żebro'):
        srodek = [sum(z) / 2 for z in brzegi]
        return Pomiar(*(tuple(t if a == i else srodek[a] for a in range(3)) for t in (b.od, b.do)), 'Grubość' if b.rozmiar else 'Położenie płaszczyzny', strona=BLIZSZA)
    konce = tuple(tuple(t if a == i else m.punkt[a] for a in range(3)) for t in (b.od, b.do))
    nazwy = {'wnęka': ('Rozmiar wnęki', 'Położenie wnęki'), 'rowek': ('Szerokość rowka', 'Położenie rowka')}
    opis = nazwy.get(m.opis, ('', 'Położenie osi'))[not b.rozmiar]
    return Pomiar(*konce, opis, scisle=True, strona=BLIZSZA, patrz=m.patrz, z_obu_stron=True,
                  krotnosc=max(1, m.krotnosc) if b.rozmiar else 1)


def _odcinki(klucze, i):
    wynik = []
    for os, a, b in klucze.odcinki:
        if abs(abs(os[i]) - 1) < 1e-4:
            wynik.append((a, b) if os[i] > 0 else (-b, -a))
    return wynik


def brakujace_pomiary(ksztalt, r, wpusty, klucze):
    """[Pomiar] w układzie modelu. Część ustawiona ukośnie zostaje przy zwykłym automacie."""
    if len(ksztalt.Solids) != 1:
        return []
    brzegi = _brzegi(ksztalt)
    os_obrotu = obrotowa(os_czesci(r), r.cechy, brzegi)
    wszystkie, wynik = miejsca(ksztalt, r, wpusty, os_obrotu), []
    luki = luki_koncowe(ksztalt, brzegi) if os_obrotu is None else {}
    for i in range(3):
        # Od łuku nie da się mierzyć, więc bazą zaokrąglonego końca jest środek jego promienia.
        bazy = tuple(luki[i, k].srodek[i] if (i, k) in luki else brzegi[i][k] for k in (0, 1))
        if bazy != brzegi[i] and bazy[1] - bazy[0] > TOL:
            wynik.append(_rozstaw_lukow(i, bazy, luki, brzegi))
        wynik += [_pomiar(b, brzegi) for b in braki([m for m in wszystkie if m.os == i], _odcinki(klucze, i), bazy)]
    return wynik


def _rozstaw_lukow(i, bazy, luki, brzegi):
    from rt_wymiary_czesci_cad import BLIZSZA, Pomiar
    srodki = [luki[i, k].srodek if (i, k) in luki else None for k in (0, 1)]
    znany = next(s for s in srodki if s)
    patrz = OSIE[next(luki[i, k].os for k in (0, 1) if (i, k) in luki)]
    konce = [tuple(t if a == i else (s or znany)[a] for a in range(3)) for t, s in zip(bazy, srodki)]
    return Pomiar(*konce, 'Rozstaw osi', scisle=all(srodki), strona=BLIZSZA, patrz=patrz, z_obu_stron=True)


def zbedne_przy_lukach(widoki, ksztalt, r, nowe):
    """Długość całkowita i położenia liczone od krawędzi łuku: wykonawca dostaje zamiast nich promień i rozstaw osi."""
    from rt_objasnienia_cad import Uklad
    from rt_warsztat import wymiary_widoku
    from rt_wymiary_szkicu_cad import klucz_wymiaru
    brzegi = _brzegi(ksztalt)
    if obrotowa(os_czesci(r), r.cechy, brzegi) is not None:
        return []
    luki, wynik = luki_koncowe(ksztalt, brzegi), []
    for v in widoki if luki else ():
        u = Uklad(v)
        for d in wymiary_widoku(v):
            klucz = klucz_wymiaru(v, u, d) if d.Name in nowe else None
            i = _os_modelu(klucz[0]) if klucz else None
            if i is None:
                continue
            konce = [t if klucz[0][i] > 0 else -t for t in klucz[1:]]
            if any((i, k) in luki and abs(t - brzegi[i][k]) < .05 for t in konce for k in (0, 1)):
                wynik.append(d.Name)
    return wynik


def promienie_koncow(widoki, ksztalt, r):
    """R zaokrąglonych końców, po jednym na łuk; jednakowe scali porządkowanie."""
    from rt_izometria import pomocnicza
    from rt_objasnienia_cad import Uklad, _dot
    from rt_wymiary_czesci_cad import _utworz, okregi_z_nazwami
    brzegi = _brzegi(ksztalt)
    if obrotowa(os_czesci(r), r.cechy, brzegi) is not None:
        return []
    nazwy = []
    for luk in dict.fromkeys(luki_koncowe(ksztalt, brzegi).values()):
        for v in widoki:
            if pomocnicza(v) or v.isDerivedFrom('TechDraw::DrawViewSection'):
                continue
            u = Uklad(v)
            if abs(abs(_dot(u.d, OSIE[luk.os])) - 1) > 1e-4:
                continue
            s = u.rzut(luk.srodek)
            trafienie = next(((n, c) for n, c, q in okregi_z_nazwami(v) if dist(c, s) < .05 and abs(q - luk.promien) < TOL), None)
            if trafienie is not None:
                n, c = trafienie
                nazwy.append(_utworz(v, u, 'Radius', (n,), c, (c[0] + luk.promien, c[1]), luk.promien, 'Promień')[0].Name)
                break
    return nazwy


def po_narozach(widoki, ksztalt, r, nowe):
    """Wymiar sześciokąta przez naroża: klucz i frez ustawia się na rozstaw boków, a naroża z niego wynikają."""
    from rt_objasnienia_cad import Uklad, _dot
    from rt_warsztat import wymiary_widoku
    from rt_wymiary_szkicu_cad import klucz_wymiaru
    szesciokaty = [c for c in r.cechy if c.dane.get('szesciokat')]
    wynik = []
    for v in widoki if szesciokaty else ():
        u = Uklad(v)
        for d in wymiary_widoku(v):
            klucz = klucz_wymiaru(v, u, d) if d.Name in nowe and 'Ø' not in str(d.FormatSpec) else None
            if klucz and any(abs(_dot(klucz[0], c.os.kierunek)) < 1e-4 and abs(klucz[2] - klucz[1] - c.srednica) < TOL for c in szesciokaty):
                wynik.append(d.Name)
    return wynik


def uzupelnij_komplet(widoki, ksztalt, r, wpusty, klucze):
    from rt_wymiary_czesci_cad import dodaj
    pomiary = brakujace_pomiary(ksztalt, r, wpusty, klucze)
    from rt_granice import granica, przekroczona
    if len(pomiary) > granica('wymiary_dodane'):
        return [], ['Brakuje wymiarów położenia. ' + przekroczona('wymiary_dodane', len(pomiary))]
    return dodaj(widoki, pomiary, klucze)
