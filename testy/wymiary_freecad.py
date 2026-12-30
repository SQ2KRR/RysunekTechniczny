"""Próby brakujących wymiarów: głębokości wnęk, równe kieszenie, rozstaw otworów, strona rzutu.

Uruchomienie: freecadcmd testy/wymiary_freecad.py
"""
import os
import sys
import traceback
import unittest

try:
    KATALOG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:  # freecadcmd nie zawsze ustawia __file__
    KATALOG = os.getcwd()
sys.path.insert(0, os.path.join(KATALOG, 'RysunekTechniczny'))

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import Sketcher  # noqa: E402

from rt_dobor_widokow import widoczne_dna  # noqa: E402
from rt_glebokosci_cad import glebokosci  # noqa: E402
from rt_wyciagniecie import dna_wnek  # noqa: E402
from rt_wymiary_szkicu import pomiary_szkicu  # noqa: E402
from rt_wymiary_szkicu_cad import _rozstawy_wzoru  # noqa: E402

V = App.Vector


def pudlo(a, b, c, x=0, y=0, z=0):
    return Part.makeBox(a, b, c, V(x, y, z))


def walec(r, h, x=0, y=0, z=0):
    return Part.makeCylinder(r, h, V(x, y, z))


def zaokraglone_pionowo(bryla, r):
    pionowe = [e for e in bryla.Edges if abs(e.tangentAt(e.FirstParameter).z) > .99]
    return bryla.makeFillet(r, pionowe)


def wartosci(bryla):
    return [round(g.wartosc, 4) for g in glebokosci(bryla)]


class TestGlebokosci(unittest.TestCase):
    def test_kieszen_przecieta_otworem(self):
        """Otwór szerszy od kieszeni zostawia z dna dwa skrawki."""
        plyta = pudlo(64, 20, 8).cut(walec(6.65, 8, 16, 10)).cut(pudlo(14.3, 6.4, 6.5, 8.85, 6.8, 1.5))
        self.assertEqual(wartosci(plyta), [6.5])

    def test_zaokraglone_naroza_i_kieszen_w_kieszeni(self):
        plyta = pudlo(90, 60, 20)
        for wneka in (pudlo(50, 30, 12, 20, 15, 8), pudlo(20, 10, 17, 35, 25, 3)):
            plyta = plyta.cut(zaokraglone_pionowo(wneka, 3))
        self.assertEqual(wartosci(plyta), [12, 17])

    def test_zaokraglony_wlot(self):
        plyta = pudlo(60, 40, 12).cut(pudlo(30, 20, 7, 15, 10, 5))
        brzeg = [e for e in plyta.Edges if all(abs(v.Z - 12) < 1e-6 and 14 < v.X < 46 and 9 < v.Y < 31 for v in e.Vertexes)]
        self.assertEqual(wartosci(plyta.makeFillet(.6, brzeg)), [7])

    def test_stopien_ma_wysokosc_i_szerokosc(self):
        self.assertEqual(sorted(wartosci(pudlo(60, 40, 30).cut(pudlo(35, 40, 18, 25, 0, 12)))), [18, 35])

    def test_boki_nadlewu_nie_sa_glebokosciami(self):
        self.assertEqual(wartosci(pudlo(70, 40, 10).fuse(pudlo(30, 20, 8, 20, 10, 10)).removeSplitter()), [8])

    def test_czesc_toczona_i_gladka_plyta_bez_glebokosci(self):
        self.assertEqual(wartosci(walec(20, 30).fuse(walec(10, 60)).removeSplitter()), [])
        self.assertEqual(wartosci(pudlo(50, 40, 10).cut(walec(5, 10, 20, 20))), [])


class TestStronyRzutu(unittest.TestCase):
    def test_kieszen_liczy_sie_tylko_od_wlotu(self):
        dna = [d for d in dna_wnek(pudlo(60, 40, 12).cut(pudlo(30, 20, 7, 15, 10, 5))) if abs(d[0][2]) > .5]
        self.assertEqual(widoczne_dna(dna, [(0, 0, 1)]), 1)
        self.assertEqual(widoczne_dna(dna, [(0, 0, -1)]), 0)


class TestRownychKieszeni(unittest.TestCase):
    def szkic(self, *prostokaty):
        """Prostokąty (x, y, szerokość, wysokość); wymiary ma tylko pierwszy."""
        self.dokument = App.newDocument('ProbaRownych')
        self.addCleanup(App.closeDocument, self.dokument.Name)
        sk = self.dokument.addObject('Sketcher::SketchObject', 'Szkic')
        for x, y, a, b in prostokaty:
            pkt = [V(x, y), V(x + a, y), V(x + a, y + b), V(x, y + b)]
            for p, q in zip(pkt, pkt[1:] + pkt[:1]):
                sk.addGeometry(Part.LineSegment(p, q), False)
        sk.addConstraint(Sketcher.Constraint('DistanceX', 0, 1, 0, 2, prostokaty[0][2]))
        return sk

    def dlugosci(self, sk):
        self.dokument.recompute()
        return [(round(p.wartosc, 4), tuple(abs(round(k)) for k in p.kierunek)) for p in pomiary_szkicu(sk)]

    def test_obrocona_kieszen_dostaje_wlasny_wymiar(self):
        sk = self.szkic((0, 0, 14, 6), (30, 0, 6, 14))
        sk.addConstraint(Sketcher.Constraint('Equal', 0, 5))
        self.assertEqual(self.dlugosci(sk), [(14, (1, 0, 0)), (14, (0, 1, 0))])

    def test_kwadrat_i_kopia_bez_powtorzen(self):
        sk = self.szkic((0, 0, 14, 14), (30, 0, 14, 6))
        sk.addConstraint(Sketcher.Constraint('Equal', 0, 1))
        sk.addConstraint(Sketcher.Constraint('Equal', 0, 4))
        self.assertEqual(self.dlugosci(sk), [(14, (1, 0, 0))])


class TestRozstawu(unittest.TestCase):
    def test_para_i_prostokat(self):
        self.assertEqual([(a[0], b[0], i) for a, b, i in _rozstawy_wzoru([('A', (0, 16)), ('B', (0, -16))])], [('A', 'B', 1)])
        cztery = [('A', (0, 0)), ('B', (40, 0)), ('C', (0, 20)), ('D', (40, 20))]
        self.assertEqual([i for _, _, i in _rozstawy_wzoru(cztery)], [0, 1])

    def test_gesty_wzor_bez_rozstawow(self):
        self.assertEqual(_rozstawy_wzoru([(str(k), (k * 10, 0)) for k in range(9)]), [])


try:
    wynik = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(sys.modules[TestGlebokosci.__module__]))
    print('RAZEM', wynik.testsRun, 'BŁĘDY', len(wynik.failures) + len(wynik.errors), flush=True)
    os._exit(not wynik.wasSuccessful())  # freecadcmd nie kończy się sam po skrypcie
except Exception:
    traceback.print_exc()
    os._exit(1)
