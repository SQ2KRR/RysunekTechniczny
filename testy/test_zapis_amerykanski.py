"""Zapis ASME Y14.5, gwinty calowe i układ napisów poziomych; same liczby, bez FreeCAD."""
import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_gwinty_calowe import SZEREGI, dane, dopasuj  # noqa: E402
from rt_porzadek_wymiarow import Linia, mijanka, pasy, srodek_napisu  # noqa: E402
from rt_rzutowanie import nachodzi, zmiesc, zsuniecie  # noqa: E402
from rt_zapis_asme import MOLET, podpis_przekroju, zapisz  # noqa: E402

CZCIONKI = Path(__file__).resolve().parents[1] / 'RysunekTechniczny' / 'czcionki'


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


class TestPodpisuPrzekroju(unittest.TestCase):
    def test_section_w_kazdym_jezyku_okna(self):
        for t in ('Przekrój A–A', 'Section A–A', 'Сечение A–A'):
            self.assertEqual(podpis_przekroju(t), 'SECTION A-A')

    def test_odstepy_i_wlasny_podpis_zostaja(self):
        self.assertEqual(podpis_przekroju('Przekrój B–B  '), 'SECTION B-B  ')
        self.assertEqual(podpis_przekroju('Otwór pod wkręt'), 'OTWÓR POD WKRĘT')


class TestPisma(unittest.TestCase):
    def znaki(self, plik, tekst):
        """Numery znaków po zastosowaniu reguł kroju, czyli to, co trafi na papier."""
        hb = importlib.import_module('uharfbuzz')
        kroj = hb.Font(hb.Face(hb.Blob.from_file_path(str(CZCIONKI / plik))))
        bufor = hb.Buffer()
        bufor.add_str(tekst)
        bufor.guess_segment_properties()
        hb.shape(kroj, bufor)
        return [z.codepoint for z in bufor.glyph_infos]

    @unittest.skipUnless(importlib.util.find_spec('uharfbuzz'), 'wymaga pakietu uharfbuzz')
    def test_polski_przecinek_staje_sie_kropka(self):
        cale, mm = 'RysunekASMEInch.ttf', 'RysunekASMEMetric.ttf'
        self.assertEqual(self.znaki(cale, '0,787'), self.znaki(cale, '0.787'))
        self.assertEqual(self.znaki(cale, '0,787')[1:], self.znaki(cale, '.787'))
        self.assertNotIn(self.znaki(cale, '0')[0], self.znaki(cale, '0,787'))
        self.assertEqual(self.znaki(cale, '10,787'), [*self.znaki(cale, '10'), *self.znaki(cale, '.787')])
        self.assertEqual(self.znaki(mm, '0,5'), [*self.znaki(mm, '0'), *self.znaki(mm, '.5')])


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
    def test_powiazane_rzuty_ustepuja_przekrojowi(self):
        """Po powrocie z Europy do USA przekrój lądował na widoku z góry, bo tylko on szukał miejsca."""
        bloki = {'przod': (70., 130., 40., 80.), 'gora': (70., 130., 90., 110.), 'przekroj': (60., 120., 85., 105.)}
        poczatki = {'przod': (100., 60.), 'gora': (100., 100.), 'przekroj': (90., 95.)}
        ruch = zmiesc(dict.fromkeys(bloki, (0., 0.)), bloki, poczatki, 'przod', (0., 180., 0., 120.), [])
        self.assertEqual(nachodzi(bloki, ruch), 0.)
        self.assertEqual(ruch['przod'][0], ruch['gora'][0])

    def test_rzut_boczny_staje_przy_glownym_i_na_jego_linii(self):
        bloki = {'przod': (0, 100, 0, 50), 'bok': (200, 240, 0, 50)}
        ruch = zsuniecie(bloki, {'przod': (50, 25), 'bok': (220, 25)}, 'przod')
        self.assertEqual(ruch['przod'], (0., 0.))
        self.assertEqual(ruch['bok'], (-95., 0.))


if __name__ == '__main__':
    unittest.main()
