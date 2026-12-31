"""Umowny molet, jawne granice liczenia i barwy plakatu; bez FreeCAD."""
import sys
import unittest
from math import cos, hypot, pi, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_cieniowanie_plakatu import SPOSOBY, Ustawienia, barwa  # noqa: E402
from rt_faktury import OBROT, Faktura, FakturaRzutu, do_slownika, linie_w_granicy, napis, rodziny, ze_slownika  # noqa: E402
from rt_gotowe_plakaty import GOTOWE, przemaluj, rozpoznaj, stylizacja  # noqa: E402
from rt_granice import GRANICE, granica, przekroczona  # noqa: E402
from rt_motywy_plakatu import MOTYWY, NAJMNIEJSZY_KONTRAST, kontrast, mieszaj  # noqa: E402
from rt_styl_plakatu import DOMYSLNE, LISTY, ZAKRESY, ustawienia  # noqa: E402
from rt_tlo_modelu import RODZAJE, svg  # noqa: E402


def molet(podzialka=1.6, promien=20.):
    obwod = 2 * pi * promien
    return Faktura(OBROT, (0., 0., 0.), (1., 0., 0.), (0., 1., 0.), (0., 0., 1.), (((0, 0), (13, 0), (13, obwod), (0, obwod)),),
                   ((0., podzialka),), .5, promien, ((0., promien), (13., promien)))


class TestMoletu(unittest.TestCase):
    def test_prosty_molet_z_polozenia_zabkow(self):
        slad = [(0, 0), (10, 0), (10, 1), (0, 1)]
        (kat, odstep), = rodziny([(5, i * 1.6) for i in range(40)], slad)
        self.assertAlmostEqual(kat % 180, 0, 1)
        self.assertAlmostEqual(odstep, 1.6)

    def test_punkty_leza_na_walcu(self):
        f = molet()
        for y in (0, 10, 55):
            (px, py, pz), norm = f.punkt(3, y)
            self.assertAlmostEqual(px, 3)
            self.assertAlmostEqual(hypot(py, pz), 20)
            self.assertAlmostEqual(norm[1] * py + norm[2] * pz, 20)

    def test_zapis_w_dokumencie(self):
        self.assertEqual(ze_slownika(do_slownika(molet())), molet())

    def test_wzor_rzednie_zamiast_sie_urywac(self):
        rzut = [FakturaRzutu(molet(.5), lambda *_: True, 1.)]
        geste, _ = linie_w_granicy(rzut, .4, 10000)
        rzadkie, odstep = linie_w_granicy(rzut, .4, 50)
        self.assertGreater(len(geste), len(rzadkie))
        self.assertTrue(rzadkie)
        self.assertGreater(odstep, .4)

    def test_opis_moletu(self):
        self.assertEqual(napis(molet()), ('Molet prosty', 1.6))


class TestGranic(unittest.TestCase):
    def test_wartosci_domyslne_mieszcza_sie_w_zakresie(self):
        for g in GRANICE.values():
            with self.subTest(g.klucz):
                self.assertTrue(g.najmniej <= g.domyslna <= g.najwiecej)
                self.assertEqual(granica(g.klucz), g.domyslna)

    def test_komunikat_mowi_gdzie_zmienic(self):
        tekst = przekroczona('wymiary', 3000)
        for fragment in ('2000', '3000', 'Granice liczenia'):
            self.assertIn(fragment, tekst)


class TestPlakatu(unittest.TestCase):
    def test_napisy_czytelne_na_kazdym_papierze(self):
        for klucz, m in MOTYWY.items():
            with self.subTest(klucz):
                self.assertGreater(kontrast(m.tlo, m.tusz), NAJMNIEJSZY_KONTRAST)
                self.assertGreater(kontrast(m.tlo2 or m.tlo, m.tusz), NAJMNIEJSZY_KONTRAST)

    def test_gotowe_style_maja_poprawne_ustawienia(self):
        for g in GOTOWE.values():
            with self.subTest(g.klucz):
                u = stylizacja(g, {})
                self.assertEqual({k: v for k, v in ustawienia(u).items() if k != 'podklad'}, {k: v for k, v in u.items() if k != 'podklad'})
                self.assertEqual(rozpoznaj(g.model, g.papier, g.kompozycja, u), g.klucz)

    def test_kazdy_styl_ma_miniature(self):
        katalog = Path(__file__).resolve().parents[1] / 'RysunekTechniczny' / 'zasoby_epoki' / 'miniatury_plakatu'
        self.assertEqual({p.stem for p in katalog.glob('*.jpg')}, set(GOTOWE))

    def test_gotowy_styl_nie_kasuje_wlasnych_tekstow(self):
        moje = {**DOMYSLNE, 'pola': 'Własne pola', 'tytul1': 'Montaż', 'tekst1': 'Dokręć śruby.'}
        u = stylizacja(GOTOWE['komiks'], moje)
        self.assertEqual((u['pola'], u['tytul1'], u['tekst1']), ('Własne pola', 'Montaż', 'Dokręć śruby.'))

    def test_wlasna_barwa_ramy_zostaje_po_zmianie_papieru(self):
        u = stylizacja(GOTOWE['noc'], {})
        self.assertEqual(przemaluj(u, 'noc', 'kremowy')['tusz'], MOTYWY['kremowy'].tusz)
        self.assertEqual(przemaluj({**u, 'tusz': '#123456'}, 'noc', 'kremowy')['tusz'], '#123456')

    def test_starsze_ustawienia_zachowuja_wyglad(self):
        u = ustawienia({'paleta': 'Miedź', 'cien': 60})
        self.assertEqual((u['cieniowanie'], u['tlo_modelu'], u['podcien'], u['kroj']), ('Gładkie', 'Brak', 'Brak', 'Kaligrafia'))

    def test_motyw_nie_wychodzi_poza_pole(self):
        import re
        for rodzaj in ('Promienie', 'Pasy'):
            tekst = ''.join(svg(rodzaj, (100, 80), 60, (10, 10, 180, 130), '#ff0000', .5))
            punkty = [tuple(map(float, p)) for d in re.findall(r' d="([^"]+)"', tekst) for p in re.findall(r'(-?[\d.]+) (-?[\d.]+)', d)]
            self.assertTrue(punkty)
            self.assertTrue(all(9.99 <= x <= 190.01 and 9.99 <= y <= 140.01 for x, y in punkty), rodzaj)

    def test_kazdy_motyw_cos_rysuje(self):
        for rodzaj in RODZAJE[1:]:
            with self.subTest(rodzaj):
                self.assertGreater(len(svg(rodzaj, (100, 80), 60, (0, 0, 200, 160), '#ff0000', .5, ('#111111', '#222222'))), 2)
        self.assertEqual(svg('Brak', (0, 0), 1, (0, 0, 1, 1), '#ff0000', 1), [])

    def test_cieniowanie_ciemnieje_w_cieniu(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('Brak numpy.')
        n = 4000
        xy = (np.linspace(0, 40, n), np.array([20 + 20 * sin(i) * cos(i / 7) for i in range(n)]))
        u = Ustawienia(.6, .2, 1., 10.)
        for sposob in SPOSOBY:
            with self.subTest(sposob):
                jasny, ciemny = (barwa(np, sposob, np.full((n, 3), 120.), np.full(n, j), u, xy).mean() for j in (.95, .1))
                self.assertGreater(jasny, ciemny)

    def test_mieszanie_barw(self):
        self.assertEqual(mieszaj('#000000', '#ffffff', .5), '#808080')

    def test_domyslne_ustawienia_sa_na_listach(self):
        self.assertTrue(all(DOMYSLNE[k] in v for k, v in LISTY.items()))
        self.assertTrue(all(a <= DOMYSLNE[k] <= b for k, (a, b, _) in ZAKRESY.items()))


if __name__ == '__main__':
    unittest.main()
