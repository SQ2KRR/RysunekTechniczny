"""Duży motyw za modelem na plakacie: koło, promienie, pasy… Czysty SVG w mm papieru."""
from math import ceil, cos, hypot, pi, sin

RODZAJE = ['Brak', 'Koło', 'Halo', 'Pierścienie', 'Promienie', 'Kropki', 'Pasy', 'Łuki', 'Horyzont']
PROMIENI = 28


def _kolo(m):
    return [f'<circle cx="{m.x:.3f}" cy="{m.y:.3f}" r="{m.r:.3f}" fill="{m.barwa}" fill-opacity="{m.moc:.3f}"/>']


def _halo(m):
    return [f'<defs><radialGradient id="plakat_halo"><stop offset="0%" stop-color="{m.barwa}" stop-opacity="{m.moc:.3f}"/>'
            f'<stop offset="45%" stop-color="{m.barwa}" stop-opacity="{m.moc * .45:.3f}"/>'
            f'<stop offset="100%" stop-color="{m.barwa}" stop-opacity="0"/></radialGradient></defs>'
            f'<circle cx="{m.x:.3f}" cy="{m.y:.3f}" r="{m.r * 1.55:.3f}" fill="url(#plakat_halo)"/>']


def _pierscienie(m):
    return [f'<circle cx="{m.x:.3f}" cy="{m.y:.3f}" r="{m.r * p:.3f}" fill="none" stroke="{m.barwa}" '
            f'stroke-width="{m.r * s:.3f}" stroke-opacity="{m.moc:.3f}"/>'
            for p, s in ((.62, .1), (.80, .055), (.94, .028), (1.04, .012), (1.11, .006))]


def _przytnij(wielokat, m):
    """Część wielokąta w polu motywu. Podgląd Qt nie zna clipPath, więc przycinamy same kształty."""
    for os, granica, znak in ((0, m.lewy, 1), (0, m.lewy + m.w, -1), (1, m.gora, 1), (1, m.gora + m.h, -1)):
        wynik = []
        for a, b in zip(wielokat, (*wielokat[1:], *wielokat[:1])):
            da, db = znak * (a[os] - granica), znak * (b[os] - granica)
            if da >= 0:
                wynik.append(a)
            if da * db < 0:
                t = da / (da - db)
                wynik.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        wielokat = wynik
        if not wielokat:
            break
    return wielokat


def _wielokaty(lista, m):
    drogi = (_przytnij(w, m) for w in lista)
    return ''.join('M' + 'L'.join(f'{x:.3f} {y:.3f}' for x, y in d) + 'Z' for d in drogi if len(d) > 2)


def _promienie(m):
    """Na przemian klin i przerwa, od środka modelu po brzeg pola."""
    d = hypot(m.w, m.h)
    kliny = []
    for i in range(PROMIENI):
        a, b = (2 * pi * (i + p) / PROMIENI for p in (0, .5))
        kliny.append([(m.x, m.y), (m.x + d * cos(a), m.y + d * sin(a)), (m.x + d * cos(b), m.y + d * sin(b))])
    return [f'<path d="{_wielokaty(kliny, m)}" fill="{m.barwa}" fill-opacity="{m.moc * .7:.3f}"/>']


def _kropki(m):
    """Raster malejący od środka jak w druku gazetowym."""
    krok, zasieg = m.r / 15, m.r * 1.3
    n = ceil(zasieg / krok)
    wynik = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = (i + (j % 2) / 2) * krok, j * krok * .87
            r = krok * .52 * (1 - (hypot(x, y) / zasieg) ** 1.6) if hypot(x, y) < zasieg else 0
            if r > krok * .06:
                wynik.append(f'M{m.x + x - r:.2f} {m.y + y:.2f}a{r:.2f} {r:.2f} 0 1 0 {2 * r:.2f} 0a{r:.2f} {r:.2f} 0 1 0 {-2 * r:.2f} 0Z')
    return [f'<path d="{"".join(wynik)}" fill="{m.barwa}" fill-opacity="{m.moc:.3f}"/>']


def _pasy(m):
    d, c = hypot(m.w, m.h), 2 ** -.5      # pasy pod kątem 45°
    wynik = []
    for srodek, polowa in ((-m.r * .62, m.r * .08), (0, m.r * .36), (m.r * .62, m.r * .08)):
        a, b = srodek - polowa, srodek + polowa
        wynik.append([(m.x + c * (t + o), m.y + c * (o - t)) for t, o in ((-d, a), (d, a), (d, b), (-d, b))])
    return [f'<path d="{_wielokaty(wynik, m)}" fill="{m.barwa}" fill-opacity="{m.moc:.3f}"/>']


def _luki(m):
    """Pasma barw palety modelu jak na okładkach z lat 70."""
    barwy = m.paleta or (m.barwa,)
    grubosc, y = m.r * .13, m.y + m.r * .22
    return [f'<path d="M{m.x - r:.3f} {y:.3f}A{r:.3f} {r:.3f} 0 0 1 {m.x + r:.3f} {y:.3f}V{y + m.r * .62:.3f}M{m.x - r:.3f} {y:.3f}V{y + m.r * .62:.3f}" '
            f'fill="none" stroke="{barwy[i % len(barwy)]}" stroke-width="{grubosc * .9:.3f}" stroke-opacity="{m.moc:.3f}"/>'
            for i, r in enumerate(m.r * .66 + grubosc * n for n in range(4))]


def _horyzont(m):
    """Podłoga w perspektywie: linie do punktu zbiegu i coraz gęstsze poziome, a nad nią tarcza."""
    dol, prawy, hor = m.gora + m.h, m.lewy + m.w, m.y + m.r * .30
    linie = [f'M{m.lewy:.3f} {hor + (dol - hor) * (i / 10) ** 2.1:.3f}H{prawy:.3f}' for i in range(11)]
    for i in range(-16, 17):
        a, b = m.x + i * m.r * .05, m.x + i * m.r * .62
        # Skrajne linie wychodzą bokiem, więc kończą się na brzegu pola, a nie na dole.
        t = min(1., (m.w / 2 - abs(a - m.x)) / max(abs(b - a), 1e-9))
        linie.append(f'M{a:.3f} {hor:.3f}L{a + (b - a) * t:.3f} {hor + (dol - hor) * t:.3f}')
    r = m.r * .92
    return [f'<path d="M{m.x - r:.3f} {hor:.3f}A{r:.3f} {r:.3f} 0 0 1 {m.x + r:.3f} {hor:.3f}Z" fill="{m.barwa}" fill-opacity="{m.moc * .55:.3f}"/>',
            f'<path d="{"".join(linie)}" fill="none" stroke="{m.barwa}" stroke-width="{m.r * .006:.3f}" stroke-opacity="{m.moc:.3f}"/>']


RYSUJ = dict(zip(RODZAJE[1:], (_kolo, _halo, _pierscienie, _promienie, _kropki, _pasy, _luki, _horyzont)))


class _Motyw:
    def __init__(self, srodek, r, pole, barwa, moc, paleta):
        self.x, self.y = srodek
        self.r, self.barwa, self.moc, self.paleta = r, barwa, moc, paleta
        self.lewy, self.gora, self.w, self.h = pole


def svg(rodzaj, srodek, r, pole, barwa, moc, paleta=()):
    """pole: (x, y, szerokość, wysokość), poza które motyw nie wychodzi. moc 0–1."""
    if rodzaj not in RYSUJ or moc <= 0:
        return []
    return ['<g id="motyw_modelu">', *RYSUJ[rodzaj](_Motyw(srodek, r, pole, barwa, moc, paleta)), '</g>']
