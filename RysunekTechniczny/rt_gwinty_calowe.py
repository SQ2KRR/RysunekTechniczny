"""Gwinty calowe UNC, UNF i UNEF według ASME B1.1. Czyste liczby, bez FreeCAD."""
from rt_jednostki import MM_W_CALU

NUMEROWE = {'#0': .060, '#1': .073, '#2': .086, '#3': .099, '#4': .112, '#5': .125, '#6': .138, '#8': .164, '#10': .190, '#12': .216}

# Liczba zwojów na cal.
SZEREGI = {
    'UNC': {'#1': 64, '#2': 56, '#3': 48, '#4': 40, '#5': 40, '#6': 32, '#8': 32, '#10': 24, '#12': 24,
            '1/4': 20, '5/16': 18, '3/8': 16, '7/16': 14, '1/2': 13, '9/16': 12, '5/8': 11, '3/4': 10, '7/8': 9, '1': 8,
            '1 1/8': 7, '1 1/4': 7, '1 3/8': 6, '1 1/2': 6, '1 3/4': 5, '2': 4.5, '2 1/4': 4.5, '2 1/2': 4, '2 3/4': 4,
            '3': 4, '3 1/4': 4, '3 1/2': 4, '3 3/4': 4, '4': 4},
    'UNF': {'#0': 80, '#1': 72, '#2': 64, '#3': 56, '#4': 48, '#5': 44, '#6': 40, '#8': 36, '#10': 32, '#12': 28,
            '1/4': 28, '5/16': 24, '3/8': 24, '7/16': 20, '1/2': 20, '9/16': 18, '5/8': 18, '3/4': 16, '7/8': 14, '1': 12,
            '1 1/8': 12, '1 1/4': 12, '1 3/8': 12, '1 1/2': 12},
    'UNEF': {'#12': 32, '1/4': 32, '5/16': 32, '3/8': 32, '7/16': 28, '1/2': 28, '9/16': 24, '5/8': 24, '11/16': 24,
             '3/4': 20, '13/16': 20, '7/8': 20, '15/16': 20, '1': 20, '1 1/16': 18, '1 1/8': 18, '1 3/16': 18, '1 1/4': 18,
             '1 5/16': 18, '1 3/8': 18, '1 7/16': 18, '1 1/2': 18, '1 9/16': 18, '1 5/8': 18, '1 11/16': 18}}
ODCHYLKA_SKOKU = .003      # mm: M5×0,8 i #10-32 (skok 0,794) różnią się tylko o 0,006


def srednica_cale(rozmiar):
    if rozmiar in NUMEROWE:
        return NUMEROWE[rozmiar]
    calkowite, _, ulamek = rozmiar.rpartition(' ') if '/' in rozmiar else (rozmiar, '', '')
    wynik = float(calkowite or 0)
    if ulamek:
        licznik, mianownik = ulamek.split('/')
        wynik += int(licznik) / int(mianownik)
    return wynik


def zapis(rozmiar, szereg):
    """'1/4-20 UNC'"""
    return f'{rozmiar}-{SZEREGI[szereg][rozmiar]:g} {szereg}'


def dane(rozmiar, szereg):
    """(średnica, skok) w milimetrach albo None dla rozmiaru spoza tablic."""
    zwoje = SZEREGI.get(szereg, {}).get(rozmiar)
    return (srednica_cale(rozmiar) * MM_W_CALU, MM_W_CALU / zwoje) if zwoje else None


def dopasuj(srednica, skok, zapas):
    """Oznaczenie gwintu o zmierzonej średnicy zewnętrznej i skoku (mm) albo ''.

    zapas: o tyle zmierzona średnica bywa mniejsza od nominalnej (tolerancja, luz do druku)."""
    kandydaci = []
    for szereg, rozmiary in SZEREGI.items():
        for rozmiar in rozmiary:
            d, p = dane(rozmiar, szereg)
            if abs(p - skok) <= ODCHYLKA_SKOKU and -.02 <= d - srednica <= zapas:
                kandydaci.append((abs(d - srednica), zapis(rozmiar, szereg)))
    return min(kandydaci)[1] if kandydaci else ''
