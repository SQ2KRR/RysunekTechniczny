# Plan poprawek wymiarowania

Plan powstał z autotestu wersji 1.9: dodatek rysuje części o znanych wymiarach, a test porównuje rysunek z listą wymiarów potrzebnych wykonawcy i z zasadami norm. Wersja 2.0 naprawia wykryte błędy.

Autotest uruchamiasz z menu **☰ → Dane wykonawcze i kontrola → Autotest na częściach wzorcowych**.

## Wynik

FreeCAD 26.3 pod Linuksem, rzutowanie europejskie i amerykańskie.

| Część | Wersja 1.9 | Wersja 2.0 |
|---|---|---|
| Płytka z czterema otworami | brak położenia grupy otworów od brzegów | dobrze |
| Płyta z kieszenią i zaokrąglonymi narożami (nowa) | brak średnic otworów, promieni i wymiarów kieszeni | dobrze |
| Wałek stopniowany z fazami | długości czopów bez faz, zła kolejność, ciasne linie, zbędny rzut | dobrze |
| Wałek z rowkiem pod wpust | brak wymiarów rowka, podwójny opis faz, ciasne linie | dobrze |
| Piasta z rowkiem wpustowym | brak średnicy otworu i wymiarów rowka, długość podana dwa razy | dobrze |
| Wałek z modelowanym gwintem | brak oznaczenia M16 i długości łba | dobrze |
| Płyta z gwintem M8 | dobrze | dobrze |
| Kołnierz z sześcioma otworami | zamknięty łańcuch 12 + 28 = 40, zbędny rzut | dobrze |
| Wspornik kątowy | brak położenia otworu Ø12 | dobrze |
| Pogłębienie i otwór nieprzelotowy | dobrze | dobrze |

„Dobrze” znaczy: bez błędów. Raport może nadal wymieniać miejsca do obejrzenia i wymiary, które wynikają z pozostałych.

## Co zostało

1. **Przekrój przez drugi rowek**, gdy na arkuszu brakuje miejsca. Raport o tym mówi; pomaga większy arkusz.
2. **Gwint wewnętrzny z prawdziwymi zwojami** i gwint uproszczony z Gwintownika nie dostają oznaczenia automatycznie. Gwint z operacji Hole dostaje.
3. **Zmiana rzutowania bardzo pełnego arkusza** potrafi zostawić zasłonięty napis. Rysunek utworzony od razu w wybranym rzutowaniu tego nie ma.
4. **Style inne niż ISO i warsztatowy** nie mają jeszcze przekroju przez rowek ani umownego gwintu.
5. **Do decyzji:** cale, arkusze ANSI (A 8,5 × 11, B 11 × 17) i zasady ASME Y14.5. Dodatek zmienia samo rzutowanie; wymiary są w milimetrach, a arkusze A4 i A3.

Po każdej zmianie uruchamiamy autotest w obu rzutowaniach. Poprawka jest gotowa, gdy znika jej błąd i nie pojawia się nowy.
