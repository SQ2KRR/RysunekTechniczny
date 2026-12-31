"""Milimetry i cale na rysunku. Czysty tekst i liczby, bez FreeCAD.

Model i cała automatyka pracują w milimetrach. Cale są ostatnim krokiem: zmienia się zapis
wymiaru, a pomiar w TechDraw pozostaje powiązany z modelem.
"""
import re

MM_W_CALU = 25.4
MIEJSCA_CALI = 3       # .001 cala to 0,025 mm, najbliżej dwóch miejsc po przecinku w milimetrach
JEDNOSTKI = {'mm': 'milimetry', 'cal': 'cale'}
KRAJE_CALOWE = {'US'}


def domyslna_jednostka(ustawienia_regionu):
    """'en_US' → 'cal', reszta świata → 'mm'. Dotyczy tylko osoby, która jeszcze nic nie wybrała."""
    kraj = str(ustawienia_regionu).replace('-', '_').rpartition('_')[2].upper()
    return 'cal' if kraj in KRAJE_CALOWE else 'mm'


def format_calowy(fmt):
    """'4×Ø%.2f' → '4×Ø%.3f'. Zapis bez pola liczbowego, na przykład M16, zostaje bez zmian."""
    return re.sub(r'%\.\d+[fw]', f'%.{MIEJSCA_CALI}f', fmt)


def cale(mm):
    return f'{mm / MM_W_CALU:.{MIEJSCA_CALI}f}'


def faza_w_calach(tekst):
    """'2× 1 × 45°' → '2× 0.039 × 45°'; inne napisy wracają bez zmian."""
    def zamien(m):
        return cale(float(m[1].replace(',', '.'))) + m[2]
    return re.sub(r'(\d+(?:[.,]\d+)?)(\s*×\s*\d+(?:[.,]\d+)?°)', zamien, tekst)
