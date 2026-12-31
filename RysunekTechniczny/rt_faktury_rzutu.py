"""Umowny molet w rzucie: które linie wzoru widać, a które zasłania reszta części."""
from rt_faktury import FakturaRzutu, dot, linie_w_granicy, napis

PIKSELE = 700            # na dłuższym boku rzutu; wzór rysujemy co milimetr lub rzadziej, więc wystarczy
ODSTEP_MM = 1.6          # najmniejszy odstęp linii wzoru na papierze arkusza


def _k(v):
    return (float(v.x), float(v.y), float(v.z))


def w_osiach(faktura, ox, oy, on):
    """Faktura w układzie, w którym Z patrzy na widza."""
    osie = tuple(map(_k, (ox, oy, on)))
    def obroc(v):
        return tuple(dot(v, o) for o in osie)
    return faktura.przeksztalc(obroc, obroc)


class _Zaslona:
    """Bufor głębokości siatki: punkt faktury jest widoczny, gdy leży na najbliższej powierzchni."""

    def __init__(self, bryly, siatka, przekatna):
        from rt_scena_epoki import Bufor, Mapa
        self.siatka = siatka
        x = [p[0] for _, trojkaty in siatka for t in trojkaty for p in t]
        y = [p[1] for _, trojkaty in siatka for t in trojkaty for p in t]
        self.obwiednia = min(x), max(x), min(y), max(y)
        bok = max(max(x) - min(x), max(y) - min(y), 1e-6)
        self.bufor = Bufor(self, Mapa(0., 0., 1., 0., 0.), PIKSELE / bok, zapas_mm=bok * .01)
        self.zapas = 3 / self.bufor.k + .006 * przekatna

    def granice(self):
        return self.obwiednia

    def __call__(self, x, y, z):
        return abs(self.bufor.glebia_w(x, -y) - z) < self.zapas


def faktury_rzutu(bryly, faktury, ox, oy, on, siatka=()):
    """bryly już w osiach rzutu; siatka z cieniowania, a gdy jej nie ma, powstaje zgrubna."""
    if not faktury:
        return ()
    przekatna = max(s.BoundBox.DiagonalLength for s in bryly)
    if not siatka:
        siatka = []
        for i, f in enumerate(f for s in bryly for f in s.Faces):
            punkty, trojkaty = f.tessellate(przekatna * .003)
            siatka.append((i, [tuple(_k(punkty[j]) for j in t) for t in trojkaty]))
    zaslona = _Zaslona(bryly, siatka, przekatna)
    return tuple(FakturaRzutu(w_osiach(f, ox, oy, on), zaslona, max(przekatna / 250, .15)) for f in faktury)


# ---------------------------------------------------------------- arkusz TechDraw

def _bryly_widoku(v, m, on):
    """Bryły widoku w osiach rzutu, po cięciu, gdy widok jest przekrojem."""
    from rt_bryla import ksztalt_globalny
    from rt_scena_cad import _przetnij
    bryly = [ksztalt_globalny(o).transformed(m) for o in v.Source]
    if not v.isDerivedFrom('TechDraw::DrawViewSection'):
        return bryly
    return [_przetnij(s, v.SectionOrigin.dot(on)) for s in bryly]


def _narysuj_widok(v, faktury, granica_linii):
    from rt_objasnienia_cad import Uklad, linie_kosmetyczne
    from rt_scena_cad import macierz_rzutu
    m, (ox, oy, on) = macierz_rzutu(tuple(v.Direction), tuple(v.XDirection))
    u = Uklad(v)
    rzutowane = faktury_rzutu(_bryly_widoku(v, m, on), faktury, ox, oy, on)
    linie, _ = linie_w_granicy(rzutowane, ODSTEP_MM / u.s, granica_linii)
    # Uklad liczy od środka rzutu, a faktura od początku układu modelu.
    x0, y0 = u.rzut((0., 0., 0.))
    odcinki = [((a[0] + x0, a[1] + y0), (b[0] + x0, b[1] + y0)) for l in linie for a, b in zip(l, l[1:])]
    linie_kosmetyczne(v, odcinki, .13)
    return odcinki


def _jedna_czesc(v):
    return sum(len(o.Shape.Solids) for o in v.Source) == 1


def _opisz(page, v, faktury, odcinki):
    """Odnośnik z nazwą i podziałką moletu. Wzór na rysunku jest umowny, więc liczba musi stać obok."""
    from rt_jezyk import tr
    from rt_objasnienia_cad import miejsce, na_arkusz, odnosnik, przeszkody
    from rt_rozpoznanie_cech import liczba
    nazwa, podzialka = napis(max(faktury, key=lambda f: f.promien * f.wysokosc if f.promien else 0))
    tekst = f'{tr(nazwa)} P{liczba(podzialka)}'
    srodki = sorted((((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in odcinki), key=lambda p: (-p[1], p[0]))
    gr, zajete = przeszkody(page)
    for kotwica in (srodki[len(srodki) // 8], srodki[len(srodki) // 2], srodki[-1]):
        m = miejsce(na_arkusz(v, kotwica), tekst, gr, zajete)
        if m is not None:
            odnosnik(page, v, kotwica, tekst, m[0], 'moletowanie')
            return True
    return False


def narysuj_molet(strony):
    """Umowny wzór na każdym rzucie arkuszy, które powstały z kopii uproszczonej. Zwraca uwagi."""
    from rt_duzy_model import faktury_zrodel
    from rt_granice import granica
    from rt_izometria import pomocnicza
    from rt_warsztat import widoki_strony
    uwagi = []
    for page in strony:
        opisany = False
        for v in widoki_strony(page):
            faktury = faktury_zrodel(getattr(v, 'Source', ()) or ())
            if not faktury or not granica('kreski'):
                continue
            try:
                odcinki = _narysuj_widok(v, faktury, granica('kreski'))
                if odcinki and not opisany and not pomocnicza(v) and _jedna_czesc(v):
                    opisany = _opisz(page, v, faktury, odcinki)
            except (ValueError, RuntimeError, AttributeError) as e:
                uwagi.append(f'{v.Label}: pominięto umowny wzór moletu ({e}).')
        page.Document.recompute()
    return uwagi


