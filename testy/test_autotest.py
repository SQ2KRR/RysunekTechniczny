"""Ocena rysunku i zmiana rzutowania na samych liczbach, bez FreeCAD.

Każda zasada autotestu ma tu przykład błędu, który ma wykryć, i poprawny rysunek, na którym ma milczeć.
"""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_autotest import BLAD, POSREDNI, Oczekiwany, Rysunek, Rzut, Wymiar, krotnosc, ocen, raport  # noqa: E402
from rt_rzutowanie import domyslna_metoda, odbicie, zmiesc  # noqa: E402

X, Z = (1., 0., 0.), (0., 0., 1.)


def dl(od, do, linia, os=X, widok='F'):
    w = do - od
    return Wymiar(f'{od}-{do}', widok, w, f'{w:g}'.replace('.', ','), 'poziom', os, (od, do), (od, do), linia)


def sr(d, napis=None):
    return Wymiar(f'Ø{d}', 'F', d, napis or f'Ø{d}')


FRONT, GORA, LEWY = (Rzut('Przód', 'Front', 0, 0, (80, 20), (1,), 1), Rzut('Góra', 'Top', 0, -50, (80, 20), (2,), 1),
                     Rzut('Lewy', 'Left', 70, 0, (20, 20), (3,), 1))
POPRAWNY = Rysunek('E', 'E', 1., (FRONT, GORA, LEWY), (dl(0, 80, 30), dl(0, 25, 20), sr(20)), ())
OCZEKIWANE = (Oczekiwany('dlugosc', 80, 'całość', os='x', zakres=(0, 80)),
              Oczekiwany('dlugosc', 25, 'czop', os='x', zakres=(0, 25)), Oczekiwany('srednica', 20, 'czop'))


def opisy(rysunek, oczekiwane=OCZEKIWANE, obrotowa=True):
    return [w.opis for w in ocen(rysunek, oczekiwane, obrotowa)]


class TestOceny(unittest.TestCase):
    def wykrywa(self, fragment, rysunek, oczekiwane=OCZEKIWANE):
        self.assertTrue(any(fragment in o for o in opisy(rysunek, oczekiwane)), opisy(rysunek, oczekiwane))

    def test_poprawny_rysunek_bez_uwag(self):
        self.assertEqual(opisy(POPRAWNY), [])

    def test_brak_wymiaru(self):
        self.wykrywa('brak Ø20', replace(POPRAWNY, wymiary=POPRAWNY.wymiary[:2]))

    def test_ta_sama_wartosc_w_innym_miejscu_nie_wystarcza(self):
        """Grubość 25 nie zastępuje czopa o długości 25."""
        self.wykrywa('brak 25', replace(POPRAWNY, wymiary=(dl(0, 80, 30), dl(0, 25, 20, os=Z), sr(20))))

    def test_wymiar_posredni(self):
        r = replace(POPRAWNY, wymiary=(dl(0, 80, 30), dl(25, 80, 20), sr(20)))
        self.assertEqual([w.stan for w in ocen(r, OCZEKIWANE)], [POSREDNI])

    def test_liczba_otworow(self):
        o = (*OCZEKIWANE[:2], Oczekiwany('srednica', 20, 'otwory', 4))
        self.wykrywa('podano 1 z 4', POPRAWNY, o)
        self.assertEqual(opisy(replace(POPRAWNY, wymiary=(*POPRAWNY.wymiary[:2], sr(20, '4×Ø20'))), o), [])

    def test_powtorzenie_i_zamkniety_lancuch(self):
        self.wykrywa('podany dwa razy', replace(POPRAWNY, wymiary=(*POPRAWNY.wymiary, dl(0, 80, -30))))
        self.wykrywa('zamknięty łańcuch', replace(POPRAWNY, wymiary=(*POPRAWNY.wymiary, dl(25, 80, 20))))

    def test_faza_opisana_podwojnie(self):
        o = (*OCZEKIWANE, Oczekiwany('faza', 1.5, 'czoła', 2))
        r = replace(POPRAWNY, opisy=('2× 1.5 × 45°',))
        self.assertEqual(opisy(r, o), [])
        self.wykrywa('osobne wymiary', replace(r, wymiary=(*r.wymiary, dl(0, 1.5, -20))), o)

    def test_kolejnosc_i_odstep_linii(self):
        self.wykrywa('leży dalej', replace(POPRAWNY, wymiary=(dl(0, 80, 20), dl(0, 25, 30), sr(20))))
        self.wykrywa('mm od siebie', replace(POPRAWNY, wymiary=(dl(0, 80, 24), dl(0, 25, 20), sr(20))))

    def test_polozenie_rzutow_w_obu_metodach(self):
        usa = replace(POPRAWNY, metoda='A', symbol='A', rzuty=(FRONT, replace(GORA, y=50), replace(LEWY, x=-70)))
        self.assertEqual(opisy(usa), [])
        self.wykrywa('z góry leży po złej', replace(POPRAWNY, metoda='A', symbol='A'))
        self.wykrywa('symbol w tabliczce', replace(usa, symbol='E'))

    def test_zbedny_rzut_i_brak_osi(self):
        self.wykrywa('taki sam', replace(POPRAWNY, rzuty=(FRONT, replace(GORA, podpis=(1,)))))
        self.wykrywa('nie ma osi', replace(POPRAWNY, rzuty=(replace(FRONT, osie=0),)))

    def test_krotnosc(self):
        self.assertEqual([krotnosc(t) for t in ('2× 1 × 45°', '1 × 45°', '1.5 × 45°', '4×Ø9', '2× M8 – 6H', 'Ø9')], [2, 1, 1, 4, 2, 1])

    def test_raport_pokazuje_czesc_bez_rysunku(self):
        tekst = raport([('Wałek', []), ('Gwint', 'RuntimeError: brak rzutu')], 'Autotest')
        self.assertIn('Bez błędów: 1 z 2', tekst)
        self.assertIn('RYSUNEK NIE POWSTAŁ', tekst)
        self.assertNotIn(BLAD, tekst)


class TestRzutowania(unittest.TestCase):
    BLOKI = {'F': (50, 150, 100, 160), 'G': (60, 140, 40, 90), 'L': (170, 210, 105, 150), 'S': (170, 240, 30, 85)}
    SRODKI = {'F': (100, 130), 'G': (100, 65), 'L': (190, 130), 'S': (205, 60)}

    def po(self):
        ruch = odbicie(self.BLOKI, self.SRODKI, 'F')
        return {n: (x + ruch[n][0], y + ruch[n][1]) for n, (x, y) in self.SRODKI.items()}

    def test_strony_sie_zamieniaja_a_linie_zostaja(self):
        p = self.po()
        self.assertGreater(p['G'][1], p['F'][1])
        self.assertLess(p['L'][0], p['F'][0])
        self.assertEqual((p['G'][0], p['L'][1]), p['F'])

    def test_wymiary_miedzy_rzutami_nie_zachodza_na_siebie(self):
        """Długi pas wymiarów pod głównym rzutem po zmianie stoi z niewłaściwej strony; górny rzut musi się odsunąć."""
        bloki = {'F': (50, 150, 80, 160), 'G': (60, 140, 40, 90)}
        ruch = odbicie(bloki, {'F': (100, 130), 'G': (100, 65)}, 'F')
        self.assertGreater(bloki['G'][2] + ruch['G'][1], bloki['F'][3] + ruch['F'][1])

    def test_izometria_omija_tabliczke_i_rzuty(self):
        bloki, srodki = {'F': (30, 130, 120, 200), 'I': (150, 200, 150, 200)}, {'F': (80, 170), 'I': (175, 160)}
        tabliczka = (0, 90, 0, 170)
        ruch = zmiesc(odbicie(bloki, srodki, 'F'), bloki, srodki, 'F', (0, 300, 0, 220), [tabliczka])
        r = {n: (b[0] + ruch[n][0], b[1] + ruch[n][0], b[2] + ruch[n][1], b[3] + ruch[n][1]) for n, b in bloki.items()}
        for a, b in ((r['F'], r['I']), (r['F'], tabliczka), (r['I'], tabliczka)):
            self.assertTrue(a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2], (a, b))

    def test_kraj_wyznacza_tylko_ustawienie_poczatkowe(self):
        self.assertEqual([domyslna_metoda(k) for k in ('en_US', 'pl_PL', 'en_GB', 'fr_CA', 'C')], ['A', 'E', 'E', 'A', 'E'])


if __name__ == '__main__':
    unittest.main()
