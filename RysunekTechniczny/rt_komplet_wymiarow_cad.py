"""Uzupełnia wymiary, bez których do jakiegoś miejsca części nie da się dojść od jej brzegu."""
from collections import Counter
from dataclasses import dataclass
from math import dist

from rt_komplet_wymiarow import TOL, Miejsce, braki
from rt_rozpoznanie_cech import _v

OSIE = ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))
MAKS_DODANYCH = 14     # więcej naraz zaciera rysunek; wtedy lepszy jest rysunek ze szkicem albo ręczny wybór
MIN_OTWOROW_NA_OKREGU = 3


def _os_modelu(kierunek):
    return next((i for i in range(3) if abs(abs(kierunek[i]) - 1) < 1e-6), None)


def _brzegi(ksztalt):
    b = ksztalt.optimalBoundingBox(False, False)
    return (b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax)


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


def miejsca(ksztalt, r, wpusty, os_obrotu):
    plaskie = _plaskie(ksztalt)
    puste = miejsca_wnek(wneki(ksztalt))
    w_rowku = [t for w in wpusty for t in w.zakres]
    wszystkie = [*puste, *osie_cech(r.cechy, wpusty, os_obrotu), *poziomy(plaskie, puste)]
    if os_obrotu is None:
        return wszystkie
    return [m for m in wszystkie if m.os == os_obrotu and not any(abs(m.od - t) < TOL for t in w_rowku)]


def _pomiar(b, brzegi):
    from rt_wymiary_czesci_cad import BLIZSZA, Pomiar
    m, i = b.miejsce, b.miejsce.os
    if m.opis == 'poziom':
        srodek = [sum(z) / 2 for z in brzegi]
        return Pomiar(*(tuple(t if a == i else srodek[a] for a in range(3)) for t in (b.od, b.do)), 'Położenie płaszczyzny', strona=BLIZSZA)
    konce = tuple(tuple(t if a == i else m.punkt[a] for a in range(3)) for t in (b.od, b.do))
    opis = 'Rozmiar wnęki' if b.rozmiar else 'Położenie wnęki' if m.opis == 'wnęka' else 'Położenie osi'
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
    os_obrotu = obrotowa(r.os_glowna(), r.cechy, brzegi)
    wszystkie, wynik = miejsca(ksztalt, r, wpusty, os_obrotu), []
    for i in range(3):
        wynik += [_pomiar(b, brzegi) for b in braki([m for m in wszystkie if m.os == i], _odcinki(klucze, i), brzegi[i])]
    return wynik


def uzupelnij_komplet(widoki, ksztalt, r, wpusty, klucze):
    from rt_wymiary_czesci_cad import dodaj
    pomiary = brakujace_pomiary(ksztalt, r, wpusty, klucze)
    if len(pomiary) > MAKS_DODANYCH:
        return [], [f'Część wymaga jeszcze {len(pomiary)} wymiarów położenia. To za dużo na jeden rysunek; dodaj potrzebne ręcznie.']
    return dodaj(widoki, pomiary, klucze)
