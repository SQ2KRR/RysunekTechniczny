# Plan poprawek wymiarowania

Plan powstał z autotestu wersji 1.9: dodatek rysuje części o znanych wymiarach, a test porównuje rysunek z listą wymiarów potrzebnych wykonawcy i z zasadami norm. Wersja 2.0 naprawiła wykryte błędy. Wersja 2.1 dokłada dziewięć trudniejszych części, a 2.3 dziesięć warsztatowych, i każda poprawia to, co na nich wyszło.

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

### Części warsztatowe

| Część | Wersja 2.2 | Wersja 2.3 |
|---|---|---|
| Tulejka dystansowa (łatwa) | dobrze | dobrze |
| Płyta montażowa z otworami trzech średnic | dobrze, napis na linii | dobrze |
| Korpus z otworami z trzech stron | zapis 25,00 obok 25 | dobrze |
| Dźwignia z dwoma uchami | brak promieni, długość liczona od łuku | dobrze |
| Koło pasowe z rowkiem klinowym | oś pionowo, brak kąta, powtórzony rzut | dobrze |
| Obudowa ze słupkami | wymiary poza ramką, każdy promień osobno | dobrze |
| Prowadnica na jaskółczy ogon | brak szerokości, położenia i kąta rowka | dobrze |
| Wał z dwoma rowkami wpustowymi | wymiary drugiego rowka na przekroju pierwszego | dobrze |
| Wspornik z żebrem | rzut obrócony o 52°, brak prawie wszystkich wymiarów | dobrze |
| Nakrętka M16 z modelowanym gwintem | brak M16, wymiary zwojów | dobrze |

„Dobrze” znaczy: bez błędów. Raport może nadal wymieniać miejsca do obejrzenia i wymiary, które wynikają z pozostałych.

## Co zostało

1. **Podpis przekroju** potrafi przeciąć linia pomocnicza otworu, który wychodzi dołem. Raport o tym mówi.
2. **Gwint uproszczony z Gwintownika** (gładki walec bez zwojów) nie dostaje oznaczenia automatycznie. Gwint z operacji Hole i gwint ze zwojami dostają.
3. **Zmiana rzutowania bardzo pełnego arkusza** potrafi zostawić zasłonięty napis. Rysunek utworzony od razu w wybranym rzutowaniu tego nie ma.
4. **Style inne niż ISO i warsztatowy** nie mają jeszcze przekroju przez rowek ani umownego gwintu. Nie mają też zapisu ASME.
5. **Zapis ASME Y14.5** (od wersji 2.2) obejmuje liczby, oznaczenia i tabliczkę. Tolerancji geometrycznych z ramką dodatek jeszcze nie proponuje.
6. **Podziałka moletu** na arkuszu jest zmierzona na modelu i zaokrąglona do 0,1 mm. Oznaczenie według normy narzędzia, na przykład RAA 1,6, dopisujesz sam.

Po każdej zmianie uruchamiamy autotest w obu rzutowaniach. Poprawka jest gotowa, gdy znika jej błąd i nie pojawia się nowy.
