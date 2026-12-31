"""Ile wymiarów dostaje rysunek: pełny komplet czy same gabaryty.

Pełny komplet opisuje jedną część. W zespole średnice wszystkich śrub, prętów i pierścieni zasłaniają się
nawzajem, a i tak należą do rysunków części. Dlatego o wyborze decyduje liczba części, a nie liczba ścian.
"""
from rt_granice import granica, przekroczona

ZAKRESY = {
    'auto': ('Auto', 'Część dostaje pełny komplet, a większy zespół same gabaryty.'),
    'gabaryty': ('Tylko gabaryty', 'Tylko długość, szerokość i wysokość. Osie, gwinty i molet zostają.'),
    'wszystkie': ('Wszystkie', 'Pełny komplet także dla zespołu. Przy wielu częściach napisy mogą się nie zmieścić.')}


def powod_gabarytow(zakres, czesci, sciany):
    """Zdanie do raportu, gdy rysunek ma mieć same gabaryty; pusty tekst, gdy ma mieć pełny komplet."""
    if zakres == 'gabaryty':
        return 'Tak jest ustawiony przełącznik „Wymiary”.'
    if zakres != 'wszystkie' and czesci > granica('czesci_zespolu'):
        return f'Zespół ma {czesci} części, więc wymiary wszystkich zasłaniałyby się nawzajem. Komplet daje przełącznik „Wymiary: Wszystkie”.'
    if sciany > granica('wymiary'):
        return przekroczona('wymiary', sciany)
    return ''
