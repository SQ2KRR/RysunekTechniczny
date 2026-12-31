"""Zasady dodane po próbach na częściach warsztatowych: dźwignia, koło pasowe, jaskółczy ogon, żebro, nakrętka. Bez FreeCAD."""
import sys
import unittest
from dataclasses import replace
from math import radians, tan
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_autotest import Rysunek, Rzut, Wymiar, ocen  # noqa: E402
from rt_cechy import Cecha, zaproponuj_osie, zgodnosc_z_bryla  # noqa: E402
from rt_format_wymiaru import format_liczbowy  # noqa: E402
from rt_gwint_wewnetrzny import nominalna  # noqa: E402
from rt_osie_klasyczne import os_walka, ramki_walka  # noqa: E402
from rt_plan_wymiarow import Wymiar as Napis, obrys_napisu, obszar_napisu  # noqa: E402
from rt_porzadek_wymiarow import Linia, przesuniecia, srodek_napisu  # noqa: E402
from rt_rowki_pochyle import rowek, rowki_toczone  # noqa: E402
from rt_widok_pogladowy import DOMYSLNY, najlepsze_znaki, osie_ze_znakow  # noqa: E402

X, Y, Z = (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)


def plaska(nr, os, pole):
    return Cecha('C', nr, 'plaska', pole, os=os)


def walec(nr, r, dl, os=X, srodek=(0., 0., 0.), strona='zewnetrzna'):
    return Cecha('C', nr, 'walcowa', 6.283 * r * dl, os=os, srodek=srodek, promien=r, dlugosc=dl, strona=strona, pelna=True)


class TestKierunkuRzutu(unittest.TestCase):
    WSPORNIK = [plaska(1, Z, 3600), plaska(2, (0, 0, -1), 4000), plaska(3, X, 2600), plaska(4, (-1, 0, 0), 3000),
                plaska(5, (.6247, 0, .7809), 512), plaska(6, Y, 2300), plaska(7, (0, -1, 0), 2300)]

    def test_skos_zebra_nie_ustawia_rzutu(self):
        n, x = zaproponuj_osie(self.WSPORNIK)
        self.assertAlmostEqual(max(map(abs, n)), 1)
        self.assertAlmostEqual(max(map(abs, x)), 1)

    def test_kierunek_ukosny_ma_mala_zgodnosc(self):
        self.assertLess(zgodnosc_z_bryla((.6247, 0, .7809), self.WSPORNIK), .5)
        self.assertGreater(zgodnosc_z_bryla(Z, self.WSPORNIK), .9)

    def test_walek_z_gwintem_i_faza_lezy_poziomo(self):
        czesc = [walec(1, 12, 30, Z), walec(2, 8, 32, Z), plaska(3, Z, 200), plaska(4, (0, 0, -1), 450), Cecha('C', 5, 'stozkowa', 60)]
        os = os_walka(czesc)
        self.assertEqual(tuple(map(abs, os)), Z)
        self.assertTrue(all(abs(x[2]) == 1 for _, x in ramki_walka(os, czesc)))

    def test_plyta_z_nadlewem_nie_jest_walkiem(self):
        self.assertIsNone(os_walka([walec(1, 10, 8, Z), plaska(2, Z, 8000), plaska(3, X, 900), plaska(4, Y, 900)]))


class TestRowkaPochylego(unittest.TestCase):
    def test_jaskolczy_ogon(self):
        d = 10 / tan(radians(60))
        r = rowek(((0, 15, 25), (0, 45, 25)), ((0, 15 - d, 15), (0, 45 + d, 15)))
        self.assertTrue(r.jaskolczy)
        self.assertAlmostEqual(r.kat, 60)
        self.assertAlmostEqual(r.szerokosc, 30)

    def test_rowek_klinowy_kola(self):
        d = 11 * tan(radians(19))
        k, = rowki_toczone([(3.5, 3.5 + d, 45, 34), (16.5 - d, 16.5, 34, 45)], [45, 34, 20])
        r = rowek(((k.od, 45, 0), (k.do, 45, 0)), ((k.dno_od, 34, 0), (k.dno_do, 34, 0)))
        self.assertFalse(r.jaskolczy)
        self.assertAlmostEqual(r.kat, 38)
        self.assertAlmostEqual(k.do - k.od, 13)

    def test_dwa_rowki_z_jednym_opisem_dna(self):
        stozki = [(3, 7, 45, 34), (12, 16, 34, 45), (22, 26, 45, 34), (31, 35, 34, 45)]
        self.assertEqual(len(rowki_toczone(stozki, [45, 34])), 2)

    def test_zwykly_stozek_i_prostokat_to_nie_rowki(self):
        self.assertEqual(rowki_toczone([(0, 10, 15, 10)], [15, 10]), [])
        self.assertIsNone(rowek(((0, 0), (10, 0)), ((0, -5), (10, -5))))
        self.assertIsNone(rowek(((0, 0), (10, 0)), ((0, -5), (6, -5))))


class TestNapisow(unittest.TestCase):
    def test_zera_koncowe(self):
        self.assertEqual([format_liczbowy(w, 'DistanceX')[0] for w in (25.000002, 18.9, 9.925278)], ['25', '18,9', '9,93'])

    def test_rzeczywisty_napis_jest_mniejszy_od_planowanego(self):
        n = Napis('a', 'DistanceX', (0, 0), (20, 0), 20., 3.5, '20')
        a, b = obrys_napisu(n, (0, 0)), obszar_napisu(n, (0, 0))
        self.assertLess(a[1] - a[0], b[1] - b[0])
        self.assertLess(a[3] - a[2], b[3] - b[2])

    def test_napis_na_krotkiej_linii_stoi_za_grotem(self):
        self.assertGreater(srodek_napisu(Linia('a', 0, 3, 6, True)), 3 + 6 / 2)

    def test_napis_ustepuje_linii_pomocniczej_dalszego_wymiaru(self):
        """„30” od krawędzi i rozstaw 96, którego linia przechodzi 12 mm od krawędzi, czyli przez środek napisu."""
        ruch = przesuniecia([Linia('30', 0, 30, 6), Linia('96', 14, 110, 6)])
        self.assertGreater(abs(ruch['30']), 0)
        self.assertNotIn('96', ruch)

    def test_brak_miejsca_na_przesuniecie(self):
        self.assertIsNone(przesuniecia([Linia('8', 0, 8, 6), Linia('94', 4, 98, 6)])['8'])


class TestGwintuWOtworze(unittest.TestCase):
    def test_metryczny_calowy_i_nieznany(self):
        self.assertEqual(nominalna(16., 2.), (16., ''))
        self.assertEqual(nominalna(16.4, 2.), (16., ''))      # luz do druku powiększa bruzdę
        self.assertEqual(nominalna(6.35, 25.4 / 20)[1], '1/4-20 UNC')
        self.assertIsNone(nominalna(17., 3.3))


class TestIzometrii(unittest.TestCase):
    def test_zwykly_kierunek_wygrywa_przy_podobnym_wyniku(self):
        self.assertEqual(najlepsze_znaki({DOMYSLNY: 10., (-1, -1, 1): 10.5}), DOMYSLNY)

    def test_otwarta_strona_wygrywa(self):
        self.assertEqual(najlepsze_znaki({DOMYSLNY: 10., (-1, -1, 1): 14., (-1, -1, -1): 14.}), (-1, -1, 1))

    def test_osie_sa_prostopadle_i_nie_do_gory_nogami(self):
        n, x = osie_ze_znakow(X, Y, (-1, 1, 1))
        self.assertAlmostEqual(sum(a * b for a, b in zip(n, x)), 0)
        gora = n[0] * x[1] - n[1] * x[0]
        self.assertGreater(gora, 0)


class TestNowychZasad(unittest.TestCase):
    RZUT = Rzut('Przód', 'Front', 0, 0, (80, 20), (1,), 1)

    def opisy(self, *wymiary, rzuty=None, przekroje=0, **dane):
        r = Rysunek('E', 'E', 1., rzuty or (self.RZUT,), wymiary, (), **dane)
        return ' '.join(w.opis for w in ocen(r, (), False, przekroje))

    def test_jednakowe_promienie(self):
        r6 = Wymiar('R6', 'F', 6, 'R6')
        self.assertIn('wystarczy jeden wymiar z krotnością', self.opisy(r6, r6))
        self.assertEqual(self.opisy(replace(r6, napis='4×R6')), '')

    def test_zbedne_zera(self):
        self.assertIn('zbędne zero', self.opisy(Wymiar('a', 'F', 25, '25,00')))
        self.assertEqual(self.opisy(Wymiar('a', 'F', 100, '100'), Wymiar('b', 'F', 10.05, '10,05')), '')

    def test_rzut_ukosny_ramka_i_przekroje(self):
        self.assertIn('ukośnie', self.opisy(rzuty=(replace(self.RZUT, prosty=False),)))
        self.assertIn('poza ramkę', self.opisy(poza_ramka=('100',)))
        self.assertIn('przekrojów jest 0', self.opisy(przekroje=2))


if __name__ == '__main__':
    unittest.main()
