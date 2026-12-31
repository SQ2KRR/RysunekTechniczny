"""Barwy papieru, pisma i kreski plakatu. Czyste dane, bez FreeCAD i Qt."""
from dataclasses import dataclass

NAJMNIEJSZY_KONTRAST = 3.   # WCAG dla dużych napisów; poniżej plakatu nie da się czytać z kilku kroków


@dataclass(frozen=True)
class Motyw:
    nazwa: str
    tlo: str
    tusz: str
    plama: str          # duża barwa za modelem
    tlo2: str = ''      # druga barwa przejścia; pusta = jednolite tło
    kontur: str = ''    # kreska modelu i rzutów; pusta = taka jak pismo

    @property
    def kreska(self):
        return self.kontur or self.tusz


MOTYWY = {
    'bialy': Motyw('Biały', '#ffffff', '#16181c', '#e4e9ee'),
    'kremowy': Motyw('Kremowy', '#f6efe0', '#2c2620', '#d8452e'),
    'szary': Motyw('Jasnoszary', '#e6e9ec', '#1d2329', '#ffffff', '#cfd5db'),
    'cyjanotypia': Motyw('Niebieska odbitka', '#1c4a86', '#f1f6fc', '#2f69ad', '#123661'),
    'granat': Motyw('Granatowy', '#101f3c', '#f3ead3', '#c9a227', '#0a1428'),
    'noc': Motyw('Nocny', '#14171f', '#eef1f6', '#00c2d1', '#090b10'),
    'grafitowy': Motyw('Grafitowy', '#2b2f36', '#f4f2ec', '#e8a33d', '#1d2025'),
    'tablica': Motyw('Zielona tablica', '#25483c', '#f3f5ee', '#3a6555', '#1b372e'),
    'butelkowy': Motyw('Butelkowa zieleń', '#0f3b38', '#f0dfb4', '#d3a84b', '#082422'),
    'mieta': Motyw('Miętowy', '#dbeee6', '#17453b', '#8cc7b2'),
    'blekit': Motyw('Błękitny', '#dcebf6', '#173a5a', '#8fbfe0'),
    'pudrowy': Motyw('Pudrowy róż', '#f8e4de', '#4a2935', '#eba893'),
    'lawenda': Motyw('Lawendowy', '#e8e3f4', '#352a58', '#b3a3dc'),
    'sloneczny': Motyw('Słoneczny', '#f7c948', '#2b1d0e', '#ffe9a6', kontur='#1d140a'),
    'pomaranczowy': Motyw('Pomarańczowy', '#ee7f3b', '#2d130a', '#f9b05f'),
    'czerwony': Motyw('Ceglasty', '#b6372c', '#fdf1dc', '#d9614a', '#8d251d'),
}
WLASNY = 'wlasny'


def _rgb(kod):
    return tuple(int(kod[i:i + 2], 16) for i in (1, 3, 5))


def mieszaj(a, b, udzial):
    """Barwa a z domieszką barwy b (0–1)."""
    return '#' + ''.join(f'{round(x + (y - x) * udzial):02x}' for x, y in zip(_rgb(a), _rgb(b)))


def _luminancja(kod):
    skladowe = [c / 255 for c in _rgb(kod)]
    r, g, b = (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in skladowe)
    return .2126 * r + .7152 * g + .0722 * b


def kontrast(a, b):
    jasna, ciemna = sorted((_luminancja(a), _luminancja(b)), reverse=True)
    return (jasna + .05) / (ciemna + .05)


def ciemny(kod):
    return _luminancja(kod) < .18


def motyw(klucz, ustawienia):
    """Motyw albo None dla trzech dawnych papierów z fakturą."""
    if klucz == WLASNY:
        u = ustawienia
        return Motyw('Własny', u['tlo'], u['napisy'], u['plama'], u['tlo2'] if u['przejscie'] else '')
    return MOTYWY.get(klucz)


def svg_tla(m, w, h):
    """Papier na całą kartkę; przejście barw schodzi od środka ku rogom."""
    if not m.tlo2:
        return [f'<rect width="{w:g}" height="{h:g}" fill="{m.tlo}"/>']
    return [f'<defs><radialGradient id="plakat_tlo" cx="50%" cy="42%" r="78%"><stop offset="0%" stop-color="{m.tlo}"/>'
            f'<stop offset="100%" stop-color="{m.tlo2}"/></radialGradient></defs>'
            f'<rect width="{w:g}" height="{h:g}" fill="url(#plakat_tlo)"/>']
