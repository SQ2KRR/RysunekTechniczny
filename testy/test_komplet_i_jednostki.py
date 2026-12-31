"""Komplet położeń, cale, arkusze ANSI i duże modele na samych liczbach, bez FreeCAD."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_dlugosci_walka import Stopien, rowki_poprzeczne  # noqa: E402
from rt_duzy_model import minuty, umownie  # noqa: E402
from rt_jednostki import cale, domyslna_jednostka, format_calowy, napis_w_calach  # noqa: E402
from rt_komplet_wymiarow import Miejsce, braki  # noqa: E402
from rt_uklad import FORMATY, formaty_do_wyboru, nazwa_formatu  # noqa: E402


def zapis(wynik):
    return [(b.od, b.do, b.rozmiar) for b in wynik]


class TestKomplet(unittest.TestCase):
    BRZEGI = (0, 100)

    def test_os_otworu_mierzona_od_blizszego_brzegu(self):
        self.assertEqual(zapis(braki([Miejsce(0, 70, 70, 'oś')], [], self.BRZEGI)), [(100, 70, False)])

    def test_miejsce_osiagalne_lancuchem_nie_dostaje_wymiaru(self):
        self.assertEqual(braki([Miejsce(0, 30, 30, 'oś')], [(0, 80), (80, 30)], self.BRZEGI), [])

    def test_wneka_dostaje_rozmiar_i_polozenie(self):
        self.assertEqual(zapis(braki([Miejsce(0, 20, 60, 'wnęka')], [], self.BRZEGI)), [(20, 60, True), (0, 20, False)])

    def test_jednakowe_wneki_maja_jeden_rozmiar(self):
        dwie = [Miejsce(0, 10, 30, 'wnęka', krotnosc=2), Miejsce(0, 60, 80, 'wnęka', krotnosc=0)]
        self.assertEqual([b for b in zapis(braki(dwie, [], self.BRZEGI)) if b[2]], [(10, 30, True)])


class TestRowekPodPierscien(unittest.TestCase):
    def test_rowek_nie_dzieli_czopu(self):
        czop, rowek = Stopien(0, 30, 10), Stopien(22, 23.3, 9.5)
        self.assertEqual(rowki_poprzeczne([czop, rowek]), ([czop], [rowek]))


class TestJednostki(unittest.TestCase):
    def test_domyslna_zalezy_od_kraju(self):
        self.assertEqual([domyslna_jednostka(r) for r in ('en_US', 'en-US', 'en_CA', 'pl_PL', '')], ['cal', 'cal', 'mm', 'mm', 'mm'])

    def test_format_zachowuje_przedrostek_i_gwint(self):
        self.assertEqual([format_calowy(f) for f in ('4×Ø%.2f', '%.2w', 'M16')], ['4×Ø%.3f', '%.3f', 'M16'])

    def test_faza(self):
        self.assertEqual(cale(25.4), '1.000')
        self.assertEqual(napis_w_calach('2× 1 × 45°'), '2× 0.039 × 45°')
        self.assertEqual(napis_w_calach('Przekrój A–A'), 'Przekrój A–A')


class TestArkusze(unittest.TestCase):
    def test_ansi(self):
        self.assertEqual(formaty_do_wyboru('AutoANSI'), ('ANSIA', 'ANSIB'))
        self.assertEqual(tuple(FORMATY['ANSIB']), (431.8, 279.4))
        self.assertEqual([nazwa_formatu(f) for f in ('A3', 'ANSIB')], ['A3', 'ANSI B'])


class TestDuzyModel(unittest.TestCase):
    def test_czas_rosnie_z_liczba_scian(self):
        self.assertEqual(minuty(100), 1)
        self.assertGreater(minuty(15000), 2 * minuty(7000))

    def test_molet_umowny_tylko_gdy_skraca_liczenie(self):
        self.assertTrue(umownie(1761, 58, 'auto', 150))
        self.assertFalse(umownie(1761, 1700, 'auto', 150))
        self.assertFalse(umownie(120, 8, 'auto', 150))
        self.assertTrue(umownie(120, 8, 'zawsze', 150))
        self.assertFalse(umownie(120, 120, 'zawsze', 150))
        self.assertFalse(umownie(1761, 58, 'nigdy', 150))


if __name__ == '__main__':
    unittest.main()
