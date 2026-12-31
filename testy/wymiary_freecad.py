"""Próby brakujących wymiarów: głębokości wnęk, równe kieszenie, rozstaw otworów, strona rzutu.

Uruchomienie: freecadcmd testy/wymiary_freecad.py
"""
import os
import sys
import traceback
import unittest
from types import SimpleNamespace

try:
    KATALOG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:  # freecadcmd nie zawsze ustawia __file__
    KATALOG = os.getcwd()
sys.path.insert(0, os.path.join(KATALOG, 'RysunekTechniczny'))

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import Sketcher  # noqa: E402

import rt_gwint_wewnetrzny  # noqa: E402
import rt_komplet_wymiarow_cad as K  # noqa: E402
import rt_wzorce_warsztatowe_cad as W  # noqa: E402
from rt_dobor_widokow import widoczne_dna  # noqa: E402
from rt_duzy_model import kopia_uproszczona  # noqa: E402
from rt_gwint_zewnetrzny import CzescUmowna  # noqa: E402
from rt_jednostki_cad import _puste_rubryki, nazwa_ukladu, ustaw_uklad  # noqa: E402
from rt_porzadek_cad import _szwy_i_krawedzie  # noqa: E402
from rt_rowki import rowki, sam_walek  # noqa: E402
from rt_rowki_pochyle_cad import rowki_frezowane  # noqa: E402
from rt_rozpoznanie_cech import Rozpoznanie  # noqa: E402
from rt_glebokosci_cad import glebokosci  # noqa: E402
from rt_faktury_cad import uprosc  # noqa: E402
from rt_scena_cad import przetnij  # noqa: E402
from rt_siatka_cad import grupy, siatki  # noqa: E402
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


class TestCzesciWarsztatowych(unittest.TestCase):
    """Bryły z autotestu, na których wersja 2.2 rozpoznawała cechy źle albo wcale."""

    def bryla(self, buduj):
        doc = App.newDocument()
        self.addCleanup(App.closeDocument, doc.Name)
        return buduj(doc, 'Proba').Shape

    def test_gwint_nakretki(self):
        ksztalt = self.bryla(W.nakretka)
        g, = rt_gwint_wewnetrzny.wykryj(ksztalt)
        self.assertEqual((g.srednica, g.skok, g.lewy, g.zakres), (16., 2., False, (0., 13.)))
        gladka = rt_gwint_wewnetrzny.uprosc(ksztalt, [g])
        self.assertEqual(len(gladka.Faces), 9)

    def test_gladki_otwor_nie_jest_gwintem(self):
        self.assertEqual(rt_gwint_wewnetrzny.wykryj(self.bryla(W.plyta_montazowa)), [])

    def test_jaskolczy_ogon_jest_a_szesciokat_nie(self):
        (r, _), = rowki_frezowane(self.bryla(W.prowadnica))
        self.assertAlmostEqual(r.kat, 60, 3)
        self.assertAlmostEqual(r.szerokosc, 30, 3)
        self.assertEqual(rowki_frezowane(self.bryla(W.nakretka)), [])

    def test_zebro_ma_grubosc(self):
        ksztalt = self.bryla(W.wspornik_z_zebrem)
        zebra = K.miejsca_zeber(ksztalt, K._plaskie(ksztalt), K._brzegi(ksztalt))
        self.assertIn((1, 21., 29.), [(z.os, round(z.od, 3), round(z.do, 3)) for z in zebra])

    def test_zaokraglone_konce_dzwigni(self):
        ksztalt = self.bryla(W.dzwignia)
        luki = K.luki_koncowe(ksztalt, K._brzegi(ksztalt))
        self.assertEqual({k: round(v.promien, 3) for k, v in luki.items()}, {(0, 0): 20., (0, 1): 12., (1, 0): 20., (1, 1): 20.})

    def test_szew_otworu_to_nie_krawedz(self):
        """Dwie połówki walca też mają między sobą krawędź, której na części nie widać."""
        plyta = Part.makeBox(20, 20, 10).cut(Part.makeCylinder(4, 10, App.Vector(10, 10, 0)))
        szwy, prawdziwe = _szwy_i_krawedzie(plyta)
        self.assertEqual((len(szwy), len(prawdziwe)), (1, 12))
        polowki = Part.makeCylinder(4, 10, App.Vector(), App.Vector(0, 0, 1), 180).fuse(
            Part.makeCylinder(4, 10, App.Vector(), App.Vector(0, 0, 1), 180).rotate(App.Vector(), App.Vector(0, 0, 1), 180))
        self.assertGreaterEqual(len(_szwy_i_krawedzie(polowki)[0]), 2)

    def test_wal_z_rowkami_nie_potrzebuje_widoku_z_gory(self):
        ksztalt = self.bryla(W.wal_z_dwoma_wpustami)
        wpusty = rowki(ksztalt, rozpoznaj_ksztalt(ksztalt))
        self.assertEqual(len(wpusty), 2)
        self.assertTrue(sam_walek(ksztalt, wpusty))
        self.assertFalse(sam_walek(ksztalt.cut(Part.makeBox(5, 40, 40, App.Vector(60, -20, 10))), wpusty))


class TestSiatkiZDrutow(unittest.TestCase):
    @staticmethod
    def druty(podzialka=2., ile=16):
        dlugosc = podzialka * ile
        prosto = [Part.makeCylinder(.3, dlugosc, V(i * podzialka, 0, 0), V(0, 1, 0)) for i in range(ile + 1)]
        w_poprzek = [Part.makeCylinder(.3, dlugosc, V(0, i * podzialka, .6), V(1, 0, 0)) for i in range(ile + 1)]
        return prosto + w_poprzek

    def test_druty_staja_sie_jedna_tarcza(self):
        ksztalt, ubylo, faktury = uprosc(Part.makeCompound([*self.druty(), pudlo(5, 5, 5, z=20)]))
        self.assertEqual((len(ksztalt.Solids), len(faktury)), (2, 2))
        self.assertGreater(ubylo, 90)
        self.assertEqual({o for _, o in faktury[0].rodziny}, {2.})
        bb = ksztalt.Solids[1].BoundBox
        self.assertAlmostEqual(bb.XLength, 32, delta=.1)
        self.assertLess(bb.ZLength, 1.3)

    def test_przod_i_tyl_oslony_to_dwie_siatki(self):
        tyl = [d.translated(V(0, 0, 20)) for d in self.druty()]
        self.assertEqual(len(siatki(self.druty() + tyl)), 2)

    def test_druty_osobno_w_drzewie_ida_razem(self):
        ksztalty = [pudlo(5, 5, 5, z=20), *self.druty()]
        self.assertEqual(sorted(map(len, grupy(ksztalty))), [1, 34])

    def test_rzadka_krata_i_kilka_pretow_zostaja(self):
        self.assertEqual(siatki(self.druty(podzialka=12.)), [])
        self.assertEqual(siatki(self.druty(ile=6)), [])

    def test_kula_nie_przeszkadza(self):
        self.assertEqual(siatki([Part.makeSphere(3)] * 25), [])

    def test_czesc_przed_plaszczyzna_ciecia_zachowuje_numer(self):
        wynik = przetnij([pudlo(5, 5, 5, z=10), pudlo(5, 5, 5)], 2.)
        self.assertEqual([round(s.Volume) if s.Solids else 0 for s in wynik], [0, 50])
        with self.assertRaises(ValueError):
            przetnij([pudlo(5, 5, 5, z=10)], 2.)


class TestUkladuJednostek(unittest.TestCase):
    PO_POLSKU = ['Standardowe (mm, kg, s, °)', 'MKS (m, kg, s, °)', 'Zwyczajowy USA (in, lb)', 'Dziesiętny brytyjski (in, lb)',
                 'Budowlany europejski (cm, m², m³)']

    def test_cale_w_kazdym_jezyku_freecad(self):
        """Dodatek szukał „Imperial decimal”, a w polskim FreeCAD cale nazywają się „Dziesiętny brytyjski”."""
        doc = SimpleNamespace(getEnumerationsOfProperty=lambda _: self.PO_POLSKU)
        self.assertEqual(nazwa_ukladu(doc, 'cal'), 'Dziesiętny brytyjski (in, lb)')
        self.assertEqual(nazwa_ukladu(doc, 'mm'), 'Standardowe (mm, kg, s, °)')

    def test_uklad_dokumentu_naprawde_sie_zmienia(self):
        doc = App.newDocument('Cale')
        try:
            ustaw_uklad(doc, 'cal')
            self.assertIn('(in, lb)', doc.UnitSystem)
            ustaw_uklad(doc, 'mm')
            self.assertIn('(mm, kg', doc.UnitSystem)
        finally:
            App.closeDocument(doc.Name)

    def test_puste_rubryki_w_jezyku_tabliczki(self):
        pola = _puste_rubryki({'Material': 'Nie ustalono', 'Autor': 'Stefan'}, 'asme')
        self.assertEqual(pola, {'Material': 'Not specified', 'Autor': 'Stefan'})


class TestPolozeniaKopii(unittest.TestCase):
    def test_kopia_do_rysunku_stoi_tam_gdzie_czesc(self):
        """Gniazdo odsunięte od osi mikrofonu trafiało na rysunku do środka korpusu."""
        doc = App.newDocument('Polozenie')
        try:
            czesc = doc.addObject('Part::Feature', 'Gniazdo')
            czesc.Shape = walec(5, 20)
            czesc.Placement = App.Placement(V(59, 0, 44), App.Rotation(V(1, 0, 0), 90))
            for kopia in (kopia_uproszczona([czesc]), self.kopia_gwintu(doc, czesc)):
                doc.recompute()
                self.assertLess((kopia.Shape.CenterOfMass - V(59, -10, 44)).Length, 1e-6)
                self.assertAlmostEqual(kopia.Shape.BoundBox.YLength, 20, places=5)
        finally:
            App.closeDocument(doc.Name)

    @staticmethod
    def kopia_gwintu(doc, czesc):
        kopia = doc.addObject('Part::FeaturePython', 'Kopia')
        CzescUmowna(kopia, czesc)
        return kopia


def rozpoznaj_ksztalt(ksztalt):
    r = Rozpoznanie(ksztalt)
    r.analizuj()
    return r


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
