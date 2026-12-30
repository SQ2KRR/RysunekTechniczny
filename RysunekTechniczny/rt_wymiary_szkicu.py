"""Wymiary konstruktora ze szkiców PartDesign: więzy wymiarowe → pomiary 3D.

Szkic zapisuje zamiar konstruktora: od której krawędzi liczy się położenie
otworu, jaki rozstaw ma para otworów. Przenosimy ten zamiar na arkusz zamiast
zgadywać bazy z samej geometrii. Moduł nie zna TechDraw — zwraca pomiary
w globalnym układzie modelu; dopasowanie do rzutu robi rt_wymiary_szkicu_cad.
"""
from dataclasses import dataclass
from math import sqrt

BRAK = -2000                      # Sketcher::GeoEnum::GeoUndef
TYPY = ('Distance', 'DistanceX', 'DistanceY', 'Diameter', 'Radius')
# Szkice operacji wyciągnięcia leżą w płaszczyźnie rzutu od czoła. Profil obrotu
# wymiaruje się średnicami na rzucie wzdłużnym, a jego więzy to promienie od osi.
OPERACJE = ('PartDesign::Pad', 'PartDesign::Pocket', 'PartDesign::Hole')


@dataclass(frozen=True)
class PomiarSzkicu:
    szkic: str
    nr: int
    rodzaj: str          # 'odleglosc', 'srednica', 'promien'
    a: tuple             # punkt 3D
    b: tuple             # drugi punkt 3D (albo punkt prostej odniesienia)
    kierunek: tuple      # kierunek pomiaru 3D (jednostkowy)
    prosta: tuple        # kierunek prostej odniesienia 3D albo None
    wartosc: float
    normalna: tuple      # normalna płaszczyzny szkicu


def _v(p):
    return (float(p[0]), float(p[1]), float(p[2]))


def _norm(v):
    d = sqrt(sum(a * a for a in v))
    if d <= 1e-12:
        raise ValueError('Wektor zerowy.')
    return tuple(a / d for a in v)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def szkice(ob):
    """Szkice profili operacji wyciągnięcia w Body (bez powtórzeń, w kolejności drzewa)."""
    wynik = []
    for f in getattr(ob, 'Group', ()) or ():
        if f.TypeId not in OPERACJE:
            continue
        profil = getattr(f, 'Profile', None)
        sk = profil[0] if isinstance(profil, (tuple, list)) and profil else profil
        if sk is not None and getattr(sk, 'TypeId', '') == 'Sketcher::SketchObject' and sk not in wynik:
            wynik.append(sk)
    return wynik


class Szkic:
    """Geometria szkicu w układzie globalnym."""

    def __init__(self, sk):
        import FreeCAD as App
        self.sk = sk
        self.App = App
        self.m = sk.getGlobalPlacement()
        self.normalna = _norm(_v(self.m.Rotation.multVec(App.Vector(0, 0, 1))))
        self.os_x = _norm(_v(self.m.Rotation.multVec(App.Vector(1, 0, 0))))
        self.os_y = _norm(_v(self.m.Rotation.multVec(App.Vector(0, 1, 0))))

    def globalny(self, p):
        return _v(self.m.multVec(self.App.Vector(p[0], p[1], 0)))

    def punkt(self, geo, poz):
        if geo == -1 and poz == 1:
            return self.globalny((0., 0.))
        return self.globalny(self.sk.getPoint(geo, poz))

    def prosta(self, geo):
        """(punkt, kierunek) prostej: odcinek szkicu albo oś H/V; None dla innych krzywych."""
        if geo == -1:
            return self.globalny((0., 0.)), self.os_x
        if geo == -2:
            return self.globalny((0., 0.)), self.os_y
        g = self.sk.Geometry[geo] if geo >= 0 else self.sk.ExternalGeo[-geo - 1]
        if type(g).__name__ != 'LineSegment':
            return None
        a, b = self.globalny(g.StartPoint), self.globalny(g.EndPoint)
        return a, _norm(tuple(q - p for p, q in zip(a, b)))

    def okrag(self, geo):
        g = self.sk.Geometry[geo] if geo >= 0 else None
        if g is None or not hasattr(g, 'Radius'):
            return None
        return self.globalny(g.Center), float(g.Radius), type(g).__name__ == 'Circle'


def _rzut_na_prosta(p, prosta):
    q, d = prosta
    t = _dot(tuple(a - b for a, b in zip(p, q)), d)
    return tuple(a + t * b for a, b in zip(q, d))


def _pomiar_odleglosci(s, c):
    """(a, b, kierunek, prosta) dla więzów odległości albo None."""
    sk = s.sk
    if c.Type in ('DistanceX', 'DistanceY'):
        os = s.os_x if c.Type == 'DistanceX' else s.os_y
        if c.Second == BRAK:
            if c.FirstPos == 0:      # długość odcinka wzdłuż osi
                return s.punkt(c.First, 1), s.punkt(c.First, 2), os, None
            return s.punkt(c.First, c.FirstPos), s.punkt(-1, 1), os, None
        return s.punkt(c.First, c.FirstPos), s.punkt(c.Second, c.SecondPos), os, None
    if c.Second == BRAK and c.FirstPos == 0:
        p = s.prosta(c.First)
        if p is None:
            return None
        a, b = s.punkt(c.First, 1), s.punkt(c.First, 2)
        return a, b, _norm(tuple(q - w for w, q in zip(a, b))), None
    if c.FirstPos != 0 and c.SecondPos != 0:
        a, b = s.punkt(c.First, c.FirstPos), s.punkt(c.Second, c.SecondPos)
        return a, b, _norm(tuple(q - w for w, q in zip(a, b))), None
    # Punkt – prosta: odległość prostopadła; drugi koniec może leżeć w dowolnym miejscu prostej.
    punkt, prosta = ((c.First, c.FirstPos), c.Second) if c.FirstPos != 0 else ((c.Second, c.SecondPos), c.First)
    if punkt[1] == 0 or prosta == BRAK:
        return None
    pr = s.prosta(prosta)
    if pr is None:
        return None
    a = s.punkt(*punkt)
    b = _rzut_na_prosta(a, pr)
    return a, b, _norm(tuple(q - w for w, q in zip(b, a))), pr[1]


def _odcinki_szkicu(s):
    """{nr: (początek, koniec, kierunek)} odcinków obrysu, bez linii konstrukcyjnych."""
    wynik = {}
    for nr, g in enumerate(s.sk.Geometry):
        if type(g).__name__ == 'LineSegment' and not s.sk.getConstruction(nr):
            a, b = s.globalny(g.StartPoint), s.globalny(g.EndPoint)
            wynik[nr] = a, b, _norm(tuple(q - p for p, q in zip(a, b)))
    return wynik


def _grupy(numery, pary):
    """Rozłączne zbiory numerów połączonych parami."""
    grupy = {n: {n} for n in numery}
    for a, b in pary:
        if a in grupy and b in grupy and grupy[a] is not grupy[b]:
            razem = grupy[a] | grupy[b]
            for n in razem:
                grupy[n] = razem
    return grupy


def _blisko(p, q):
    return max(abs(a - b) for a, b in zip(p, q)) <= 1e-6


def pomiary_rownych(s, pomiary):
    """Długości przeniesione więzem równości na obrócony odcinek innego obrysu.

    Druga kieszeń, narysowana poprzecznie i związana równością, nie ma w szkicu
    własnej liczby, a z rysunku nie widać, że jest równa pierwszej. Równych
    boków tego samego obrysu i kopii o tym samym kierunku nie powtarzamy.
    """
    odcinki = _odcinki_szkicu(s)
    rowne = _grupy(odcinki, [(c.First, c.Second) for c in s.sk.Constraints if c.Type == 'Equal'])
    styczne = [(i, j) for i in odcinki for j in odcinki if i < j
               and any(_blisko(p, q) for p in odcinki[i][:2] for q in odcinki[j][:2])]
    obrysy = _grupy(odcinki, styczne)
    wynik, znane = [], set()
    for p in pomiary:
        if p.rodzaj != 'odleglosc' or p.prosta is not None:
            continue
        wzor = next((n for n, (a, b, _) in odcinki.items()
                     if (_blisko(a, p.a) and _blisko(b, p.b)) or (_blisko(a, p.b) and _blisko(b, p.a))), None)
        if wzor is None:
            continue
        for n in sorted(rowne[wzor] - obrysy[wzor]):
            a, b, kierunek = odcinki[n]
            if abs(_dot(kierunek, odcinki[wzor][2])) > 1 - 1e-6:
                continue
            klucz = min(obrysy[n]), tuple(round(abs(k), 6) for k in kierunek), round(p.wartosc, 6)
            if klucz not in znane:
                znane.add(klucz)
                wynik.append(PomiarSzkicu(p.szkic, p.nr, 'odleglosc', a, b, kierunek, None, p.wartosc, s.normalna))
    return wynik


def pomiary_szkicu(sk):
    """Pomiary z czynnych, sterujących więzów wymiarowych; inne więzy pomija bez błędu."""
    s = Szkic(sk)
    wynik = []
    for nr, c in enumerate(sk.Constraints):
        if c.Type not in TYPY or not c.Driving or not getattr(c, 'IsActive', True):
            continue
        try:
            if c.Type in ('Diameter', 'Radius'):
                o = s.okrag(c.First)
                if o is None:
                    continue
                srodek, r, pelny = o
                rodzaj = 'srednica' if c.Type == 'Diameter' or pelny else 'promien'
                wynik.append(PomiarSzkicu(sk.Label, nr, rodzaj, srodek, srodek, s.normalna, None,
                                          2 * r if rodzaj == 'srednica' else r, s.normalna))
                continue
            pomiar = _pomiar_odleglosci(s, c)
        except (ValueError, IndexError, AttributeError, TypeError):
            continue
        if pomiar is None:
            continue
        a, b, kierunek, prosta = pomiar
        wartosc = abs(_dot(tuple(q - p for p, q in zip(a, b)), kierunek))
        if wartosc <= 1e-6 or abs(wartosc - abs(float(c.Value))) > 1e-4:
            continue  # zerowe więzy położenia i więzy, których nie odtworzyliśmy wiernie
        wynik.append(PomiarSzkicu(sk.Label, nr, 'odleglosc', a, b, kierunek, prosta, wartosc, s.normalna))
    try:
        wynik.extend(pomiary_rownych(s, wynik))
    except (ValueError, IndexError, AttributeError, TypeError):
        pass  # równe boki to uzupełnienie, nie warunek przeniesienia więzów
    return wynik


def pomiary_bryly(ob):
    return [p for sk in szkice(ob) for p in pomiary_szkicu(sk)]
