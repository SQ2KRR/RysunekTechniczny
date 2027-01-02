"""Głębokość gwintu krótszego od otworu oraz przekrój ustawiony w rzucie; same liczby, bez FreeCAD."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_dane_gwintow import GwintMetryczny, konce_gwintu, zakres_czesciowy  # noqa: E402
from rt_rozpoznanie_cech import Cecha, Os, opis_gwintu  # noqa: E402
from rt_rzutowanie import plan_metody  # noqa: E402
from rt_uklad import uklad_zwarty  # noqa: E402
from rt_zapis_asme import zapisz  # noqa: E402

M6 = GwintMetryczny('Hole', 'Hole', 6., 1., '6H', False)
OS_Z = Os((0., 0., 0.), (0., 0., 1.))


def operacja(**zmiany):
    dane = dict(ThreadDepthType='Dimension', ThreadDepth=SimpleNamespace(Value=10.), StartType='Profile plane', Reversed=False)
    return SimpleNamespace(**{**dane, **zmiany})


def otwor(zakres, czesc=None, faza=0., przelotowy=False):
    dane = dict(gwint=M6, przelotowy=przelotowy)
    if czesc:
        dane.update(zakres_gwintu=czesc, faza_wlotu=faza)
    return Cecha('gwint', '', (), OS_Z, 5., zakres, dane)


class TestDlugosciGwintu(unittest.TestCase):
    def test_konce_z_operacji(self):
        self.assertEqual(konce_gwintu(operacja(), (1, 2, 20), (0, 0, 1)), ((1, 2, 20), (1, 2, 10.)))
        self.assertEqual(konce_gwintu(operacja(Reversed=True), (1, 2, 20), (0, 0, 1)), ((1, 2, 20), (1, 2, 30.)))

    def test_gwint_do_dna_nie_ma_osobnych_koncow(self):
        self.assertEqual(konce_gwintu(operacja(ThreadDepthType='Hole Depth'), (0, 0, 0), (0, 0, 1)), ())

    def test_zakres(self):
        self.assertEqual(zakres_czesciowy((5., 20.), (20., 10.)), (10., 20.))
        self.assertIsNone(zakres_czesciowy((5., 20.), (20., 5.)))
        self.assertIsNone(zakres_czesciowy((5., 20.), (21., 0.)))

    def test_gwint_poza_otworem_nie_jest_zgadywany(self):
        for gwint in ((40., 30.), (15., 10.)):
            with self.subTest(gwint), self.assertRaises(ValueError):
                zakres_czesciowy((5., 20.), gwint)

    def test_opis_podaje_obie_glebokosci(self):
        self.assertEqual(opis_gwintu(otwor((5., 20.), (10., 20.))), 'M6 – 6H, gł. 10 / Ø5, gł. 15')
        self.assertEqual(opis_gwintu(otwor((5., 19.), (10., 19.), faza=1.)), 'M6 – 6H, gł. 10 / Ø5, gł. 15')
        self.assertEqual(opis_gwintu(otwor((0., 20.), (10., 20.), przelotowy=True)), 'M6 – 6H, gł. 10 / Ø5')

    def test_gwint_na_calej_dlugosci_bez_zmian(self):
        self.assertEqual(opis_gwintu(otwor((5., 20.))), 'M6 – 6H, gł. 15')
        self.assertEqual(opis_gwintu(otwor((0., 20.), przelotowy=True)), 'M6 – 6H')

    def test_zapis_amerykanski(self):
        self.assertEqual(zapisz('M6 – 6H, gł. 10 / Ø5, gł. 15', cale=False), 'M6X1-6H ↧ 10 / Ø5 ↧ 15')
        self.assertEqual(zapisz('M6 – 6H, gł. 10 / Ø5, gł. 15', cale=True), 'M6X1-6H ↧ .394 / Ø.197 ↧ .591')


class TestPrzekrojuWRzucie(unittest.TestCase):
    def plan(self, rozmiary, przekroj, arkusz='Auto', **reszta):
        return uklad_zwarty(*rozmiary, False, False, przekroj, arkusz, 'iso', **reszta)

    def test_klocek_z_forum_ma_przekroj_pod_rzutem(self):
        for arkusz in ('Auto', 'A3', 'A4'):
            with self.subTest(arkusz):
                p = self.plan((30, 25, 10), 'Poziomy', arkusz)
                self.assertAlmostEqual(p['x'], p['sx'])
                self.assertLess(p['sy'], p['y'])

    def test_trzeci_kat_stawia_go_nad_rzutem(self):
        p = plan_metody(self.plan((30, 25, 10), 'Poziomy'), 'A')
        self.assertAlmostEqual(p['x'], p['sx'])
        self.assertGreater(p['sy'], p['y'])

    def test_przekroj_pionowy_stoi_obok(self):
        p = self.plan((30, 25, 10), 'Pionowy')
        self.assertAlmostEqual(p['y'], p['sy'])

    def test_obok_widoku_z_lewej_przekroj_zostaje_pod_glownym(self):
        p = uklad_zwarty(30, 25, 20, True, False, 'Poziomy', 'Auto', 'iso')
        self.assertAlmostEqual(p['x'], p['sx'])
        self.assertLess(p['sy'], p['y'])
        p = uklad_zwarty(30, 25, 20, False, True, 'Pionowy', 'Auto', 'iso')
        self.assertAlmostEqual(p['y'], p['sy'])
        self.assertGreater(p['sx'], p['x'])

    def test_trzy_rzuty_zostawiaja_przekroj_na_przekatnej(self):
        p = uklad_zwarty(80, 40, 50, True, True, 'Poziomy', 'Auto', 'iso')
        self.assertGreater(p['sx'], p['x'])
        self.assertLess(p['sy'], p['y'])

    def test_reczna_podzialka_zostaje(self):
        self.assertEqual(self.plan((30, 25, 10), 'Poziomy', skala=1)['skala'], 1)


if __name__ == '__main__':
    unittest.main()
