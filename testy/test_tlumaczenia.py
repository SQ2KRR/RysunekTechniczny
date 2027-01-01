"""Każdy polski tekst, który może zobaczyć użytkownik, musi mieć angielski i rosyjski odpowiednik.

Uruchomienie bez FreeCAD, z głównego folderu repozytorium: python3 -m unittest discover -s testy -p "test_*.py"
Test czyta kod źródłowy i zbiera teksty, także składane z wartościami: f'Dodano {n} rzutów' → 'Dodano {} rzutów'.
Tekst, który świadomie zostaje po polsku, dopisz do testy/bez_tlumaczenia.txt.
"""
import ast
import json
import re
import sys
import unittest
from pathlib import Path

KATALOG = Path(__file__).resolve().parents[1] / 'RysunekTechniczny'
sys.path.insert(0, str(KATALOG))

import rt_jezyk  # noqa: E402

POLSKIE = re.compile('[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]')
# Treść plansz historycznych jest polska z założenia; edytuje ją użytkownik.
TRESC_PLANSZ = {'rt_gost_pl.py', 'rt_opis_historyczny.py', 'rt_lwow_1931.py', 'rt_edison1880.py', 'rt_plakat.py',
                'rt_plansza_epoki.py', 'rt_plansza_historyczna.py', 'rt_plansza_ploter.py', 'rt_szablony.py',
                'rt_typografia_historyczna.py'}
# Moduły z własnym słownikiem albo uruchamiane bez okna.
BEZ_KATALOGU = {'rt_precision_ui.py', 'rt_analiza_worker.py', 'rt_jezyk.py', 'rt_jezyk_wspolny.py', 'rt_wyglad_okna.py', 'rt_panel_wspolny.py'}
# Argumenty tych wywołań służą do porównań i zapisu, nie do wyświetlania.
TECHNICZNE = {'startswith', 'endswith', 'replace', 'split', 'partition', 'compile', 'search', 'sub', 'match', 'fullmatch',
              'removeprefix', 'GetString', 'SetString', 'addObject'}


def szablon(wezel):
    """Tekst z {} w miejscu wartości albo None."""
    if isinstance(wezel, ast.Constant):
        return wezel.value if isinstance(wezel.value, str) else None
    if isinstance(wezel, ast.JoinedStr):
        return ''.join(v.value if isinstance(v, ast.Constant) else '{}' for v in wezel.values)
    if isinstance(wezel, ast.BinOp) and isinstance(wezel.op, ast.Add):
        a, b = szablon(wezel.left), szablon(wezel.right)
        return None if a is None and b is None else (a or '{}') + (b or '{}')
    return None


def opisy(drzewo):
    """Identyfikatory docstringów: samodzielny tekst na początku modułu, klasy lub funkcji."""
    return {id(w.body[0].value) for w in ast.walk(drzewo)
            if isinstance(w, (ast.Module, ast.FunctionDef, ast.ClassDef)) and w.body and isinstance(w.body[0], ast.Expr)}


def skladniki(wezel):
    """Składniki sumy napisów, także zagnieżdżonej: tr('…') + ' ' + tr(powód) to dwa osobne teksty."""
    if not isinstance(wezel, ast.BinOp):
        return [wezel]
    return [*skladniki(wezel.left), *skladniki(wezel.right)]


def teksty(drzewo):
    """Teksty pliku bez docstringów, porównań i kluczy słowników."""
    pominiete = opisy(drzewo)

    def idz(wezel):
        if id(wezel) in pominiete or (isinstance(wezel, ast.Expr) and isinstance(wezel.value, ast.Constant)):
            return
        if isinstance(wezel, ast.Compare):
            # Porównywane teksty są techniczne, ale pytanie „question(…) != Yes” widzi użytkownik.
            for w in ast.walk(wezel):
                if isinstance(w, ast.Call) and getattr(w.func, 'attr', '') == 'question':
                    yield from idz(w)
            return
        if isinstance(wezel, ast.Call) and getattr(wezel.func, 'attr', '') in TECHNICZNE:
            yield from idz(wezel.func)
            return
        tekst = szablon(wezel)
        if tekst is not None:
            yield tekst
        dzieci = wezel.values if isinstance(wezel, ast.Dict) else ast.iter_child_nodes(wezel)
        for d in dzieci:
            if tekst is None:
                yield from idz(d)
                continue
            for c in skladniki(d):
                if not isinstance(c, ast.Constant):
                    yield from idz(c)
    return idz(drzewo)


class TestKatalogu(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.katalog, cls.rosyjski = (json.loads((KATALOG / f'jezyki/{kod}.json').read_text(encoding='utf-8')) for kod in ('en', 'ru'))

    def test_kazdy_tekst_ma_tlumaczenie(self):
        zostaja = set((Path(__file__).with_name('bez_tlumaczenia.txt')).read_text(encoding='utf-8').splitlines())
        brakuje = []
        for plik in sorted(KATALOG.glob('*.py')):
            if plik.name in TRESC_PLANSZ | BEZ_KATALOGU:
                continue
            for t in teksty(ast.parse(plik.read_text(encoding='utf-8'))):
                if POLSKIE.search(t) and t.strip().replace('\n', '⏎') not in zostaja and POLSKIE.search(rt_jezyk.tr(t, 'en')):
                    brakuje.append(f'{plik.name}: {t.strip()[:120]}')
        self.assertEqual(list(dict.fromkeys(brakuje)), [])

    def test_napisy_przelacznikow_i_tr(self):
        """„Cale” i „Jednostki” nie mają polskich liter, więc poprzedni test ich nie widzi."""
        def napisy(w):
            nazwa = getattr(w.func, 'id', getattr(w.func, 'attr', ''))
            if not w.args:
                return []
            if nazwa in ('Segmenty', 'Lista') and isinstance(w.args[0], ast.List):
                return [e.elts[1] for e in w.args[0].elts if isinstance(e, ast.Tuple)]
            return w.args[:1] if nazwa in ('tr', 'przelacznik') else []
        brakuje = set()
        for plik in sorted(KATALOG.glob('*.py')):
            for w in ast.walk(ast.parse(plik.read_text(encoding='utf-8'))):
                for a in napisy(w) if isinstance(w, ast.Call) else ():
                    t = a.value.strip() if isinstance(a, ast.Constant) and isinstance(a.value, str) else ''
                    if re.search('[a-z]{3}', t) and t not in self.katalog and t != 'PNG 300 dpi…' and rt_jezyk.tr(t, 'en') == t:
                        brakuje.add(f'{plik.name}: {t}')
        self.assertEqual(sorted(brakuje), [])

    def test_zgodna_liczba_wstawianych_wartosci(self):
        for katalog in (self.katalog, self.rosyjski):
            self.assertEqual([k for k, v in katalog.items() if k.count('{}') != v.count('{}')], [])

    def test_rosyjski_ma_te_same_teksty(self):
        self.assertEqual(sorted(set(self.katalog) ^ set(self.rosyjski)), [])

    def test_tlumaczenia_bez_polskich_liter(self):
        # Nazwa menu w trzech językach oraz cytowane napisy planszy patentowej.
        dozwolone = {k for k in self.katalog if k.startswith(('Język interfejsu /', 'Język etykiet aparatu patentowego'))}
        for katalog in (self.katalog, self.rosyjski):
            self.assertEqual([v for k, v in katalog.items() if POLSKIE.search(v) and k not in dozwolone], [])


class TestTlumacza(unittest.TestCase):
    def en(self, tekst):
        return rt_jezyk.tr(tekst, 'en')

    def test_wartosci_i_komunikat_w_komunikacie(self):
        self.assertEqual(self.en('Izometria nieutworzona: FreeCAD nie ukończył obliczeń widoku.'),
                         'Isometric view not created: FreeCAD did not finish computing the view.')

    def test_raport_wielu_wierszy_i_lista(self):
        self.assertEqual(self.en('Uwagi:\nRozpoznane cechy: 6× otwór przelotowy Ø9 na Ø76 (PCD); Otwór osiowy przelotowy Ø24.'),
                         'Notes:\nRecognised features: 6× through hole Ø9 on Ø76 (PCD); Axial through hole Ø24.')

    def test_srednik_w_srodku_komunikatu(self):
        self.assertEqual(self.en('Rysunek – A: Przód: Body, ściany (14,) — nierozstrzygnięte: '
                                 'Powierzchnia walcowa bez pełnego dowodu; sprawdź średnicę, położenie i głębokość.'),
                         'Drawing – A: Front: Body, faces (14,) — unresolved: '
                         'Cylindrical surface not fully confirmed; check diameter, position and depth.')

    def test_stan_pozycji(self):
        self.assertEqual(self.en('KONFLIKT — wymaga sprawdzenia: Body (21,): Ø13.3'), 'CONFLICT — needs checking: Body (21,): Ø13.3')

    def test_rosyjski(self):
        self.assertEqual(rt_jezyk.tr('Izometria nieutworzona: FreeCAD nie ukończył obliczeń widoku.', 'ru'),
                         'Изометрия не создана: FreeCAD не завершил расчёт вида.')

    def test_polski_i_nieznany_tekst_bez_zmian(self):
        self.assertEqual(rt_jezyk.tr('Uwagi:', 'pl'), 'Uwagi:')
        self.assertEqual(self.en('MojaCzesc-01'), 'MojaCzesc-01')


if __name__ == '__main__':
    unittest.main()
