"""Jedna wersja w całym wydaniu i brak Qt poza wątkiem okna."""
import ast
import re
import sys
import unittest
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[1]
DODATEK = PROJEKT / 'RysunekTechniczny'
sys.path.insert(0, str(DODATEK))


def importy(plik):
    for w in ast.walk(ast.parse(plik.read_text(encoding='utf-8'))):
        if isinstance(w, ast.Import):
            yield from (a.name.split('.')[0] for a in w.names)
        elif isinstance(w, ast.ImportFrom):
            yield w.module.split('.')[0]


class TestWersji(unittest.TestCase):
    def test_wszedzie_ta_sama(self):
        from rt_zgodnosc import WERSJA
        for plik, wzor in ((PROJEKT / 'package.xml', r'<version>([\d.]+)\.0</version>'),
                           (DODATEK / 'package.xml', r'<version>([\d.]+)\.0</version>'),
                           (DODATEK / 'README.md', r'# Rysunek Techniczny ([\d.]+)'),
                           (DODATEK / 'START_TUTAJ.txt', r'Rysunek Techniczny ([\d.]+)'),
                           (DODATEK / 'InitGui.py', r"WersjaStudio = '([\d.]+)'"),
                           (PROJEKT / 'CHANGELOG.md', r'\n## ([\d.]+) '),
                           (PROJEKT / 'docs/DOWNLOAD.md', r'Najnowsza wersja — ([\d.]+)')):
            with self.subTest(plik=plik.name):
                self.assertEqual(re.search(wzor, plik.read_text(encoding='utf-8'))[1], WERSJA)


class TestWatkow(unittest.TestCase):
    def test_obliczenia_w_tle_nie_uzywaja_qt_ani_freecad(self):
        """rt_plansza_epoki liczy w wątkach tylko Bufor i Mapa z tego modułu; Qt działa wyłącznie w wątku okna."""
        zakazane = {'PySide', 'PySide6', 'FreeCAD', 'FreeCADGui', 'Part', 'TechDraw'}
        do_sprawdzenia, widziane = ['rt_scena_epoki'], set()
        while do_sprawdzenia:
            modul = do_sprawdzenia.pop()
            widziane.add(modul)
            nazwy = set(importy(DODATEK / f'{modul}.py'))
            self.assertFalse(nazwy & zakazane, modul)
            do_sprawdzenia += [n for n in nazwy if n.startswith('rt_') and n not in widziane]


class TestPolecen(unittest.TestCase):
    def test_kazde_polecenie_podaje_rodzaj(self):
        for plik in DODATEK.glob('rt_*.py'):
            tekst = plik.read_text(encoding='utf-8')
            for opis in re.findall(r'def GetResources\(self\):.*?(?=\n\s+def |\Z)', tekst, re.S):
                with self.subTest(plik=plik.name):
                    self.assertIn('CmdType', opis)


if __name__ == '__main__':
    unittest.main()
