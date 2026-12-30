"""Czytelne zestawienie problemów odbioru; nie parsuje tekstu diagnostyki."""
import re

NAZWY={'blokada':'Blokada','nieustalone':'Nie ustalono','uzupelnij':'Do uzupełnienia','sprawdz':'Do sprawdzenia','sprawdzono':'Sprawdzono'}



def nazwa_obiektu(p):
    """„Body: Face21” zamiast wewnętrznego klucza cechy."""
    if p['kod'] not in ('cecha', 'powtorzenie'):
        return p['obiekt']
    sciany = re.search(r"\('([^']+)', \(([\d, ]+)\)", p['obiekt'])
    if not sciany:
        return ''
    return f'{sciany[1]}: ' + ', '.join('Face' + n for n in re.findall(r'\d+', sciany[2]))


def pozycje(d, filtr='otwarte'):
    wynik=[p for p in d['pozycje'] if filtr=='wszystkie' or (filtr=='otwarte' and p['stan']!='sprawdzono') or p['stan']==filtr]
    return sorted(wynik,key=lambda p:(tuple(NAZWY).index(p['stan']),p['kod'],p['obiekt'],p['opis']))


def opis(d,wynik):
    n=d['liczniki']
    return (f'Potwierdzone nowe wymiary: {wynik.potwierdzone_nowe}/{wynik.zaplanowane}. '
            f'Blokady: {n["blokada"]}; do uzupełnienia: {n["uzupelnij"]}; '
            f'nieustalone: {n["nieustalone"]}; do sprawdzenia: {n["sprawdz"]}. '
            'Rysunek wymaga zatwierdzenia konstruktora.')
