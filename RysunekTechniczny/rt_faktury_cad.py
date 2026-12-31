"""Zamiana moletu i innych faktur na ich ogólny zarys. Bryła wejściowa zostaje nietknięta.

Dwa przypadki obejmują prawie wszystkie spotykane faktury:
* wypustki albo wgłębienia rozsiane na jednej gładkiej ścianie,
* ząbki dookoła osi, bez gładkiej ściany pomiędzy nimi (pokrętła, nakrętki, obrzeża).
Zarys wypukłych ząbków sięga ich wierzchołków, więc wymiary gabarytowe się nie zmieniają.
"""
from collections import defaultdict
from dataclasses import replace
from math import atan2, cos, degrees, pi, sin
from statistics import median

import FreeCAD as App
import Part

from rt_faktury import OBROT, PLASZCZYZNA, Faktura, otoczka, rodziny, zarys_gorny

MIN_WYSP = 20              # tyle jednakowych wypustek na jednej ścianie to faktura, a nie cechy części
MIN_ZEBOW = 20             # rzadsze uzębienie to wielowypust albo koło
MAKS_SCIAN_WYSPY = 60
MAKS_POLE_WYSPY = .01      # część pola całej bryły
MAKS_SMUKLOSC = .8         # wyższe od tylu podziałek są kołki i żebra radiatora
MAKS_SMUKLOSC_ZEBA = .62   # ząb koła zębatego ma 0,72 podziałki, ząbek moletu 90° ma 0,5
MAKS_PODZIALKA = 6.
MAKS_KAT_SCIANY = pi / 3


def _w(v):
    return App.Vector(*v)


def _k(v):
    return (float(v.x), float(v.y), float(v.z))


def _poprzeczny(os):
    pomocniczy = App.Vector(1, 0, 0) if abs(os.x) < .9 else App.Vector(0, 1, 0)
    return os.cross(pomocniczy).normalize()


# ---------------------------------------------------------------- wypustki na jednej ścianie

def _sasiedztwo(sciany):
    krawedzie = defaultdict(list)
    for i, f in enumerate(sciany):
        for e in f.Edges:
            krawedzie[e.hashCode()].append(i)
    return krawedzie


def _wyspa(start, podloze, sciany, krawedzie, maks_pole):
    """Numery ścian wypustki otoczonej jedną ścianą albo None, gdy to otwór, uskok lub duża cecha."""
    znane, kolejka = set(start), list(start)
    while kolejka:
        i = kolejka.pop()
        f = sciany[i]
        if f.Area > maks_pole or len(znane) > MAKS_SCIAN_WYSPY:
            return None
        if isinstance(f.Surface, Part.Cylinder) and any(e.isClosed() for e in f.Edges):
            return None    # okrągły otwór lub czop jest cechą części
        for e in f.Edges:
            for j in krawedzie[e.hashCode()]:
                if j != podloze and j not in znane:
                    znane.add(j)
                    kolejka.append(j)
    return znane


class _Podloze:
    """Rozwinięcie gładkiej ściany pod fakturą."""

    def __init__(self, f):
        s = f.Surface
        u0, u1, v0, v1 = f.ParameterRange
        p, n = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2), f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        if isinstance(s, Part.Plane):
            self.typ, self.poczatek, self.os = PLASZCZYZNA, p, n
            self.x = _poprzeczny(n)
            self.promien, self.znak = 0., 1
        elif isinstance(s, Part.Cylinder):
            self.typ, self.poczatek, self.os = OBROT, s.Center, App.Vector(s.Axis).normalize()
            radialny = p - self.poczatek
            radialny -= self.os * radialny.dot(self.os)
            self.x = radialny.normalize()      # y = 0 w środku ściany, więc rozwinięcie nie pęka na szwie
            self.promien, self.znak = float(s.Radius), 1 if radialny.dot(n) > 0 else -1
        else:
            raise ValueError('Fakturę opisujemy na płaszczyźnie i walcu.')
        self.y = self.os.cross(self.x)

    def __call__(self, p):
        """(x, y, wysokość nad ścianą)"""
        q = p - self.poczatek
        if self.typ == PLASZCZYZNA:
            return q.dot(self.x), q.dot(self.y), q.dot(self.os)
        a, b = q.dot(self.x), q.dot(self.y)
        return q.dot(self.os), atan2(b, a) * self.promien, self.znak * ((a * a + b * b) ** .5 - self.promien)

    def faktura(self, pole, wzor, wysokosc, na_zarysie):
        nad = wysokosc if na_zarysie else 0.
        poczatek = self.poczatek + self.os * nad if self.typ == PLASZCZYZNA else self.poczatek
        r = self.promien + self.znak * nad
        x = [p[0] for p in pole]
        return Faktura(self.typ, _k(poczatek), _k(self.os), _k(self.x), _k(self.y), (tuple(pole),), wzor, abs(wysokosc),
                       self.promien, ((min(x), r), (max(x), r)) if self.typ == OBROT else (), self.znak)


def _latka(podloze, sciana, pole, wysokosc):
    """Cienka bryła od ściany do wierzchołków wypustek."""
    if podloze.typ == PLASZCZYZNA:
        rogi = [podloze.poczatek + podloze.x * x + podloze.y * y for x, y in pole]
        wycinek = Part.Face(Part.makePolygon([*rogi, rogi[0]]))
    else:
        s = sciana.Surface
        srodek = s.parameter(podloze.poczatek + podloze.x * podloze.promien)
        # Kierunek obiegu powierzchni bywa przeciwny do naszego y.
        obok = s.parameter(podloze.poczatek + podloze.x * podloze.promien + podloze.y * podloze.promien * .01)
        obieg = 1 if sin(obok[0] - srodek[0]) > 0 else -1
        wzdluz = 1 if App.Vector(s.Axis).dot(podloze.os) > 0 else -1
        uv = [App.Base.Vector2d(srodek[0] + obieg * y / podloze.promien, srodek[1] + wzdluz * x) for x, y in pole]
        krawedzie = [Part.Geom2d.Line2dSegment(a, b).toShape(s) for a, b in zip(uv, (*uv[1:], uv[0]))]
        wycinek = Part.Face(s, Part.Wire(krawedzie))
        wycinek.validate()
    czesci = wycinek.common(sciana).Faces or [wycinek]
    n = max(czesci, key=lambda f: f.Area)
    if podloze.typ == PLASZCZYZNA:
        return n.extrude(podloze.os * wysokosc)
    u0, u1, v0, v1 = n.ParameterRange
    zwrot = 1 if n.normalAt((u0 + u1) / 2, (v0 + v1) / 2).dot(sciana.normalAt((u0 + u1) / 2, (v0 + v1) / 2)) > 0 else -1
    return n.makeOffsetShape(zwrot * wysokosc, 1e-3, fill=True)


def _bez_dziur(f, zostaja):
    nowa = Part.makeFace(f.OuterWire, 'Part::FaceMakerSimple').Faces[0]
    if zostaja:
        nowa.cutHoles(zostaja)
        nowa.validate()
    return nowa


def _wzor_wysp(podloze, wyspy, sciany):
    """(wielokąt, rodziny linii, wysokość) albo None, gdy to nie faktura. wyspy: [(obrys, numery ścian)]."""
    srodki, slady, wysokosci = [], [], []
    for w, numery in wyspy:
        slad = [podloze(v.Point)[:2] for v in w.Vertexes]
        srodki.append((sum(p[0] for p in slad) / len(slad), sum(p[1] for p in slad) / len(slad)))
        slady.append(slad)
        wysokosci.append(max((podloze(v.Point)[2] for i in numery for v in sciany[i].Vertexes), key=abs))
    wzor = rodziny(srodki, slady[len(slady) // 2])
    if not wzor:
        return None
    wysokosc = median(wysokosci)
    if abs(wysokosc) > MAKS_SMUKLOSC * min(o for _, o in wzor):
        return None
    return otoczka([p for s in slady for p in s]), wzor, wysokosc


def bez_wypustek(bryla):
    """(bryła, liczba usuniętych ścian, faktury)."""
    sciany = bryla.Faces
    krawedzie, usuniete, nowe, latki, faktury = _sasiedztwo(sciany), set(), {}, [], []
    maks_pole = MAKS_POLE_WYSPY * bryla.Area
    for i, f in enumerate(sciany):
        if len(f.Wires) <= MIN_WYSP or not isinstance(f.Surface, (Part.Plane, Part.Cylinder)):
            continue
        obrys = f.OuterWire   # każdy odczyt liczy obrys od nowa, a przy setkach dziur to cała minuta
        zostaja, wyspy = [], []
        for w in f.Wires:
            if w.isSame(obrys):
                continue
            wyspa = _wyspa({j for e in w.Edges for j in krawedzie[e.hashCode()] if j != i}, i, sciany, krawedzie, maks_pole)
            if wyspa is None:
                zostaja.append(w)
            else:
                wyspy.append((w, wyspa))
        podloze = _Podloze(f)
        wzor = _wzor_wysp(podloze, wyspy, sciany) if len(wyspy) >= MIN_WYSP else None
        if wzor is None:
            continue
        nowe[i] = _bez_dziur(f, zostaja)
        usuniete.update(*(n for _, n in wyspy))
        latki.append((podloze, nowe[i], *wzor))
    if not usuniete:
        return bryla, 0, []
    wynik = _zloz([nowe.get(i, f) for i, f in enumerate(sciany) if i not in usuniete])
    for podloze, sciana, pole, wzor, wysokosc in latki:
        wynik, na_zarysie = _podnies(wynik, podloze, sciana, pole, wysokosc)
        faktury.append(podloze.faktura(pole, wzor, wysokosc, na_zarysie))
    return wynik, len(usuniete), faktury


def _podnies(bryla, podloze, sciana, pole, wysokosc):
    """(bryła z zarysem na wysokości wierzchołków, czy się udało). Wgłębienia nie zmieniają zarysu."""
    if wysokosc <= 0 or not bryla.Solids:
        return bryla, False
    try:
        wynik = bryla.fuse(_latka(podloze, sciana, pole, wysokosc))
        if len(wynik.Solids) == len(bryla.Solids) and wynik.isValid() and wynik.Volume > bryla.Volume:
            return wynik.Solids[0] if len(wynik.Solids) == 1 else wynik, True
    except (Part.OCCError, ValueError, RuntimeError):
        pass    # zostaje zarys u podstawy wypustek: różnica to ułamek milimetra
    return bryla, False


def _zloz(sciany):
    """Bryła, jeśli ściany się domykają; do samych rzutów wystarczy też ich zbiór."""
    try:
        powloka = Part.Shell(sciany)
        powloka.sewShape()
        bryla = Part.Solid(powloka)
        bryla.fix(1e-6, 1e-6, 1e-4)
        if bryla.isValid() and bryla.Volume > 0:
            return bryla
    except Exception:  # OCCT zgłasza własne błędy; zbiór ścian nadal da poprawny rzut
        pass
    return Part.makeCompound(sciany)


# ---------------------------------------------------------------- ząbki dookoła osi

def _osie(bryla):
    """[(punkt, kierunek)] osi walców i okręgów, od najczęstszej."""
    licznik, dokladne = defaultdict(int), {}
    def dodaj(srodek, kierunek):
        d = App.Vector(kierunek).normalize()
        if (round(d.x, 6), round(d.y, 6), round(d.z, 6)) < (0, 0, 0):
            d = -d
        p = srodek - d * srodek.dot(d)
        klucz = tuple(round(q, 3) + 0. for q in (*p, *d))
        licznik[klucz] += 1
        dokladne.setdefault(klucz, (p, d))     # oś z zaokrągloną składową rozrzuca ząbki o setne milimetra
    for f in bryla.Faces:
        if isinstance(f.Surface, (Part.Cylinder, Part.Cone)):
            dodaj(f.Surface.Center, f.Surface.Axis)
    for e in bryla.Edges:
        if not e.Degenerated and isinstance(e.Curve, Part.Circle):   # biegun kuli nie ma krzywej
            dodaj(e.Curve.Center, e.Curve.Axis)
    return [dokladne[k] for k, _ in sorted(licznik.items(), key=lambda q: -q[1])[:12]]


class _Zab:
    """Ściana ząbka widziana od osi: położenie środka i zasięg."""

    def __init__(self, nr, f, p0, os, x, y):
        self.nr = nr
        def walcowe(p):
            q = p - p0
            a, b = q.dot(x), q.dot(y)
            return q.dot(os), (a * a + b * b) ** .5, atan2(b, a)
        self.t, self.r, self.fi = walcowe(f.CenterOfMass)
        self.wierzcholki = []
        for v in f.Vertexes:
            t, r, fi = walcowe(v.Point)
            self.wierzcholki.append((t, r, self.fi + (fi - self.fi + pi) % (2 * pi) - pi))
        katy = [q[2] for q in self.wierzcholki] or [self.fi]
        self.od, self.do = min(katy), max(katy)


def _podobne(sciany):
    """Grupy numerów ścian tego samego rodzaju i pola."""
    klucze = defaultdict(list)
    for i, f in enumerate(sciany):
        klucze[type(f.Surface).__name__, len(f.Edges)].append((float(f.Area), i))
    for lista in klucze.values():
        lista.sort()
        grupa = [lista[0]]
        for a, b in zip(lista, lista[1:]):
            if b[0] - a[0] > 1e-3 * b[0]:
                yield [i for _, i in grupa]
                grupa = []
            grupa.append(b)
        yield [i for _, i in grupa]


def _krok_katowy(zeby):
    """Podziałka kątowa, gdy ząbki stoją na równej siatce kątów, inaczej None.

    Lewe i prawe boki ząbków to dwie siatki przesunięte względem siebie, dlatego sprawdzamy
    też co drugi kąt. Przerwa w siatce (ucho, ścięcie) psuje najwyżej pojedyncze odstępy.
    """
    katy = sorted({round(z.fi % (2 * pi), 4) for z in zeby})
    katy = [k for i, k in enumerate(katy) if i == 0 or k - katy[i - 1] > 1e-3]
    if len(katy) < MIN_ZEBOW:
        return None
    for co in (1, 2):
        luki = [b - a for a, b in zip(katy, (*katy[co:], *(k + 2 * pi for k in katy[:co])))]
        krok = median(luki)
        if sum(abs(l / krok - round(l / krok)) < .05 for l in luki) >= .85 * len(luki):
            return krok
    return None


def _podzialka_katowa(zeby, krok):
    """Kąt między sąsiednimi rowkami. Oba boki rowka dają gęstszą siatkę, dlatego liczymy same dna albo same grzbiety."""
    poziomy = defaultdict(list)
    for z in zeby:
        for t, r, fi in z.wierzcholki:
            poziomy[round(t, 2)].append((r, fi % (2 * pi)))
    poziom = max(poziomy.values(), key=len)
    srodek = (min(r for r, _ in poziom) + max(r for r, _ in poziom)) / 2
    kroki = [krok]
    for strona in ([fi for r, fi in poziom if r < srodek], [fi for r, fi in poziom if r >= srodek]):
        katy = sorted(strona)
        luki = [b - a for a, b in zip(katy, katy[1:]) if b - a > 1e-3]
        if len(luki) >= MIN_ZEBOW // 2:
            kroki.append(median(luki))
    return max(kroki)


def _pierscienie(sciany, p0, os, x, y):
    """Grupy ząbków o wspólnej osi, złączone w pasy wzdłuż osi: [([ząbki], krok kątowy)]."""
    pasy = []
    for grupa in _podobne(sciany):
        if len(grupa) < MIN_ZEBOW:
            continue
        zeby = [_Zab(i, sciany[i], p0, os, x, y) for i in grupa]
        promienie = [z.r for z in zeby]
        if min(promienie) < 1e-3 or max(promienie) - min(promienie) > 2e-3 * max(promienie):
            continue
        if any(z.do - z.od > MAKS_KAT_SCIANY for z in zeby):
            continue
        krok = _krok_katowy(zeby)
        if krok is not None:
            pasy.append((zeby, krok))
    zlaczone = []
    def dlugosc(pas):
        t = [q[0] for z in pas[0] for q in z.wierzcholki]
        return max(t) - min(t)
    for zeby, krok in sorted(pasy, key=dlugosc, reverse=True):    # od najdłuższych: krótkie ścianki faz dołączą do nich
        t = [q[0] for z in zeby for q in z.wierzcholki]
        for pas in zlaczone:
            if min(t) < pas[3] - 1e-6 and max(t) > pas[2] + 1e-6:
                pas[0].extend(zeby)
                pas[2], pas[3] = min(pas[2], min(t)), max(pas[3], max(t))
                break
        else:
            zlaczone.append([list(zeby), krok, min(t), max(t)])
    return zlaczone


def _do_konca_fazy(profil, sciany, p0, os):
    """Rowek płytszy od fazy kończy się w jej połowie. Zarys prowadzimy do końca fazy, inaczej zostałyby z niej dwie."""
    if len(profil) < 3:
        return profil
    okregi = set()
    for f in sciany:
        for e in f.Edges:
            if not e.Degenerated and isinstance(e.Curve, Part.Circle) and abs(e.Curve.Axis.dot(os)) > 1 - 1e-6:
                q = e.Curve.Center - p0
                if (q - os * q.dot(os)).Length < 1e-3:
                    okregi.add((q.dot(os), e.Curve.Radius))
    def przedluz(koniec, sasiad):
        skos = (koniec[1] - sasiad[1]) / (koniec[0] - sasiad[0])
        for t, r in okregi:
            poza = (t - koniec[0]) * (koniec[0] - sasiad[0]) > 0 and abs(t - koniec[0]) < 2 * abs(koniec[0] - sasiad[0])
            if skos and poza and abs(koniec[1] + skos * (t - koniec[0]) - r) < 2e-3:
                return t, r
        return koniec
    return przedluz(profil[0], profil[1]), *profil[1:-1], przedluz(profil[-1], profil[-2])


def _luki(zeby, krok):
    """Przedziały kątów zajęte przez ząbki. Jeden pełny, gdy przerwy są tylko między ząbkami."""
    czesci = sorted((z.od % (2 * pi), z.od % (2 * pi) + z.do - z.od) for z in zeby)
    wynik = [list(czesci[0])]
    for a, b in czesci[1:]:
        if a - wynik[-1][1] <= 1.2 * krok:
            wynik[-1][1] = max(wynik[-1][1], b)
        else:
            wynik.append([a, b])
    if len(wynik) > 1 and wynik[0][0] + 2 * pi - wynik[-1][1] <= 1.2 * krok:
        wynik[0][0] = wynik.pop()[0] - 2 * pi
    if len(wynik) == 1 and wynik[0][1] - wynik[0][0] >= 2 * pi - 1.2 * krok:
        return [(0., 2 * pi)]
    return [tuple(p) for p in wynik]


def _wzor_zebow(zeby, zarys, zalamania, prog, krok, R):
    """Rodziny linii w rozwinięciu walca o promieniu R, wyznaczone z wierzchołków ząbków.

    Wierzchołki tylko na końcach pasa to grzbiety biegnące przez całą szerokość: molet prosty
    albo skośny. Wierzchołki także w środku pasa (poza załamaniem zarysu na fazie) tworzą siatkę moletu krzyżowego.
    """
    szczyty = {(round(t, 3), round(fi % (2 * pi) * R, 2)) for z in zeby for t, r, fi in z.wierzcholki if r > zarys(t) - prog}
    poziomy = sorted({t for t, _ in szczyty})
    if sum(all(abs(t - z) > .02 for z in (poziomy[0], poziomy[-1], *zalamania)) for t, _ in szczyty) > MIN_ZEBOW:
        return rodziny(sorted(szczyty), ((0., 0.), (0., 1.), (1., 0.), (1., 1.)))
    grzbiety = []
    for z in zeby:
        gora = [q for q in z.wierzcholki if q[1] > zarys(q[0]) - prog]
        if len(gora) > 1:
            a, b = min(gora), max(gora)
            # Po każdej stronie pasa bierzemy wierzchołek najbliższy środka ząbka, inaczej przekątna udaje skos.
            a = min((q for q in gora if q[0] - a[0] < 1e-3), key=lambda q: abs(q[2] - z.fi))
            b = min((q for q in gora if b[0] - q[0] < 1e-3), key=lambda q: abs(q[2] - z.fi))
            grzbiety.append((b[0] - a[0], (b[2] - a[2]) * R))
    if not grzbiety:
        return ()
    dt, dy = max(grzbiety)
    kat = atan2(dy, dt) if abs(dy) > 1.05 * krok * R else 0.
    return ((round(degrees(kat), 2), krok * R * cos(kat)),)


def _pierscien(p0, os, x, y, profil, r_wewn, luk):
    """Bryła obrotowa pod zarysem profilu, na wycinku kąta."""
    def punkt(t, r):
        return p0 + os * t + (x * cos(luk[0]) + y * sin(luk[0])) * r
    rogi = [punkt(profil[0][0], r_wewn), *(punkt(t, r) for t, r in profil), punkt(profil[-1][0], r_wewn)]
    return Part.Face(Part.makePolygon([*rogi, rogi[0]])).revolve(p0, os, (luk[1] - luk[0]) * 180 / pi)


def _otwory_w_pasie(sciany, p0, os, r_wewn, R):
    """Otwory wchodzące z boku przez molet, na przykład pod wkręt dociskowy. Pierścień by je zasłonił."""
    wynik = []
    for f in sciany:
        s = f.Surface
        if not isinstance(s, Part.Cylinder) or abs(s.Axis.dot(os)) > .9:
            continue
        u0, u1, v0, v1 = f.ParameterRange
        p, n = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2), f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        kier = App.Vector(s.Axis).normalize()
        if (p - s.Center - kier * (p - s.Center).dot(kier)).dot(n) > 0:
            continue
        def od_osi(q):
            w = q - p0
            return (w - os * w.dot(os)).Length
        konce = sorted((s.Center + kier * v for v in (v0, v1)), key=od_osi)
        if od_osi(konce[1]) + s.Radius < r_wewn or od_osi(konce[1]) > 1.2 * R:
            continue
        zwrot = (konce[1] - konce[0]).normalize()
        wynik.append(Part.makeCylinder(s.Radius, (konce[1] - konce[0]).Length + R, konce[0], zwrot))
    return wynik


def _wygladz(bryla, sciany, p0, os, x, y, profil, r_wewn, luki):
    """Bryła z pierścieniem o zadanym profilu w miejscu ząbków albo None."""
    R = max(r for _, r in profil)
    nad = ((profil[0][0], R + 1), (profil[-1][0], R + 1))
    pierscienie = [_pierscien(p0, os, x, y, profil, r_wewn, luk) for luk in luki]
    otwory = _otwory_w_pasie(sciany, p0, os, r_wewn, R)
    if otwory:
        pierscienie = [q.cut(otwory) for q in pierscienie]

    def z_wycieciem():
        # Dokładanie wprost na paski między rowkami zostawia pocięte stożki faz, dlatego najpierw wycinamy.
        return bryla.cut([_pierscien(p0, os, x, y, nad, r_wewn, luk) for luk in luki]).fuse(pierscienie)
    for sposob in (z_wycieciem, lambda: bryla.fuse(pierscienie)):
        try:
            wynik = sposob().removeSplitter()
        except (Part.OCCError, ValueError, RuntimeError):
            continue
        przyrost = wynik.Volume - bryla.Volume
        if (len(wynik.Solids) == 1 and wynik.isValid() and len(wynik.Faces) < len(sciany)
                and 0 < przyrost <= sum(q.Volume for q in pierscienie)):
            return wynik
    return None


def _bez_pasa(bryla, sciany, pas, p0, os, x, y):
    """(bryła, faktura) bez jednego pasa ząbków albo None."""
    zeby, krok = pas[:2]
    punkty = [(t, r) for z in zeby for t, r, _ in z.wierzcholki]
    profil = _do_konca_fazy(zarys_gorny(punkty), sciany, p0, os)
    if len(profil) < 2:
        return None
    R = max(r for _, r in profil)
    krok = _podzialka_katowa(zeby, krok)
    luki = _luki(zeby, krok)
    f = Faktura(OBROT, _k(p0), _k(os), _k(x), _k(y),
                tuple(((profil[0][0], a * R), (profil[-1][0], a * R), (profil[-1][0], b * R), (profil[0][0], b * R)) for a, b in luki),
                (), 0., R, profil)
    # Rowek V ma wierzchołki tylko na fazach, gdzie zarys też jest niski; środek jego boku leży w połowie głębokości.
    glebokosc = max(max(f.r(t) - r for t, r in punkty),
                    min(R - min(r for _, r in punkty), 2 * max(f.r(z.t) - z.r for z in zeby)))
    if not 1e-3 < glebokosc <= .15 * R:
        return None
    wzor = _wzor_zebow(zeby, f.r, [t for t, _ in profil], .1 * glebokosc, krok, R)
    if not wzor or glebokosc > MAKS_SMUKLOSC_ZEBA * max(o for _, o in wzor) or max(o for _, o in wzor) > MAKS_PODZIALKA:
        return None
    r_wewn = min(r for _, r in (*punkty, *profil)) - .2 * glebokosc
    t, fi = (profil[0][0] + profil[-1][0]) / 2, (luki[0][0] + luki[0][1]) / 2
    if not bryla.isInside(p0 + os * t + (x * cos(fi) + y * sin(fi)) * r_wewn, 1e-6, True):
        return None    # ząbki wewnątrz otworu: zarys leży po drugiej stronie, zostają bez zmian
    wynik = _wygladz(bryla, sciany, p0, os, x, y, profil, r_wewn, luki)
    if wynik is None:
        return None
    return wynik.Solids[0], replace(f, wysokosc=glebokosc, rodziny=wzor)


def bez_zebow(bryla):
    """(bryła, liczba usuniętych ścian, faktury) dla moletu dookoła osi."""
    poczatek, faktury = len(bryla.Faces), []
    if poczatek < 2 * MIN_ZEBOW:
        return bryla, 0, []
    for p0, os in _osie(bryla):
        x = _poprzeczny(os)
        y = os.cross(x)
        sciany = bryla.Faces
        for pas in _pierscienie(sciany, p0, os, x, y):
            wynik = _bez_pasa(bryla, sciany, pas, p0, os, x, y)
            if wynik is not None:
                bryla = wynik[0]
                sciany = bryla.Faces
                faktury.append(wynik[1])
    return bryla, max(0, poczatek - len(bryla.Faces)), faktury


# ---------------------------------------------------------------- całość

def uprosc_bryle(bryla):
    wynik, n, faktury = bez_wypustek(bryla)
    if not wynik.Solids:
        return wynik, n, faktury
    wynik, m, kolejne = bez_zebow(wynik)
    return wynik, n + m, [*faktury, *kolejne]


def uprosc(ksztalt):
    """(kształt, liczba usuniętych ścian, faktury) dla części albo zespołu."""
    from rt_siatka_cad import siatki
    bryly = ksztalt.Solids
    if not bryly:
        return ksztalt, 0, []
    tarcze = siatki(bryly)
    zastapione = {i for _, _, numery in tarcze for i in numery}
    wyniki = [uprosc_bryle(b) for i, b in enumerate(bryly) if i not in zastapione]
    for tarcza, faktury, numery in tarcze:
        wyniki.append((tarcza, sum(len(bryly[i].Faces) for i in numery) - len(tarcza.Faces), faktury))
    usuniete = sum(n for _, n, _ in wyniki)
    if not usuniete:
        return ksztalt, 0, []
    czesci = [s for s, _, _ in wyniki]
    return (czesci[0] if len(czesci) == 1 else Part.makeCompound(czesci)), usuniete, [replace(f, bryla=i) for i, (_, _, fs) in enumerate(wyniki) for f in fs]
