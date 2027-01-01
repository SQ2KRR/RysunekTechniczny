"""Panel w standardzie dodatków SQ2KRR: wspólny przełącznik trybu, opisy wszystkich kontrolek, główny przycisk nad pomocniczymi.

Wymaga FreeCAD z oknem i aktywnym środowiskiem Rysunek Techniczny; bez niego testy są pomijane.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

try:
    import FreeCAD as App
    OKNO = bool(App.GuiUp)
except ImportError:
    OKNO = False

if OKNO:
    import rt_panel
    import rt_studio_ui as S
    from rt_panel_wspolny import PrzelacznikTrybu, bez_podpowiedzi


@unittest.skipUnless(OKNO, 'Wymaga FreeCAD z oknem')
class PanelWStandardzie(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rt_panel.pokaz()
        cls.panel = rt_panel._panel

    def test_tryb_prosty_zostawia_cztery_kroki(self):
        p = self.panel
        self.assertIsInstance(p.tryb, PrzelacznikTrybu)
        p.tryb.setChecked(False)
        self.assertTrue(p.krok_wiecej.isHidden() and p.krok_z.isHidden())
        self.assertFalse(p.pref.GetBool('TrybZaawansowany', True))
        p.tryb.setChecked(True)
        self.assertFalse(p.krok_wiecej.isHidden() or p.krok_z.isHidden())
        self.assertTrue(p.krok_wiecej.przycisk.isChecked() or p.krok_z.przycisk.isChecked(), 'przełączenie pokazuje nastawy, nie same zwinięte karty')
        p.tryb.setChecked(False)

    def test_kazda_kontrolka_ma_opis_takze_w_rozwinietych_kartach(self):
        p = self.panel
        kroki = p.findChildren(S.Krok)
        otwarte = [k.przycisk.isChecked() for k in kroki]
        p.tryb.setChecked(True)
        for k in kroki:
            k.otworz(True)
        try:
            self.assertEqual(bez_podpowiedzi(p), [])
        finally:
            for k, stan in zip(kroki, otwarte):
                k.otworz(stan)
            p.tryb.setChecked(False)

    def test_glowny_przycisk_stoi_nad_pomocniczymi(self):
        pasek = self.panel.pasek
        self.assertIs(pasek.pion.itemAt(0).widget(), self.panel.glowny)
        self.assertIs(pasek.pion.itemAt(1).layout(), pasek.u)
        self.assertGreaterEqual(pasek.u.count(), 2)


if __name__ == '__main__':
    unittest.main()
