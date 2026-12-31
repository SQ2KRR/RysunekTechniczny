"""Ile wymiarów dostaje rysunek i co mówi plansza o nazwie modelu i jego częściach."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as O

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_dane_tabliczki import domyslna_nazwa, nazwa_dokumentu  # noqa: E402
from rt_faktury import PLASZCZYZNA, Faktura, do_slownika, napis, ze_slownika  # noqa: E402
from rt_granice import granica  # noqa: E402
from rt_ile_wymiarow import ZAKRESY, powod_gabarytow  # noqa: E402
from rt_plansza_epoki import Liternictwo, Opcje, Plansza, plansza, teksty_epoki  # noqa: E402
from rt_scena_epoki import Figura  # noqa: E402


class TestZakresu(unittest.TestCase):
    def test_pojedyncza_czesc_ma_komplet(self):
        self.assertEqual(powod_gabarytow('auto', 1, 300), '')

    def test_o_zespole_decyduje_liczba_czesci_a_nie_scian(self):
        duzo = granica('czesci_zespolu') + 1
        self.assertIn(str(duzo), powod_gabarytow('auto', duzo, 40))
        self.assertEqual(powod_gabarytow('auto', granica('czesci_zespolu'), 400), '')

    def test_reczny_wybor_ma_pierwszenstwo(self):
        self.assertEqual(powod_gabarytow('wszystkie', 175, 700), '')
        self.assertTrue(powod_gabarytow('gabaryty', 1, 10))

    def test_bardzo_duzy_model_zostaje_przy_gabarytach(self):
        for zakres in ZAKRESY:
            self.assertTrue(powod_gabarytow(zakres, 1, granica('wymiary') + 1))


class TestNazwy(unittest.TestCase):
    def test_niezapisany_dokument(self):
        self.assertTrue(domyslna_nazwa('Nienazwany1'))
        self.assertFalse(domyslna_nazwa('Mikrofon'))

    def test_jedyny_zespol_daje_nazwe(self):
        zespol, luzna = O(Label='Mikrofon', Group=[], TypeId='App::Part'), O(Label='Śruba', TypeId='Part::Feature')
        self.assertEqual(nazwa_dokumentu(O(Label='Nienazwany', RootObjects=[zespol, luzna])), 'Mikrofon')
        self.assertEqual(nazwa_dokumentu(O(Label='Nienazwany', RootObjects=[luzna])), 'Nienazwany')
        self.assertEqual(nazwa_dokumentu(O(Label='Statyw', RootObjects=[zespol])), 'Statyw')


class TestLeonarda(unittest.TestCase):
    FIGURA = Figura('Izometria', 'izometria', (((0., 0.), (40., 0.), (40., 30.), (0., 0.)),), ('zarys',), (), (), (), (), {}, {}, (), None, (0., 0., 1.), (), {})

    def svg(self, **teksty):
        opcje = Opcje(format='A4', pion=False, faktura=0, teksty=teksty)
        return plansza([self.FIGURA], 'leonardo', {'Nazwa': 'mikrofon', '_opis': ('Gabaryt 1 × 2 × 3 mm.',)}, opcje, Liternictwo())

    def test_nazwa_jest_tytulem(self):
        wynik = self.svg()
        self.assertIn('id="tytul"', wynik.svg)
        self.assertNotIn('Mikrofon', wynik.teksty['notatki'])

    def test_ukryty_tytul_wraca_do_notatek(self):
        wynik = self.svg(tytul='-')
        self.assertNotIn('id="tytul"', wynik.svg)
        self.assertIn('Mikrofon', wynik.teksty['notatki'])

    def test_legenda_tylko_widocznych_liter_i_z_nazwami(self):
        p = Plansza([self.FIGURA], 'leonardo', {'Nazwa': 'x', '_czesci': ('Korpus', 'Siatka')}, Opcje(format='A4', pion=False), Liternictwo())
        p.legenda_liter = (('a', 'część 1'), ('b', 'część 2'), ('c', 'otwór Ø5'))
        p.uzyte_litery = {'część 2', 'otwór Ø5'}
        self.assertEqual([(a, p.objasnienie(b)) for a, b in p.litery_uzyte()], [('b', 'Siatka'), ('c', 'otwór Ø5')])

    def test_tytul_ma_wartosc_domyslna(self):
        self.assertEqual(teksty_epoki('leonardo', {'Nazwa': 'Statyw'})['tytul'], 'Statyw')


class TestSiatki(unittest.TestCase):
    def test_opis_i_zapis(self):
        f = Faktura(PLASZCZYZNA, (0., 0., 0.), (0., 0., 1.), (1., 0., 0.), (0., 1., 0.), (((0., 0.), (9., 0.), (9., 9.)),), ((45., 1.5),), .6, rodzaj='siatka')
        self.assertEqual(napis(f), ('Siatka z drutów', 1.5))
        self.assertEqual(ze_slownika(do_slownika(f)), f)


if __name__ == '__main__':
    unittest.main()
