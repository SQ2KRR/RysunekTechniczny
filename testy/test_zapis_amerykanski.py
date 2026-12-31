"""Zapis ASME Y14.5, gwinty calowe i układ napisów poziomych; same liczby, bez FreeCAD."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_gwinty_calowe import SZEREGI, dane, dopasuj  # noqa: E402
from rt_porzadek_wymiarow import Linia, mijanka, pasy, srodek_napisu  # noqa: E402
from rt_rzutowanie import zsuniecie  # noqa: E402
from rt_zapis_asme import MOLET, zapisz  # noqa: E402


class TestZapisu(unittest.TestCase):
    CALE = {'4×Ø%.1f': '4X Ø%.3f', '2× 1 × 45°': '2X .039 X 45°', '%.1f°': '%.1f°', 'M16×1,5 – 6g': 'M16X1.5-6g',
            'M8 – 6H': 'M8X1.25-6H', '2× 1/4-20 UNC – 2B, gł. 14': '2X 1/4-20 UNC-2B ↧ .551',
            'Ø%.0f PCD; 6 × Ø9 (60°)': '6X Ø.354 EQL SP ON Ø%.3f BC', 'Molet prosty P1,6': 'STRAIGHT KNURL P .063'}

    def test_cale(self):
        for europejski, amerykanski in self.CALE.items():
            with self.subTest(europejski):
                self.assertEqual(zapisz(europejski, cale=True, nazwy_moletu=MOLET.items()), amerykanski)

    def test_milimetry_zostaja_milimetrami(self):
        self.assertEqual(zapisz('4×Ø%.1f', cale=False), '4X Ø%.1f')
        self.assertEqual(zapisz('1,5 × 45°', cale=False), '1.5 X 45°')

    def test_glebokosc_w_jezyku_programu(self):
        self.assertEqual(zapisz('M8 – 6H, depth 14', cale=False, slowa_glebokosci=(', depth',)), 'M8X1.25-6H ↧ 14')


class TestGwintow(unittest.TestCase):
    def test_wymiary_gwintu(self):
        d, p = dane('1/4', 'UNC')
        self.assertAlmostEqual(d, 6.35)
        self.assertAlmostEqual(p, 1.27)
        self.assertIsNone(dane('1/4', 'BSW'))

    def test_rozpoznanie_ze_zmierzonej_sruby(self):
        self.assertEqual(dopasuj(12.6, 25.4 / 13, .3), '1/2-13 UNC')
        self.assertEqual(dopasuj(4.7, 25.4 / 32, .3), '#10-32 UNF')
        self.assertEqual(dopasuj(12, 1.75, .3), '')

    def test_szeregi_nie_powtarzaja_tego_samego_gwintu(self):
        pary = [(r, z) for s in SZEREGI.values() for r, z in s.items()]
        self.assertEqual(len(pary), len(set(pary)))


class TestNapisowPoziomych(unittest.TestCase):
    def test_waski_wymiar_dostaje_napis_obok(self):
        self.assertEqual(srodek_napisu(Linia('a', 0, 40, 12, False)), 20)
        self.assertGreater(srodek_napisu(Linia('a', 0, 5, 12, True)), 5)

    def test_mijanka_przestawia_co_drugi_napis(self):
        linie = [Linia('a', 0, 30, 15), Linia('b', 0, 40, 15), Linia('c', 0, 50, 15)]
        ruchy = mijanka(linie, pasy(linie), 3.5, 5)
        self.assertEqual(ruchy['a'], ruchy['c'])
        self.assertEqual(ruchy['a'], -ruchy['b'])

    def test_za_krotka_linia_wyklucza_mijanke(self):
        linie = [Linia('a', 0, 12, 15), Linia('b', 0, 40, 15)]
        self.assertIsNone(mijanka(linie, pasy(linie), 3.5, 5))


class TestZsuniecia(unittest.TestCase):
    def test_rzut_boczny_staje_przy_glownym_i_na_jego_linii(self):
        bloki = {'przod': (0, 100, 0, 50), 'bok': (200, 240, 0, 50)}
        ruch = zsuniecie(bloki, {'przod': (50, 25), 'bok': (220, 25)}, 'przod')
        self.assertEqual(ruch['przod'], (0., 0.))
        self.assertEqual(ruch['bok'], (-95., 0.))


if __name__ == '__main__':
    unittest.main()
