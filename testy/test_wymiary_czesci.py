"""Zasady doboru i układu wymiarów na samych liczbach, bez FreeCAD."""
import sys
import unittest
from math import cos, pi, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_dlugosci_walka import do_podania, polacz, z_fazami  # noqa: E402
from rt_dopasowanie_ramki_cad import przesuniecie  # noqa: E402
from rt_gwint_zewnetrzny import dopasuj_helise, oznaczenie_metryczne, rozwin  # noqa: E402
from rt_porzadek_wymiarow import CIASNO, Linia, Odcinek, odleglosci, pasy, zbedne  # noqa: E402
from rt_widocznosc_krawedzi import indeksy_widoczne  # noqa: E402

X = (1., 0., 0.)


class TestDlugosciWalka(unittest.TestCase):
    CZOPY = [(1, 25, 10), (25, 65, 15), (65, 94, 12)]
    FAZY = [(0, 1, 10), (94, 95, 12)]

    def test_dlugosc_czopu_obejmuje_faze(self):
        s = polacz(z_fazami(self.CZOPY, self.FAZY))
        self.assertEqual([(x.od, x.do) for x in s], [(0, 25), (25, 65), (65, 95)])

    def test_kolnierz_w_srodku_zostaje_bez_wymiaru(self):
        s = polacz(z_fazami(self.CZOPY, self.FAZY))
        self.assertEqual(do_podania(s), [(0, 95), (0, 25), (65, 95)])

    def test_wal_schodkowy_w_jedna_strone(self):
        s = polacz(z_fazami([(0, 30, 12), (30, 62, 8)], []))
        self.assertEqual(do_podania(s), [(0, 62), (0, 30)])

    def test_gladki_walek_ma_jedna_dlugosc(self):
        self.assertEqual(do_podania(polacz(z_fazami([(0, 40, 5)], []))), [(0, 40)])


class TestPorzadku(unittest.TestCase):
    def test_zamkniety_lancuch_traci_najmniej_wazny_wymiar(self):
        w = [Odcinek('całość', X, 0, 80, 0), Odcinek('czop', X, 0, 25, 1), Odcinek('reszta', X, 25, 80, 2)]
        self.assertEqual(zbedne(w), ['reszta'])

    def test_powtorzony_wymiar(self):
        self.assertEqual(zbedne([Odcinek('a', X, 0, 25, 1), Odcinek('b', X, 0, 25, 2)]), ['b'])

    def test_ta_sama_para_na_innej_osi_nie_jest_powtorzeniem(self):
        self.assertEqual(zbedne([Odcinek('a', X, 0, 25, 1), Odcinek('b', (0., 1., 0.), 0, 25, 2)]), [])

    def test_krotszy_blizej_czesci(self):
        p = pasy([Linia('całość', 0, 80, 5), Linia('lewy', 0, 25, 5), Linia('prawy', 50, 80, 5)])
        self.assertEqual(p, {'lewy': 0, 'prawy': 0, 'całość': 1})

    def test_ciasny_odstep_miesci_napis(self):
        o = odleglosci({'a': 0, 'b': 1}, *CIASNO)
        self.assertGreaterEqual(o['b'] - o['a'], 1.6 * 3.5 - 1e-9)


class TestGwintu(unittest.TestCase):
    def test_oznaczenia(self):
        self.assertEqual(oznaczenie_metryczne(16, 2), 'M16')
        self.assertEqual(oznaczenie_metryczne(15.9, 2), 'M16')
        self.assertEqual(oznaczenie_metryczne(16, 1.5), 'M16 × 1,5')
        self.assertEqual(oznaczenie_metryczne(16, 2, lewy=True), 'M16 LH')

    def test_nieznany_skok_nie_dostaje_oznaczenia(self):
        self.assertEqual(oznaczenie_metryczne(16, 4), '')

    def helisa(self, skok, zwojow=5):
        katy = [2 * pi * zwojow * i / 100 for i in range(101)]
        zwiniete = [(k + pi) % (2 * pi) - pi for k in katy]
        return [skok * k / (2 * pi) for k in katy], rozwin(zwiniete), [8.] * 101

    def test_skok_helisy(self):
        skok, r = dopasuj_helise(*self.helisa(2.))
        self.assertAlmostEqual(skok, 2.)
        self.assertAlmostEqual(r, 8.)

    def test_lewy_gwint_ma_skok_ujemny(self):
        self.assertLess(dopasuj_helise(*self.helisa(-2.))[0], 0)

    def test_okrag_i_falista_linia_nie_sa_gwintem(self):
        self.assertIsNone(dopasuj_helise(*self.helisa(0.)))
        t, k, r = self.helisa(2.)
        self.assertIsNone(dopasuj_helise([a + sin(5 * b) * cos(b) for a, b in zip(t, k)], k, r))


class TestPrzesunieciaArkusza(unittest.TestCase):
    RAMKA, TABLICZKA = (0, 400, 0, 280), (220, 400, 0, 34)

    def test_rysunek_schodzi_z_tabliczki(self):
        dx, dy = przesuniecie(self.RAMKA, [(150, 350, 30, 200)], [self.TABLICZKA])
        self.assertEqual(dx, 0)
        self.assertGreater(30 + dy, 34)

    def test_gdy_dobrze_nic_sie_nie_rusza(self):
        self.assertEqual(przesuniecie(self.RAMKA, [(50, 200, 60, 200)], [self.TABLICZKA]), (0, 0))

    def test_brak_miejsca(self):
        self.assertIsNone(przesuniecie(self.RAMKA, [(2, 398, 20, 275)], [self.TABLICZKA]))


class TestKrawedziUkryteNaWidocznych(unittest.TestCase):
    """Otwór przelotowy ma pod widocznym okręgiem taki sam okrąg niewidoczny."""

    def test_pokrywajace_sie_okregi_nie_gubia_srednicy(self):
        okrag = {'srednica': 9}
        n = [{'indeks': 4, **okrag}, {'indeks': 7, **okrag}]

        def zgodne(a, b):
            return a['srednica'] == b['srednica']
        self.assertEqual(indeksy_widoczne(n, [okrag], [okrag], zgodne, kolejnosc=True), (4,))
        self.assertEqual(indeksy_widoczne(n, [okrag], [okrag], zgodne, kolejnosc=False), ())


class TestSladuWiertla(unittest.TestCase):
    def test_dno_po_wiertle_bez_wymiarow(self):
        from rt_profile_obrotowe import Profil, inwentarz, slad_wiertla
        wiertlo, stozek = (Profil('stozek_wewnetrzny_z_wierzcholkiem', (9, 7), 1.5, (5., 0.), kat) for kat in (118., 60.))
        self.assertTrue(slad_wiertla(wiertlo))
        self.assertFalse(slad_wiertla(stozek))
        self.assertEqual(len(inwentarz('Bryla', [wiertlo, stozek])), 1)


if __name__ == '__main__':
    unittest.main()
