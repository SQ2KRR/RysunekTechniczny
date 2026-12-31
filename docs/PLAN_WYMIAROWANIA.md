# Plan poprawek wymiarowania

Plan powstał z autotestu wersji 1.9: dodatek rysuje części o znanych wymiarach, a test porównuje rysunek z listą wymiarów potrzebnych wykonawcy i z zasadami norm. Wersja 2.0 naprawiła wykryte błędy. Wersja 2.1 dokłada dziewięć trudniejszych części i poprawia to, co na nich wyszło.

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

### Trudniejsze części

| Część | Wersja 2.0 | Wersja 2.1 |
|---|---|---|
| Wałek z rowkiem pod pierścień i wpustem | błędy | dobrze |
| Tuleja stopniowana z otworem poprzecznym | błędy | dobrze |
| Śruba z łbem sześciokątnym | błędy | dobrze |
| Płyta z dwoma podłużnymi otworami | błędy | dobrze |
| Płyta z zaokrągloną kieszenią i otworem w dnie | błędy | dobrze |
| Oprawa łożyska z podstawą | błędy | dobrze |
| Wałek ze stożkiem | błędy | dobrze |
| Płytka ze ściętym narożem | błędy | dobrze |
| Sworzeń z gwintem M20 × 1,5 i podcięciem | błędy | dobrze |

„Dobrze” znaczy: bez błędów. Raport może nadal wymieniać miejsca do obejrzenia i wymiary, które wynikają z pozostałych.

## Co zostało

1. **Przekrój przez drugi rowek**, gdy na arkuszu brakuje miejsca. Raport o tym mówi; pomaga większy arkusz.
2. **Gwint wewnętrzny z prawdziwymi zwojami** i gwint uproszczony z Gwintownika nie dostają oznaczenia automatycznie. Gwint z operacji Hole dostaje.
3. **Zmiana rzutowania bardzo pełnego arkusza** potrafi zostawić zasłonięty napis. Rysunek utworzony od razu w wybranym rzutowaniu tego nie ma.
4. **Style inne niż ISO i warsztatowy** nie mają jeszcze przekroju przez rowek ani umownego gwintu. Nie mają też zapisu ASME.
5. **Zapis ASME Y14.5** (od wersji 2.2) obejmuje liczby, oznaczenia i tabliczkę. Tolerancji geometrycznych z ramką dodatek jeszcze nie proponuje.
6. **Podziałka moletu** na arkuszu jest zmierzona na modelu i zaokrąglona do 0,1 mm. Oznaczenie według normy narzędzia, na przykład RAA 1,6, dopisujesz sam.

Po każdej zmianie uruchamiamy autotest w obu rzutowaniach. Poprawka jest gotowa, gdy znika jej błąd i nie pojawia się nowy.
