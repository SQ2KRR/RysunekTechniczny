"""Krótki raport: poziomy ważności i łączenie powtórzeń."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'RysunekTechniczny'))

from rt_raport import BLAD, INFO, SPRAWDZ, krotki, wpisy  # noqa: E402


class TestRaportu(unittest.TestCase):
    def test_zaokraglenia_z_wielu_rzutow_w_jednym_zdaniu(self):
        wiersze = [f'DO UZUPEŁNIENIA: Body Face{n}: zaokrąglenie, {r} mm (składowa 1)' for n, r in ((14, .6), (15, .6), (17, 1))]
        wiersze += [f'Rysunek: {rzut}: Body, ściany ({n},) — nierozstrzygnięte: Powierzchnia walcowa bez pełnego dowodu.'
                    for rzut in ('Przód', 'Góra', 'Lewy') for n in (14, 15, 17)]
        self.assertEqual(wpisy(wiersze), [(SPRAWDZ, 'Zaokrąglenia bez wymiaru: 2 × R0.6, 1 × R1. '
                                                    'Dodaj jeden wymiar albo uwagę ogólną, jeśli są potrzebne.')])

    def test_poziomy_i_kolejnosc(self):
        wynik = wpisy(['Rysunek: wymiary ze szkicu — 4.', 'Kontrola układu: nie sprawdzono linii 5 wymiarów.',
                       'Izometria nieutworzona: FreeCAD nie ukończył obliczeń widoku.'])
        self.assertEqual([p for p, _ in wynik], [BLAD, SPRAWDZ, INFO])

    def test_pominiety_widok_podany_raz(self):
        wynik = wpisy(['NIEZWERYFIKOWANE: Nie ukończono analizy widoku: Lewy', 'Rysunek: Lewy: pominięty widok — powód.'])
        self.assertEqual(wynik, [(BLAD, 'Rysunek: Lewy: pominięty widok — powód.')])

    def test_nieznana_uwaga_nie_ginie(self):
        self.assertEqual(wpisy(['Coś nowego.']), [(SPRAWDZ, 'Coś nowego.')])

    def test_podsumowanie(self):
        self.assertIn('Nie udało się: 0. Do sprawdzenia: 1. Informacje: 0.', krotki('Gotowe', ['Coś nowego.']))


if __name__ == '__main__':
    unittest.main()
