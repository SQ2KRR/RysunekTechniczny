"""Gotowe style plakatu: jedno kliknięcie zamiast kilkunastu ustawień. Czyste dane."""
from dataclasses import dataclass, field

from rt_motywy_plakatu import MOTYWY, WLASNY
from rt_styl_plakatu import DOMYSLNE

TEKSTY = ('tytul1', 'tytul2', 'tytul3', 'tekst1', 'tekst2', 'tekst3')   # treść użytkownika styl zostawia w spokoju


@dataclass(frozen=True)
class Gotowy:
    klucz: str
    nazwa: str
    opis: str
    model: str = 'jednolity'
    papier: str = 'sepia'
    kompozycja: str = 'auto'
    ustawienia: dict = field(default_factory=dict)


def _reczny(paleta, cieniowanie='Gładkie', **reszta):
    """Bez postarzania papieru: nowe motywy mają gładkie tło."""
    return dict(tryb='Ręczny', paleta=paleta, cieniowanie=cieniowanie, winieta=False, plamy=False, **reszta)


GOTOWE = {g.klucz: g for g in (
    Gotowy('pracownia', 'Pracownia', 'Postarzany papier, kaligrafia i róża wiatrów. Dotychczasowy wygląd plakatu.'),
    Gotowy('odbitka', 'Niebieska odbitka', 'Biała kreska na błękicie, siatka co 10 mm i pismo kreślarskie.', papier='cyjanotypia',
           ustawienia=_reczny('Biel', 'Płaskie', krycie=22, kroj='Kreślarskie', motyw='Techniczny', rama='Pojedyncza', roza=False, ornament=False,
                              podklad=dict(typ='10', sila=26, drobna='#f1f6fc', posrednia='#f1f6fc', glowna='#f1f6fc', obszar='W ramce'))),
    Gotowy('katalog', 'Katalog 1930', 'Kremowy papier i kreska miedziorytu jak w dawnych cennikach maszyn.', papier='kremowy',
           ustawienia=_reczny('Grafit', 'Miedzioryt', kroj='Drukarskie', cien=78, kontur=120, rama='Podwójna', roza=False, tlo_modelu='Brak')),
    Gotowy('konstruktor', 'Czerwone koło', 'Kremowe tło, duże koło i mocna rama w duchu plakatu lat 20.', papier='kremowy',
           ustawienia=_reczny('Grafit', 'Komiksowe', kroj='Nowoczesne', tlo_modelu='Koło', moc_tla=92, rama='Gruba', motyw='Bez ozdób',
                              kontur=120, roza=False, pieczec=False, polysk=8, pola='Bez dolnego pasa')),
    Gotowy('artdeco', 'Art déco', 'Złoto na butelkowej zieleni, promienie i ozdobne narożniki.', papier='butelkowy',
           ustawienia=_reczny('Złoto', kroj='Drukarskie', tlo_modelu='Promienie', moc_tla=22, rama='Potrójna', motyw='Art déco', tusz='#d3a84b',
                              polysk=34, cien=66)),
    Gotowy('lata70', 'Lata 70.', 'Ciepłe łuki za modelem, pomarańcz i brąz.', papier='kremowy',
           ustawienia=_reczny('Lata 70.', 'Komiksowe', kroj='Nowoczesne', tlo_modelu='Łuki', moc_tla=95, rama='Zaokrąglona', motyw='Bez ozdób',
                              tusz='#5b2f1c', roza=False, pieczec=False, kontur=110, pola='Bez dolnego pasa')),
    Gotowy('komiks', 'Komiks', 'Raster drukarski, gruby kontur i promienie na słonecznym tle.', papier='sloneczny',
           ustawienia=_reczny('Plakatowa', 'Rastrowe', kroj='Nowoczesne', tlo_modelu='Promienie', moc_tla=80, rama='Gruba', motyw='Bez ozdób',
                              kontur=230, roza=False, pieczec=False, podcien='Naklejka', pola='Bez dolnego pasa')),
    Gotowy('noc', 'Nocny neon', 'Świecące barwy na ciemnym tle z horyzontem.', papier='noc',
           ustawienia=_reczny('Neon', 'Ciepłe i zimne', kroj='Nowoczesne', tlo_modelu='Horyzont', moc_tla=46, rama='Znaczniki narożne',
                              motyw='Bez ozdób', roza=False, pieczec=False, polysk=45, plama='#ff3d8b', kontur=60)),
    Gotowy('orbita', 'Orbita', 'Srebrny model w kręgach na granacie.', papier='granat',
           ustawienia=_reczny('Tytan', 'Ciepłe i zimne', kroj='Maszynowe', tlo_modelu='Pierścienie', moc_tla=70, rama='Ścięte rogi', motyw='Techniczny',
                              roza=False, polysk=40)),
    Gotowy('pastel', 'Pastelowy', 'Pudrowe tło, miękki cień i spokojne barwy.', papier='pudrowy',
           ustawienia=_reczny('Pastel', kroj='Nowoczesne', tlo_modelu='Koło', moc_tla=70, rama='Zaokrąglona', motyw='Bez ozdób', podcien='Miękki',
                              roza=False, pieczec=False, cien=40, kontur=55)),
    Gotowy('plaski', 'Płaska grafika', 'Jednolite barwy i długi cień jak w ikonach.', model='czesci', papier='mieta',
           ustawienia=_reczny('Plakatowa', 'Płaskie', kroj='Nowoczesne', podcien='Długi', rama='Brak', motyw='Bez ozdób', roza=False, pieczec=False,
                              kontur=40, tlo_modelu='Koło', moc_tla=60, pola='Bez dolnego pasa')),
    Gotowy('tablica', 'Tablica szkolna', 'Kreda na zielonej tablicy, rysunek odręczny.', model='pioro', papier='tablica',
           ustawienia=_reczny('Biel', rama='Pojedyncza', motyw='Bez ozdób', pieczec=False)),
    Gotowy('akwarela', 'Akwarela', 'Rozmyty pigment, botaniczne narożniki i stary papier.', model='akwarela',
           ustawienia=dict(tryb='Ręczny', paleta='Las', motyw='Botaniczny', rama='Podwójna', tusz='#4c5b3a')),
    Gotowy('wystawa', 'Wystawa', 'Duży model na jasnym tle, krótki opis i dużo powietrza.', model='minimal', papier='szary',
           ustawienia=_reczny('Karmin', kroj='Nowoczesne', podcien='Pod modelem', rama='Brak', motyw='Bez ozdób', roza=False, pieczec=False,
                              ornament=False, polysk=30, kontur=45)),
    Gotowy('model', 'Barwy z modelu', 'Części w kolorach ustawionych w FreeCAD, biała kartka.', model='czesci', papier='bialy',
           ustawienia=_reczny('Barwy z modelu', kroj='Nowoczesne', podcien='Miękki', rama='Znaczniki narożne', motyw='Bez ozdób', roza=False,
                              pieczec=False, kontur=80)),
)}


def _barwy_papieru(klucz):
    """Barwy ramy i tła modelu, które pasują do papieru; dawne papiery mają własne domyślne."""
    m = MOTYWY.get(klucz)
    return {'tusz': m.tusz, 'plama': m.plama} if m else {k: DOMYSLNE[k] for k in ('tusz', 'plama')}


def przemaluj(ustawienia, stary, nowy):
    """Po zmianie papieru rama i motyw idą za nim, chyba że użytkownik wybrał im własną barwę.
    „Własne barwy” zaczynają od papieru, który był na plakacie przed chwilą."""
    przed, wynik = _barwy_papieru(stary), dict(ustawienia)
    if nowy == WLASNY:
        m = MOTYWY.get(stary)
        return {**wynik, 'tlo': m.tlo, 'tlo2': m.tlo2 or m.tlo, 'przejscie': bool(m.tlo2), 'napisy': m.tusz} if m else wynik
    for k, barwa in _barwy_papieru(nowy).items():
        if wynik.get(k) == przed[k]:
            wynik[k] = barwa
    return wynik


def stylizacja(gotowy, obecna):
    """Komplet ustawień stylu; własne teksty użytkownika przechodzą bez zmian."""
    swoje = {k: obecna[k] for k in ('liczba', 'obrys', *TEKSTY) if k in obecna}
    if obecna.get('pola') == 'Własne pola':
        swoje['pola'] = 'Własne pola'
    return {**DOMYSLNE, **_barwy_papieru(gotowy.papier), **gotowy.ustawienia, **swoje}


def rozpoznaj(model, papier, kompozycja, ustawienia):
    """Klucz gotowego stylu, któremu odpowiadają bieżące ustawienia, albo pusty tekst."""
    from rt_styl_plakatu import ustawienia as uporzadkuj
    obecne = uporzadkuj(ustawienia)
    return next((g.klucz for g in GOTOWE.values() if (g.model, g.papier, g.kompozycja) == (model, papier, kompozycja)
                 and uporzadkuj(stylizacja(g, obecne)) == obecne), '')
