"""Modelowany gwint w otworze: rozpoznanie ze zwojów i gładki otwór do rysunku według PN-EN ISO 6410-1.

Średnica nominalna to dno bruzdy, a nie otwór, więc szukamy największej helisy, za którą jest materiał.
Resztę rysuje ta sama droga co przy gwincie z operacji Hole: cienki łuk, cienkie linie i odnośnik.
"""
from dataclasses import dataclass
from math import pi, tan

from rt_gwint_zewnetrzny import MARGINES, ODCHYLKA, _helisa_krawedzi, _uklad_osi, plaszczyzny_osiowe

NADMIAR_SREDNICY = .6     # mm: luz do druku powiększa bruzdę w otworze
NIEDOMIAR_SREDNICY = .3
MIN_HELIS = 2


@dataclass(frozen=True)
class GwintWewnetrzny:
    os: object
    zakres: tuple
    srednica: float       # nominalna, gdy pasuje do tablic; inaczej zmierzona
    zmierzona: float
    rdzen: float
    skok: float
    lewy: bool
    oznaczenie: str = ''  # tylko calowy; metryczny składa się z liczb


def nominalna(srednica, skok):
    """(średnica nominalna, oznaczenie calowe) albo None. Metryczny ma pierwszeństwo, gdy skok jest metryczny."""
    from rt_dane_gwintow import SKOKI_ZWYKLE
    from rt_gwinty_calowe import ODCHYLKA_SKOKU, SZEREGI, dane, zapis
    okragly = abs(skok * 20 - round(skok * 20)) < 20 * ODCHYLKA_SKOKU or any(abs(skok - p) < ODCHYLKA_SKOKU for p in SKOKI_ZWYKLE.values())
    metryczne = [d for d in SKOKI_ZWYKLE if -NIEDOMIAR_SREDNICY <= srednica - d <= NADMIAR_SREDNICY and skok <= SKOKI_ZWYKLE[d] + .01]
    if metryczne and okragly:
        return min(metryczne, key=lambda d: abs(d - srednica)), ''
    calowe = [(abs(dane(r, s)[0] - srednica), dane(r, s)[0], zapis(r, s)) for s in SZEREGI for r in SZEREGI[s]
              if abs(dane(r, s)[1] - skok) <= ODCHYLKA_SKOKU and -NIEDOMIAR_SREDNICY <= srednica - dane(r, s)[0] <= NADMIAR_SREDNICY]
    return min(calowe)[1:] if calowe else None


def _osie(ksztalt, r):
    """Osie, na których może leżeć gwint: otwory i okrągłe krawędzie, bo zwoje potrafią zająć całą ściankę otworu."""
    import Part
    from rt_rozpoznanie_cech import Os, _kanon, _v, ta_sama_os
    kandydaci = [w['os'] for w in r.walce() if w['strona'] == 'wewnetrzna']
    kandydaci += [Os(_v(e.Curve.Center), _kanon(_v(e.Curve.Axis))) for e in ksztalt.Edges if isinstance(e.Curve, Part.Circle)]
    wynik = []
    for os in kandydaci:
        if not any(ta_sama_os(os, o) for o in wynik):
            wynik.append(os)
    return wynik


def _zakres(ksztalt, os, helisy, skok):
    """Zwoje kończą się na fazie wlotu, ale gwint sięga płaszczyzny części."""
    od, do = min(h[2] for h in helisy), max(h[3] for h in helisy)
    plaskie = plaszczyzny_osiowe(ksztalt, os)
    return (max((p for p in plaskie if od - 1.5 * skok <= p <= od + .1), default=od),
            min((p for p in plaskie if do - .1 <= p <= do + 1.5 * skok), default=do))


def wykryj(ksztalt):
    """[GwintWewnetrzny] ze zwojami wyciętymi w bryle."""
    import Part
    from rt_rozpoznanie_cech import Rozpoznanie, _v
    proste = (Part.Plane, Part.Cylinder, Part.Cone, Part.Toroid, Part.Sphere)
    krzywe = [e for f in ksztalt.Faces if not isinstance(f.Surface, proste) for e in f.Edges
              if not isinstance(e.Curve, (Part.Line, Part.LineSegment, Part.Circle))]
    krzywe = [(e, (_v(e.Vertexes[0].Point), _v(e.Vertexes[-1].Point))) for e in krzywe if len(e.Vertexes) > 1]
    if len(krzywe) < MIN_HELIS:
        return []
    r, wynik = Rozpoznanie(ksztalt), []
    for os in _osie(ksztalt, r):
        g = _gwint_na_osi(ksztalt, r, os, krzywe)
        if g is not None:
            wynik.append(g)
    return wynik


def _wokol_osi(os, konce):
    """Tanie sito przed próbkowaniem krawędzi: helisa zaczyna się i kończy tak samo daleko od osi, ale na innej wysokości."""
    a, b = konce
    return abs(os.odleglosc(a) - os.odleglosc(b)) < ODCHYLKA and abs(os.rzut(a) - os.rzut(b)) > ODCHYLKA


def _gwint_na_osi(ksztalt, r, os, krzywe):
    x, y = _uklad_osi(os)
    helisy = [h for h in (_helisa_krawedzi(e, os, x, y) for e, konce in krzywe if _wokol_osi(os, konce)) if h]
    if len(helisy) < MIN_HELIS:
        return None
    skok = max((h[0] for h in helisy), key=lambda s: sum(abs(s - h[0]) < .01 for h in helisy))
    helisy = [h for h in helisy if abs(h[0] - skok) < .01]
    promien, rdzen = max(h[1] for h in helisy), min(h[1] for h in helisy)
    if promien - rdzen < .2 * abs(skok):
        return None
    zakres = _zakres(ksztalt, os, helisy, abs(skok))
    srodek = os.punkt_na(sum(zakres) / 2)

    def material(promien_punktu):
        return r.probnik.wewnatrz(tuple(a + b * promien_punktu for a, b in zip(srodek, x)))
    if material(rdzen - .1 * abs(skok)) or not material(promien + .1 * abs(skok)):
        return None   # zwoje na wałku
    nominal = nominalna(2 * promien, abs(skok))
    srednica, nazwa = nominal or (round(2 * promien, 2), '')
    return GwintWewnetrzny(os, zakres, srednica, 2 * promien, 2 * rdzen, round(abs(skok), 3), skok < 0, nazwa)


# ---------------------------------------------------------------- gładki otwór

def _stozki_wlotu(ksztalt, g):
    """Fazy wlotu: bryły do wycięcia z wypełnionego otworu."""
    import FreeCAD as App
    import Part
    from rt_rozpoznanie_cech import Os, _kanon, _v, ta_sama_os
    wynik = []
    for f in ksztalt.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cone) or not ta_sama_os(Os(_v(s.Apex), _kanon(_v(s.Axis))), g.os):
            continue
        wierzch, nachylenie = g.os.rzut(_v(s.Apex)), tan(abs(float(s.SemiAngle)))
        t = [g.os.rzut(_v(v.Point)) for v in f.Vertexes]
        for koniec, znak in ((g.zakres[0], 1), (g.zakres[1], -1)):
            if min(abs(a - koniec) for a in t) > MARGINES:
                continue
            duzy = abs(koniec - wierzch) * nachylenie
            dlugosc = (duzy - g.rdzen / 2) / nachylenie
            if duzy > g.rdzen / 2 and dlugosc < g.zakres[1] - g.zakres[0]:
                wynik.append(Part.makeCone(duzy, g.rdzen / 2, dlugosc, App.Vector(*g.os.punkt_na(koniec)), App.Vector(*g.os.kierunek) * znak))
    return wynik


def uprosc(ksztalt, gwinty):
    """Bryła z gładkimi otworami o średnicy rdzenia. ValueError, gdy zwoje przecina coś jeszcze."""
    from rt_gwint_zewnetrzny import _walec
    wynik = ksztalt
    for g in gwinty:
        od, do = g.zakres
        zewn = g.zmierzona / 2 + .02
        skorka = _walec(g.os, zewn + .05, od, do).cut(_walec(g.os, zewn, od, do))
        for s in _stozki_wlotu(ksztalt, g):
            skorka = skorka.cut(s)
        if skorka.cut(ksztalt).Volume > 1e-3:
            raise ValueError('Gwint w otworze przecina inny otwór albo wychodzi poza ściankę.')
        pelny = _walec(g.os, zewn, od, do).cut(_walec(g.os, g.rdzen / 2, od - 1, do + 1))
        for s in _stozki_wlotu(ksztalt, g):
            pelny = pelny.cut(s)
        nowy = wynik.fuse(pelny).removeSplitter()
        if nowy.isNull() or not nowy.isValid() or len(nowy.Solids) != 1:
            raise ValueError('Nie udało się zbudować gładkiego otworu.')
        if not wynik.Volume < nowy.Volume <= wynik.Volume + pi * zewn ** 2 * (do - od):
            raise ValueError('Gładki otwór ma nieprawidłową objętość.')
        wynik = nowy
    return wynik


_PAMIEC = {}


def gwinty_ksztaltu(ksztalt):
    """wykryj z pamięcią: raport, osie i odnośniki pytają o tę samą bryłę wiele razy."""
    from rt_gwint_operacji_cad import podpis
    klucz = podpis(ksztalt)
    if klucz not in _PAMIEC:
        if len(_PAMIEC) > 8:
            _PAMIEC.clear()
        _PAMIEC[klucz] = wykryj(ksztalt)
    return _PAMIEC[klucz]


def dla_rozpoznania(zrodlo):
    """[(GwintMetryczny, Os, promień rdzenia, w_szyku)] dla gładkiej kopii części z gwintowanymi otworami."""
    from rt_bryla import ksztalt_globalny
    from rt_dane_gwintow import GwintMetryczny
    from rt_gwint_zewnetrzny import czesc_zrodlowa
    prawdziwa = czesc_zrodlowa(zrodlo)
    if prawdziwa is zrodlo:
        return []
    return [(GwintMetryczny('', '', g.srednica, g.skok, '', g.lewy, g.oznaczenie), g.os, g.rdzen / 2, False)
            for g in gwinty_ksztaltu(ksztalt_globalny(prawdziwa))]
