"""Sposoby cieniowania modelu na plakacie i cień rzucany na papier. Tablice numpy, bez CAD."""
from base64 import b64encode

SPOSOBY = ['Gładkie', 'Płaskie', 'Komiksowe', 'Rastrowe', 'Miedzioryt', 'Ciepłe i zimne']
CIENIE = ['Brak', 'Miękki', 'Długi', 'Pod modelem', 'Naklejka']
PROGI_KOMIKSU = ((.86, 1.), (.62, .80), (.36, .52), (-1., .22))   # (jasność od, siła światła)
CIEN_PX_MM = 3.              # cień jest rozmyty, więc gęstszy obraz tylko powiększałby plik


def _gladkie(np, kolor, j, u, xy):
    return kolor * (1 - u.cien + u.cien * j) + 255 * u.polysk * j ** 3


def _plaskie(np, kolor, j, u, xy):
    """Jedna barwa na ścianę; ślad światła zostaje tylko po to, by odróżnić sąsiednie płaszczyzny."""
    return kolor * (1 - .35 * u.cien * (1 - j))


def _komiksowe(np, kolor, j, u, xy):
    stopien = np.select([j >= prog for prog, _ in PROGI_KOMIKSU], [sila for _, sila in PROGI_KOMIKSU])
    blysk = (j > .955) * min(1., 2.2 * u.polysk)
    return (kolor * (1 - u.cien + u.cien * stopien)) * (1 - blysk) + 255 * blysk


def _rastrowe(np, kolor, j, u, xy):
    """Kropki pod kątem 45°, tym większe, im ciemniej — jak w druku offsetowym."""
    x, y = xy
    skok = 1.25 * u.k
    a, b = (x + y) / 1.4142 / skok, (x - y) / 1.4142 / skok
    d = np.hypot(a - np.floor(a) - .5, b - np.floor(b) - .5)
    r = .70 * np.sqrt(np.clip(1.02 - j, 0, 1))
    kropka = np.clip((r - d) * skok * u.px + .5, 0, 1)
    jasny = kolor * .72 + 255 * .28
    return jasny * (1 - kropka) + kolor * (1 - .9 * u.cien) * kropka


def _kreski(np, faza, udzial, px):
    """Pokrycie 0–1 linią zajmującą dany udział okresu; brzeg wygładzony na jeden piksel."""
    odl = np.abs(faza - np.floor(faza) - .5)
    return np.clip((udzial / 2 - odl) * px + .5, 0, 1)


def _miedzioryt(np, kolor, j, u, xy):
    """Rysowane linie grubieją w cieniu, a w najciemniejszych miejscach dochodzi drugi kierunek."""
    x, y = xy
    skok = .78 * u.k
    ciemno = np.clip(1.08 - j, 0, 1) * (.45 + .75 * u.cien)
    fala = .22 * np.sin(x * .55 / u.k)
    linie = _kreski(np, (.34 * x + .94 * y) / skok + fala, np.clip(ciemno * .95, 0, .92), skok * u.px)
    krzyz = _kreski(np, (.94 * x - .34 * y) / (skok * 1.15), np.clip((ciemno - .46) * 1.1, 0, .8), skok * u.px)
    pokrycie = np.maximum(linie, krzyz)
    return (kolor * .22 + 255 * .78) * (1 - pokrycie) + kolor * .30 * pokrycie


def _cieplo_zimno(np, kolor, j, u, xy):
    """Cień schodzi w błękit, światło w ciepłą żółć: kształt czyta się także tam, gdzie jest ciemno."""
    zimny = kolor * (.62 - .25 * u.cien) + np.array((38., 66., 150.)) * .42
    cieply = kolor * .74 + np.array((255., 214., 130.)) * .20
    return zimny * (1 - j) + cieply * j + 255 * u.polysk * j ** 4


BARWY = dict(zip(SPOSOBY, (_gladkie, _plaskie, _komiksowe, _rastrowe, _miedzioryt, _cieplo_zimno)))


class Ustawienia:
    """cien i polysk 0–1; k — skala papieru względem A4; px — piksele na mm."""

    def __init__(self, cien, polysk, k, px):
        self.cien, self.polysk, self.k, self.px = cien, polysk, k, px


def barwa(np, sposob, kolor, jasnosc, ustawienia, xy):
    """Barwy pikseli 0–255: kolor (N, 3), jasność (N,) i współrzędne w mm papieru."""
    x, y = (a[:, None] for a in xy)
    return BARWY.get(sposob, _gladkie)(np, kolor, jasnosc[:, None], ustawienia, (x, y))


# ---------------------------------------------------------------- cień na papierze

def _rozmyj(np, a, r):
    """Trzy przejścia średniej ruchomej dają kształt bliski krzywej Gaussa."""
    for _ in range(3):
        for os in (0, 1):
            s = np.cumsum(np.pad(a, [(r + 1, r) if i == os else (0, 0) for i in (0, 1)]), axis=os)
            a = (np.take(s, range(2 * r + 1, s.shape[os]), axis=os) - np.take(s, range(0, s.shape[os] - 2 * r - 1), axis=os)) / (2 * r + 1)
    return a


def _przesun(np, a, dy, dx):
    """Przesunięcie w dół i w prawo; to, co wychodzi, znika."""
    wynik = np.zeros_like(a)
    wynik[dy:, dx:] = a[:a.shape[0] - dy, :a.shape[1] - dx]
    return wynik


def _dlugi(np, maska, dlugosc):
    """Suma przesunięć po przekątnej; podwajanie kroku skraca setki kroków do kilku."""
    wynik, krok = maska.astype(np.float32), 1
    while krok < dlugosc:
        ruch = min(krok, dlugosc - krok)
        wynik = np.maximum(wynik, _przesun(np, wynik, ruch, ruch))
        krok += ruch
    return wynik


def _obraz(np, krycie, barwa_rgb, ox, oy, px):
    from rt_kolor_plakatu import png_rgba
    ny, nx = krycie.shape
    rgba = np.zeros((ny, nx, 4), dtype=np.uint8)
    rgba[..., :3] = barwa_rgb
    rgba[..., 3] = np.clip(255 * krycie, 0, 255).astype(np.uint8)
    dane = b64encode(png_rgba(nx, ny, (w.tobytes() for w in rgba))).decode('ascii')
    return (f'<image x="{ox:.4f}" y="{oy:.4f}" width="{nx / px:.4f}" height="{ny / px:.4f}" '
            f'preserveAspectRatio="none" xlink:href="data:image/png;base64,{dane}"/>')


def cien_svg(rodzaj, bufor, k):
    """Elementy SVG pod model. bufor: maska i położenie obrazu modelu, k: skala papieru względem A4."""
    from rt_scena_epoki import np
    if rodzaj not in CIENIE[1:] or np is None:
        return []
    co = max(1, round(bufor.k / CIEN_PX_MM))
    maska = (np.asarray(bufor.ident) >= 0)[::co, ::co]
    if not maska.any():
        return []
    px = bufor.k / co
    zapas = round((22 if rodzaj == 'Długi' else 8) * k * px)
    pole = np.pad(maska.astype(np.float32), zapas)
    ox, oy = bufor.ox - zapas / px, bufor.oy - zapas / px
    if rodzaj == 'Długi':
        return [_obraz(np, .22 * _dlugi(np, pole, zapas), (10, 12, 18), ox, oy, px)]
    if rodzaj == 'Pod modelem':
        return _elipsa(np, maska, bufor, px, k)
    miekki = _rozmyj(np, _przesun(np, pole, round(1.9 * k * px), round(1.3 * k * px)), max(1, round(1.25 * k * px)))
    wynik = [_obraz(np, .42 * miekki, (10, 12, 18), ox, oy, px)]
    if rodzaj == 'Naklejka':
        brzeg = _rozmyj(np, pole, max(1, round(.8 * k * px)))
        wynik.append(_obraz(np, np.clip((brzeg - .02) * 9, 0, 1), (255, 255, 255), ox, oy, px))
    return wynik


def _elipsa(np, maska, bufor, px, k):
    """Model stoi na niewidocznym stole: ciemna plama tylko przy dolnym brzegu."""
    kolumny, wiersze = np.nonzero(maska.any(axis=0))[0], np.nonzero(maska.any(axis=1))[0]
    x0, x1 = (bufor.ox + c / px for c in (kolumny[0], kolumny[-1]))
    dol, rx = bufor.oy + wiersze[-1] / px, (x1 - x0) * .56
    return ['<defs><radialGradient id="plakat_cien"><stop offset="0%" stop-color="#0a0c12" stop-opacity=".46"/>'
            '<stop offset="60%" stop-color="#0a0c12" stop-opacity=".16"/><stop offset="100%" stop-color="#0a0c12" stop-opacity="0"/>'
            f'</radialGradient></defs><ellipse cx="{(x0 + x1) / 2:.3f}" cy="{dol - 1.5 * k:.3f}" rx="{rx:.3f}" ry="{max(4 * k, rx * .16):.3f}" '
            'fill="url(#plakat_cien)"/>']
