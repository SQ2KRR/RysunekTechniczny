"""Modelowany gwint zewnętrzny: rozpoznanie z helisy i umowny rysunek według PN-EN ISO 6410-1.

Prawdziwe zwoje są na rysunku wykonawczym podwójnie złe: norma każe rysować gładki walec
z cienką linią rdzenia, a TechDraw liczy jeden rzut dziesięciu zwojów ponad 100 s.
Dlatego rysunek powstaje z ukrytej kopii z gładkim czopem. Kopia ma odnośnik do części
i przelicza się razem z nią.
"""
from dataclasses import dataclass
from math import atan2, isfinite, pi, tan

from rt_jezyk import tr

PROBKI = 48
PROBEK_NA_ZWOJ = 12      # rzadsze próbki długiej helisy dałyby fałszywy skok
MIN_ZWOJU = .4            # krótszy łuk to ślad fazy, nie zwój
ODCHYLKA = .02            # mm: odstępstwo krawędzi od idealnej helisy
MARGINES = .01            # mm: płaszczyzny cięcia tuż poza ostatnim zwojem
ZAPAS_SREDNICY = .45      # mm: tolerancja i luz do druku zmniejszają średnicę zewnętrzną
WLASNOSC = 'RTCzescZrodlowa'


@dataclass(frozen=True)
class GwintZewnetrzny:
    os: object            # rt_rozpoznanie_cech.Os
    zakres: tuple         # (od, do) wzdłuż osi, mm
    srednica: float       # zmierzona średnica zewnętrzna
    rdzen: float
    skok: float
    lewy: bool
    oznaczenie: str = ''  # 'M16', 'Tr20x4'; puste, gdy nie wiadomo

    @property
    def dlugosc(self):
        return self.zakres[1] - self.zakres[0]


# ---------------------------------------------------------------- rozpoznanie

def dopasuj_helise(t, katy, promienie):
    """(skok ze znakiem, promień) próbek na helisie albo None. Kąty w radianach, już rozwinięte."""
    obrot = katy[-1] - katy[0]
    if abs(obrot) < MIN_ZWOJU * 2 * pi:
        return None
    na_radian = (t[-1] - t[0]) / obrot
    if abs(na_radian) * 2 * pi < .05:
        return None
    odchylki = (abs(a - t[0] - na_radian * (k - katy[0])) for a, k in zip(t, katy))
    if max(odchylki) > ODCHYLKA or max(promienie) - min(promienie) > ODCHYLKA:
        return None
    return na_radian * 2 * pi, sum(promienie) / len(promienie)


def rozwin(katy):
    wynik = [katy[0]]
    for k in katy[1:]:
        krok = (k - wynik[-1] + pi) % (2 * pi) - pi
        wynik.append(wynik[-1] + krok)
    return wynik


def oznaczenie_metryczne(srednica, skok, lewy=False):
    """M z najbliższej średnicy nominalnej. Sam zmierzony skok musi się zgadzać z podanym."""
    from rt_dane_gwintow import SKOKI_ZWYKLE
    from rt_rozpoznanie_cech import liczba
    kandydaci = [d for d in SKOKI_ZWYKLE if -.02 <= d - srednica <= ZAPAS_SREDNICY and skok <= SKOKI_ZWYKLE[d] + .01]
    if not kandydaci:
        return ''
    d = min(kandydaci, key=lambda d: abs(d - srednica))
    zwykly = abs(SKOKI_ZWYKLE[d] - skok) <= .01
    return f'M{liczba(d)}' + ('' if zwykly else f' × {liczba(skok)}') + (' LH' if lewy else '')


def oznaczenie_z_pomiaru(srednica, skok, lewy=False):
    """Metryczne albo calowe, zależnie od tego, do którego skoku pomiar pasuje dokładnie."""
    from rt_dane_gwintow import SKOKI_ZWYKLE
    from rt_gwinty_calowe import ODCHYLKA_SKOKU, dopasuj
    metryczne = oznaczenie_metryczne(srednica, skok, lewy)
    okragly = abs(skok * 20 - round(skok * 20)) < 20 * ODCHYLKA_SKOKU or any(abs(skok - p) < ODCHYLKA_SKOKU for p in SKOKI_ZWYKLE.values())
    if metryczne and okragly:
        return metryczne
    calowe = dopasuj(srednica, skok, ZAPAS_SREDNICY)
    return calowe + (' LH' if lewy else '') if calowe else metryczne


def _uklad_osi(os):
    from rt_rozpoznanie_cech import _cross, _norm
    pomoc = (1, 0, 0) if abs(os.kierunek[0]) < .9 else (0, 1, 0)
    x = _norm(_cross(os.kierunek, pomoc))
    return x, _cross(os.kierunek, x)


def _helisa_krawedzi(e, os, x, y):
    from rt_rozpoznanie_cech import _dot, _v
    try:
        zwojow = e.Length / (2 * pi * max(os.odleglosc(_v(e.Vertexes[0].Point)), .1))
        punkty = [_v(p) for p in e.discretize(max(PROBKI, int(PROBEK_NA_ZWOJ * zwojow)))]
    except Exception:  # OCCT nie dzieli krawędzi zdegenerowanych; taka krawędź nie jest zwojem
        return None
    katy, t = [], []
    for p in punkty:
        a = os.rzut(p)
        q = tuple(b - c for b, c in zip(p, os.punkt_na(a)))
        t.append(a)
        katy.append(atan2(_dot(q, y), _dot(q, x)))
    h = dopasuj_helise(t, rozwin(katy), [os.odleglosc(p) for p in punkty])
    return None if h is None else (*h, min(t), max(t))


def _oznaczenie_z_modelu(zrodlo, srednica, skok):
    """Rozmiar zapisany przez dodatek Gwintownik; jest pewniejszy niż pomiar bryły."""
    kolejka, znane = [zrodlo], set()
    while kolejka and len(znane) < 500:
        o = kolejka.pop(0)
        if o is None or o.Name in znane:
            continue
        znane.add(o.Name)
        kolejka.extend([*(getattr(o, 'Group', ()) or ()), *(getattr(o, 'OutList', ()) or ())])
        if not all(n in o.PropertiesList for n in ('Rodzina', 'Rozmiar', 'DlugoscGwintu', 'LuzPromieniowy')):
            continue
        pasuje = oznaczenie_metryczne(srednica, skok, bool(o.Lewy))
        rozmiar = str(o.Rozmiar).strip()
        if not pasuje or not rozmiar.startswith('M'):
            return rozmiar + (' LH' if o.Lewy else '')
        return pasuje
    return ''


def plaszczyzny_osiowe(ksztalt, os):
    """Położenia czół, odsadzeń i ścianek podcięć wzdłuż osi."""
    import Part
    from rt_rozpoznanie_cech import _dot, _v
    return [os.rzut(_v(f.Surface.Position)) for f in ksztalt.Faces
            if isinstance(f.Surface, Part.Plane) and abs(abs(_dot(_v(f.Surface.Axis), os.kierunek)) - 1) < 1e-6]


def _do_plaszczyzny(ksztalt, os, t):
    """Zwój kończy się o setne przed podcięciem; na rysunku liczy się płaszczyzna podcięcia."""
    bliski = min(plaszczyzny_osiowe(ksztalt, os), key=lambda p: abs(p - t), default=t)
    return bliski if abs(bliski - t) < .1 else t


def wykryj(zrodlo, ksztalt):
    """Gwint zewnętrzny na osi głównej części albo None."""
    import Part
    from rt_rozpoznanie_cech import Rozpoznanie
    proste = (Part.Plane, Part.Cylinder, Part.Cone, Part.Toroid, Part.Sphere)
    if all(isinstance(f.Surface, proste) for f in ksztalt.Faces):
        return None
    r = Rozpoznanie(ksztalt)
    os = r.os_glowna()
    if os is None:
        return None
    x, y = _uklad_osi(os)
    krzywe = [e for f in ksztalt.Faces if not isinstance(f.Surface, proste) for e in f.Edges
              if not isinstance(e.Curve, (Part.Line, Part.LineSegment, Part.Circle))]
    helisy = [h for h in (_helisa_krawedzi(e, os, x, y) for e in krzywe) if h]
    if len(helisy) < 2:
        return None
    skok = max((h[0] for h in helisy), key=lambda s: sum(abs(s - h[0]) < .01 for h in helisy))
    helisy = [h for h in helisy if abs(h[0] - skok) < .01]
    promien, rdzen = max(h[1] for h in helisy), min(h[1] for h in helisy)
    if promien - rdzen < .2 * abs(skok):
        return None
    srodek = (min(h[2] for h in helisy) + max(h[3] for h in helisy)) / 2
    tuz_pod = tuple(a + b * (rdzen - .1 * abs(skok)) for a, b in zip(os.punkt_na(srodek), x))
    if not r.probnik.wewnatrz(tuz_pod):
        return None    # zwoje w otworze
    od, do = _zakres_zwojow(ksztalt, os, [*(h[2] for h in helisy), *(h[3] for h in helisy)])
    od, do = (_do_plaszczyzny(ksztalt, os, t) for t in (od, do))
    lewy = skok < 0
    nazwa = _oznaczenie_z_modelu(zrodlo, 2 * promien, abs(skok)) or oznaczenie_z_pomiaru(2 * promien, abs(skok), lewy)
    return GwintZewnetrzny(os, (od, do), round(2 * promien, 4), round(2 * rdzen, 4), round(abs(skok), 3), lewy, nazwa)


def _zakres_zwojow(ksztalt, os, polozenia):
    """Zwoje dochodzące do czoła kończą się na fazie, ale gwint sięga czoła."""
    from rt_rozpoznanie_cech import _v
    konce = [os.rzut(_v(v.Point)) for v in ksztalt.Vertexes]
    od, do = min(polozenia), max(polozenia)
    dopuszczalne = 1.5 * max(1., (do - od) / 10)
    if od - min(konce) < dopuszczalne:
        od = min(konce)
    if max(konce) - do < dopuszczalne:
        do = max(konce)
    return od, do


# ---------------------------------------------------------------- umowna bryła

def _walec(os, r, od, do):
    import FreeCAD as App
    import Part
    return Part.makeCylinder(r, do - od, App.Vector(*os.punkt_na(od)), App.Vector(*os.kierunek))


def _czop(ksztalt, g, od, do):
    """Gładki czop z zachowanymi fazami czołowymi."""
    import FreeCAD as App
    import Part
    from rt_rozpoznanie_cech import Os, _kanon, _v, ta_sama_os, zakres_osiowy
    r = g.srednica / 2
    czop = _walec(g.os, r, od, do)
    for f in ksztalt.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cone) or not ta_sama_os(Os(_v(s.Apex), _kanon(_v(s.Axis))), g.os):
            continue
        a, b = zakres_osiowy(f, g.os)
        if a < od - MARGINES or b > do + MARGINES or min(a - od, do - b) > MARGINES:
            continue
        wierzch, nachylenie = g.os.rzut(_v(s.Apex)), tan(abs(float(s.SemiAngle)))
        przy_czole, znak = (od, 1) if a - od <= do - b else (do, -1)
        maly = abs(przy_czole - wierzch) * nachylenie
        dlugosc = (r - maly) / nachylenie
        if not 0 < maly < r or not isfinite(dlugosc) or dlugosc > do - od:
            continue
        kierunek = App.Vector(*g.os.kierunek) * znak
        poczatek = App.Vector(*g.os.punkt_na(przy_czole))
        pierscien = Part.makeCylinder(r + 1, dlugosc, poczatek, kierunek)
        czop = czop.cut(pierscien.cut(Part.makeCone(maly, r, dlugosc, poczatek, kierunek)))
    return czop


def _caly_czop(ksztalt, g, od, do):
    """Gładki odcinek obok gwintu budujemy razem z nim: sklejony walec miałby widoczny szew."""
    import Part
    from rt_rozpoznanie_cech import Os, _kanon, _v, ta_sama_os, zakres_osiowy
    for f in ksztalt.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cylinder) or abs(s.Radius - g.srednica / 2) > 1e-3 or not ta_sama_os(Os(_v(s.Center), _kanon(_v(s.Axis))), g.os):
            continue
        a, b = zakres_osiowy(f, g.os)
        for nowe in ((a, od), (do, b)):
            if nowe[0] < nowe[1] - MARGINES and _walec(g.os, g.srednica / 2, *nowe).cut(ksztalt).Volume < 1e-3:
                od, do = min(od, nowe[0]), max(do, nowe[1])
    return od, do


def uprosc(ksztalt, g):
    """Bryła z gładkim czopem zamiast zwojów. ValueError, gdy na odcinku gwintu jest coś jeszcze."""
    b = ksztalt.BoundBox
    daleko = b.DiagonalLength + 1
    konce = [g.os.rzut((v.Point.x, v.Point.y, v.Point.z)) for v in ksztalt.Vertexes]
    # Przy płaszczyźnie podcięcia zapas zostawiłby cienki fałszywy schodek.
    plaskie = plaszczyzny_osiowe(ksztalt, g.os)
    zapas = [0. if any(abs(t - p) < 1e-6 for p in plaskie) else MARGINES for t in g.zakres]
    od, do = max(g.zakres[0] - zapas[0], min(konce)), min(g.zakres[1] + zapas[1], max(konce))
    od, do = _caly_czop(ksztalt, g, od, do)
    pas = _walec(g.os, daleko, od, do)
    wycinek = ksztalt.common(pas)
    if wycinek.cut(_walec(g.os, g.srednica / 2 + .02, od, do)).Volume > 1e-3:
        raise ValueError('Na odcinku gwintu część jest grubsza od gwintu.')
    rdzen = _walec(g.os, g.rdzen / 2 * .97, od, do)
    czop = _czop(ksztalt, g, od, do)
    wnetrze = rdzen.common(czop).cut(ksztalt)
    if wnetrze.Volume > 1e-3:
        skorka = _walec(g.os, g.rdzen / 2 * .96, od, do).cut(_walec(g.os, g.rdzen / 2 * .9, od, do)).common(czop)
        if skorka.cut(ksztalt).Volume > 1e-3:
            raise ValueError('Gwint przecina otwór poprzeczny albo rowek.')
        czop = czop.cut(wnetrze)
    wynik = ksztalt.cut(pas).fuse(czop).removeSplitter()
    if wynik.isNull() or not wynik.isValid() or len(wynik.Solids) != 1:
        raise ValueError('Nie udało się zbudować gładkiego czopu.')
    if not ksztalt.Volume < wynik.Volume <= ksztalt.Volume + pi * g.srednica ** 2 / 4 * (do - od):
        raise ValueError('Gładki czop ma nieprawidłową objętość.')
    return wynik


# ---------------------------------------------------------------- ukryta kopia

class CzescUmowna:
    """Kopia do rysunku. Przelicza się po zmianie części, więc rysunek nadąża za modelem."""

    def __init__(self, obj, zrodlo):
        obj.addProperty('App::PropertyLink', WLASNOSC, 'Rysunek techniczny', tr('Część, z której powstaje rysunek'))
        setattr(obj, WLASNOSC, zrodlo)
        obj.setEditorMode(WLASNOSC, 1)
        obj.Proxy = self

    def execute(self, obj):
        from rt_bryla import ksztalt_globalny
        zrodlo = getattr(obj, WLASNOSC)
        ksztalt = ksztalt_globalny(zrodlo)
        obj.Shape = umowny(zrodlo, ksztalt)[0]

    def dumps(self):
        return None

    def loads(self, stan):
        pass


def czesc_zrodlowa(obiekt):
    """Prawdziwa część dla ukrytej kopii; inne obiekty bez zmian."""
    return getattr(obiekt, WLASNOSC, None) or obiekt


def umowny(zrodlo, ksztalt):
    """(bryła bez zwojów, oznaczenia gwintów). Bez gwintów wraca ta sama bryła i pusta lista."""
    from rt_gwint_wewnetrzny import gwinty_ksztaltu, uprosc as wygladz_otwory
    g, w_otworach = wykryj(zrodlo, ksztalt), gwinty_ksztaltu(ksztalt)
    opisy = [q.oznaczenie or f'M{q.srednica:g}' for q in (*([g] if g else ()), *w_otworach)]
    gladki = uprosc(ksztalt, g) if g else ksztalt
    return (wygladz_otwory(gladki, w_otworach) if w_otworach else gladki), opisy


def do_rysunku(zrodlo):
    """(obiekt do rzutowania, uwagi). Część bez modelowanego gwintu wraca bez zmian."""
    from rt_bryla import ksztalt_globalny
    if WLASNOSC in zrodlo.PropertiesList:
        return zrodlo, []
    try:
        _, opisy = umowny(zrodlo, ksztalt_globalny(zrodlo))
    except Exception as e:  # OCCT zgłasza własne typy błędów; rysunek ma wtedy powstać z prawdziwych zwojów
        return zrodlo, [f'Gwint narysowano ze zwojami: {e}']
    if not opisy:
        return zrodlo, []
    doc = zrodlo.Document
    gotowa = next((o for o in doc.Objects if getattr(o, WLASNOSC, None) is not None
                   and getattr(o, WLASNOSC).Name == zrodlo.Name), None)
    if gotowa is not None:
        return gotowa, []
    doc.openTransaction(tr('Umowny rysunek gwintu'))
    try:
        kopia = doc.addObject('Part::FeaturePython', 'CzescDoRysunku')
        CzescUmowna(kopia, zrodlo)
        kopia.Label = tr('Do rysunku') + ' – ' + zrodlo.Label
        if kopia.ViewObject is not None:
            kopia.ViewObject.Proxy = 0
            kopia.ViewObject.Visibility = False
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return kopia, ['Gwint modelowany narysowano umownie według PN-EN ISO 6410-1.']


def gwint_obiektu(obiekt):
    """Gwint zewnętrzny części, także gdy rysujemy jej kopię z gładkim czopem."""
    from rt_bryla import ksztalt_globalny
    zrodlo = czesc_zrodlowa(obiekt)
    return wykryj(zrodlo, ksztalt_globalny(zrodlo)) if zrodlo is not obiekt else None


# ---------------------------------------------------------------- rysunek umowny

def linie_rdzenia(u, g):
    """Cienkie linie rdzenia i gruba linia końca gwintu w rzucie z boku: (cienkie, grube)."""
    from rt_rozpoznanie_cech import _cross, _dot, _norm
    if abs(_dot(u.d, g.os.kierunek)) > 1e-4:
        return [], []
    bok = _norm(_cross(u.d, g.os.kierunek))

    def p(t, r):
        return u.rzut(tuple(a + r * b for a, b in zip(g.os.punkt_na(t), bok)))
    od, do = g.zakres
    cienkie = [(p(od, z * g.rdzen / 2), p(do, z * g.rdzen / 2)) for z in (1, -1)]
    return cienkie, [(p(t, g.srednica / 2), p(t, -g.srednica / 2)) for t in g.zakres]


def _na_krawedzi(u, odcinek):
    """Koniec gwintu na czole lub odsadzeniu ma już własną krawędź."""
    from math import dist
    a, b = odcinek
    os = 0 if abs(a[0] - b[0]) < 1e-6 else 1
    return any(abs(p[os] - a[os]) < .05 and abs(q[os] - a[os]) < .05 and dist(p, q) > .3 * dist(a, b)
               for p, q in u.odcinki())


def narysuj(page, widoki, g):
    """Linie gwintu we wszystkich rzutach, które go pokazują."""
    from rt_izometria import pomocnicza
    from rt_objasnienia_cad import Uklad, linie_kosmetyczne, luk_kosmetyczny, widoczny_okrag
    from rt_rozpoznanie_cech import _dot
    for v in widoki:
        if pomocnicza(v):
            continue
        u = Uklad(v)
        cienkie, grube = linie_rdzenia(u, g)
        linie_kosmetyczne(v, cienkie, .25)
        linie_kosmetyczne(v, [o for o in grube if not _na_krawedzi(u, o)], .5)
        if abs(abs(_dot(u.d, g.os.kierunek)) - 1) > 1e-4 or v.isDerivedFrom('TechDraw::DrawViewSection'):
            continue
        blizszy = max(g.zakres, key=lambda t: u.glebia(g.os.punkt_na(t)))
        srodek = widoczny_okrag(u, g.os.punkt_na(blizszy), g.srednica / 2)
        if srodek is not None:
            luk_kosmetyczny(v, srodek, g.rdzen / 2, 90., 360.)


def oznacz(page, widoki, g, nowe):
    """Średnica czopu z gwintem dostaje oznaczenie M; drugi taki sam wymiar jest zbędny."""
    from rt_gwinty import ustaw_oznaczenie
    from rt_rozpoznanie_cech import liczba
    from rt_warsztat import wymiary_widoku
    pasujace = [d for v in widoki for d in wymiary_widoku(v)
                if d.Name in nowe and str(d.FormatSpec).startswith('Ø') and abs(float(d.getRawValue()) - g.srednica) < 1e-3]
    if not g.oznaczenie:
        return [f'Gwint Ø{liczba(g.srednica)} o skoku {liczba(g.skok)} nie pasuje do gwintów metrycznych ani calowych UNC, UNF i UNEF. Opisz go ręcznie.']
    if not pasujace:
        return [f'Gwint {g.oznaczenie}: brak wymiaru średnicy do opisania. Dodaj oznaczenie ręcznie.']
    ustaw_oznaczenie(pasujace[0], g.oznaczenie)
    for d in pasujace[1:]:
        page.removeView(d)
        page.Document.removeObject(d.Name)
    return [f'Gwint {g.oznaczenie}, długość {liczba(g.dlugosc)}. Odczytano ze zwojów modelu; klasę tolerancji podaj sam.']
