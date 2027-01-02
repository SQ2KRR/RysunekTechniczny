# Historia zmian

## 3.1 — 2.01.2027

Dwie poprawki ze zgłoszeń na forum FreeCAD.

- **Przekrój stoi w rzucie.** Poziomy trafia pod rzut główny, a w rzutowaniu amerykańskim nad niego, więc krawędzie leżą w jednej linii. Wcześniej stawał obok, jeśli rysunek mógł być dzięki temu większy. Teraz podziałka może być z tego powodu o stopień mniejsza, na przykład 2:1 zamiast 5:1.
- **Przekrój zastępuje widok z góry**, gdy pokazuje wszystkie jego linie. Jeśli widok z góry ma choć jedną własną krawędź, otwór albo linie niewidoczne, zostaje.
- **Gwint krótszy od otworu ma własną głębokość.** Opis podaje gwint i wiercenie, na przykład `M6 – 6H, gł. 10 / Ø5, gł. 15`, a w przekroju cienkie linie kończą się tam, gdzie gwint. Wcześniej rysunek kazał gwintować do dna otworu. Takie rysunki wygeneruj od nowa.
- Przy gwincie krótszym od otworu głębokości liczą się od powierzchni części, także gdy wlot ma fazę stożkową.
- **Rzut główny pokazuje wlot otworu wierconego**, czyli ze stożkiem na dnie. Wcześniej taki otwór mógł wypaść z tyłu i było go widać tylko w przekroju.
- Sprawdzono w FreeCAD 26.3 pod Linuksem: 29 części wzorcowych w rzutowaniu europejskim i amerykańskim oraz klocki z forum. Nie sprawdzono w Windows, we Flatpaku ani w starszych wersjach FreeCAD. Niczego nie wydrukowano.

## 3.0 — 1.01.2027

Numer 3.0, bo zmienia się obsługa panelu. Rysunki są takie same jak w 2.5.

- **Przełącznik Prosty | Zaawansowany** pod nagłówkiem, taki sam jak w pozostałych dodatkach. Prosty chowa karty **Więcej ustawień** i **Zaawansowane**; ich nastawy dalej działają.
- **Co robi to ustawienie?** Pasek nad przyciskami opisuje pole, na którym stoi mysz albo kursor. Działa także przy wyłączonych dymkach i daje się zwinąć.
- **Każde pole i przycisk ma opis.** Brakowało go przy 32 kontrolkach, między innymi przy orientacji arkusza, ręcznej podziałce, papierze i suwakach planszy. Pilnuje tego test.
- **Opracuj rysunek** stoi pierwszy i ma całą szerokość panelu, a **Zapisz jako…** i **PNG…** są pod nim.
- Sprawdzono w FreeCAD 26.3 pod Linuksem, w oknie na wirtualnym ekranie. Nie sprawdzono w Windows, we Flatpaku ani w starszych wersjach FreeCAD. Niczego nie wydrukowano.

## 2.5 — 31.12.2026

- **Cale działają także w polskim FreeCAD.** Dodatek szukał układu cali po angielskiej nazwie, a po polsku nazywa się on „Dziesiętny brytyjski”. Rysunek zostawał w milimetrach i kończył się błędem `StopIteration`. Teraz język FreeCAD nie ma znaczenia.
- **W zapisie amerykańskim zawsze jest kropka.** Przy polskich ustawieniach regionu było `0,787`, a ma być `.787`.
- Rysunek dla USA jest po angielsku także w polskim oknie: `SECTION A-A` zamiast „PRZEKRÓJ A-A” i „Not specified” zamiast „Nie ustalono”. Po powrocie do zapisu europejskiego wracają polskie napisy.
- **Rzuty nie wchodzą na siebie** po przełączaniu między Europą a USA. Gdy przekrój nie ma miejsca, pozostałe rzuty mu ustępują.
- Odnośnik, który po przełączeniu wyszedłby za ramkę, szuka miejsca na arkuszu.
- Litera i strzałka przekroju nie chowają się już pod sąsiednim rzutem.

## 2.4 — 31.12.2026

- **Przełącznik „Wymiary”: Auto, Tylko gabaryty, Wszystkie.** W trybie Auto pojedyncza część dostaje pełny komplet, a zespół powyżej 4 części tylko gabaryty. Wcześniej decydowała liczba ścian, więc mikrofon ze 175 części potrafił dostać średnicę każdego widocznego kółka. Granicę zmienisz w **☰ → Granice liczenia**.
- **Tytuł na planszy Leonarda.** Nazwa stoi nad figurami, zawsze wprost, także przy piśmie lustrzanym. Własną wpiszesz w polu **Tytuł**, a „-” ją ukrywa.
- **Legenda z nazwami części.** Zamiast „a — część 8” jest „a — Korpus”, i tylko dla liter, które stoją na rysunku. Dotyczy też panelu obok planszy.
- **Siatka z drutów nie jest już czarną plamą.** Osłonę mikrofonu albo kratkę z co najmniej 20 prętów dodatek rysuje umownie, jako gładki zarys z cienkim wzorem, tak jak molet. Rozpoznaje też druty stojące w drzewie osobno. Rysunek takiego modelu powstaje szybciej.
- W zespole jednakowe średnice opisuje jeden wymiar z krotnością, na przykład 4×Ø6.
- **Części zespołu zostają na swoich miejscach.** W wersjach 2.1–2.3 uproszczony model gubił położenie części przesuniętych w drzewie, więc rysunek zespołu z moletem mógł mieć część w złym miejscu i zły gabaryt. To samo dotyczyło obróconej części z modelowanym gwintem. Takie rysunki wygeneruj od nowa.
- Osie cienkich drutów nie zasłaniają już planszy, a mała izometria zespołu ma cieńsze linie.
- Barwy i nazwy części na plakacie zgadzają się także wtedy, gdy jeden obiekt składa się z wielu brył.
- Przekrój zespołu pomija części leżące w całości przed płaszczyzną cięcia, zamiast rezygnować z całego rzutu na planszy.
- Rysunek z samymi gabarytami pokazuje osie i umowny gwint. Niezapisany dokument bierze nazwę od jedynego zespołu w drzewie, a gdy go nie ma, dodatek podpowiada, gdzie ją wpisać.
- Angielskie i rosyjskie okno nie ma już polskich napisów „Jednostki”, „Milimetry” i „Cale”.

## 2.3 — 31.12.2026

Dziesięć nowych części w autoteście pokazało błędy, których wcześniejsze próby nie łapały. Wszystkie są poprawione, a zestaw liczy teraz 29 części.

- **Rzut główny stoi prosto.** Skos żebra nie obraca już całego rysunku, a wałek, śruba i część z gwintem leżą z osią poziomo, jak w tokarce.
- **Dźwignie, łapy i ucha** mają promienie końców i rozstaw osi zamiast długości całkowitej liczonej od łuku.
- **Rowek klinowy koła pasowego i jaskółczy ogon** mają szerokość przy powierzchni, położenie i kąt.
- **Gwint wewnętrzny ze zwojami w modelu** dostaje oznaczenie, na przykład M16, i umowny rysunek według PN-EN ISO 6410-1, tak jak gwint zewnętrzny. Klasę tolerancji podajesz sam.
- **Każdy rowek wpustowy ma własny przekrój.** Wcześniej wymiary drugiego rowka potrafiły trafić na przekrój pierwszego. Zbędny widok z góry znika i robi na to miejsce.
- **Większy arkusz sam z siebie.** Gdy wymiary nie mieszczą się czytelnie na A4, dodatek przechodzi na A3 (ANSI A na B). Arkusza wybranego przez Ciebie nie zmienia.
- Kątownik i żebro mają **grubość** zamiast odległości od drugiego końca części, a sześciokąt rozmiar klucza zamiast wymiaru przez naroża.
- Jednakowe słupki, otwory i zaokrąglenia opisuje jeden wymiar z krotnością: 4×Ø8, 4×R6. Otwory na kołnierzu mają narysowany okrąg podziałowy i krótki wymiar Ø75.
- Liczba na krótkiej linii stoi za grotem, a nie na liniach pomocniczych. Napisy ustępują liniom sąsiednich wymiarów. Nie ma już zapisów typu 25,00 obok 25.
- Izometria pokazuje stronę, na której coś widać: wnętrze obudowy, żebro, kieszeń.
- W zapisie amerykańskim rzut nie wychodzi już za ramkę, gdy długi odnośnik nie mieści się obok.
- Przekrój otworu nie ma już fałszywej grubej linii na osi, a otwór wiercony w wałku jest pełnym okręgiem. FreeCAD 26.3 rysował go w strzępach.
- Raport kontroli zgłasza zasłonięte napisy tylko tam, gdzie naprawdę są zasłonięte.
- Płyty z wieloma otworami liczą się szybciej: głębokości na kratce ze stu sześciokątnych otworów zajmują 9 sekund zamiast 54.
- Autotest ma zestaw **Warsztatowe** i nowe zasady: rzut ukośny, brak przekroju, powtórzone promienie, zbędne zera, wymiar poza ramką.

## 2.2 — 31.12.2026

- **Molet na dużym modelu upraszcza się sam.** Dodatek nie liczy każdego ząbka: rysuje ogólny zarys z cienkim wzorem i podpisuje rodzaj oraz podziałkę moletu. Statyw ze 7716 ścianami liczy się jako 1029, a pokrętło ma teraz właściwe wymiary średnic. Wymiary gabarytowe i otwory zostają, a sam model się nie zmienia.
- **Granice liczenia są jawne i zmieniasz je sam** w oknie **☰ → Granice liczenia**: od ilu ścian molet jest umowny, kiedy dodatek pyta, do jakiej wielkości daje pełne wymiary, kolor i podgląd. Komunikat o przekroczeniu mówi, która granica zadziałała i gdzie ją zmienić.
- **Rysunek dla: Europa albo USA** jednym kliknięciem. USA to trzeci kąt, cale, arkusze ANSI i zapis według ASME Y14.5: `.394` zamiast 0.394, `4X Ø.335`, `1/4-20 UNC-2B ↧ .551`, `SECTION A-A`, liczby zawsze poziomo i amerykańska tabliczka. Zmienia też otwarty arkusz, w obie strony; Ctrl+Z cofa. Zapis można wybrać osobno od jednostek.
- **Gwinty calowe UNC, UNF i UNEF** dostają oznaczenie z operacji Hole i z pomiaru modelowanych zwojów. Klasę podajesz sam, gdy nie ma jej w historii modelu.
- **Plakat: 15 gotowych stylów** z miniaturami, między innymi niebieska odbitka, art déco, komiks, nocny neon i barwy z modelu. Jedno kliknięcie ustawia papier, kolory, cieniowanie, tło i krój napisów, a potem możesz zmienić każdy szczegół.
- Nowe na plakacie: 16 barw papieru i własne barwy, 9 nowych palet modelu, 6 sposobów cieniowania, 8 motywów za modelem, 4 rodzaje cienia, 5 krojów napisów, 4 nowe ramy oraz formaty A1, 11 × 17, 18 × 24 i 24 × 36 cali. Dotychczasowe plakaty wyglądają jak wcześniej.
- Po zmianie rzutowania lub odbiorcy na ciasnym arkuszu rzuty zsuwają się do siebie, zamiast wychodzić poza ramkę. Gdy arkusz mimo to jest za mały, po zmianie odbiorcy dodatek mówi to wprost i proponuje utworzyć rysunek od nowa.
- Na plakacie bez dolnego pasa nie ma już liter bez objaśnienia.
- Stożkowe dno po wiertle nie dostaje już wymiarów ani opisu fazy, bo wynika z narzędzia.

## 2.1 — 31.12.2026

- **Duży model daje wybór zamiast błędu.** Dodatek proponuje wersję uproszczoną, bez radełkowania i drobnych wypustek, albo pełne liczenie z orientacyjnym czasem. Uproszczenie nie zmienia Twojego modelu ani wymiarów części.
- **Kolor na plakacie z dużego modelu.** Światłocień nie znika już przy kilku tysiącach ścian.
- **Cale i arkusze ANSI A i ANSI B** w stylach ISO i warsztatowym. Przełącznik „Jednostki” zmienia nowe rysunki i arkusze otwartego dokumentu, w obie strony; Ctrl+Z cofa. Cale mają trzy miejsca po przecinku. Rozmiar istniejącego arkusza zostaje, a gwinty metryczne zachowują oznaczenie M.
- FreeCAD ma jeden układ jednostek na cały dokument, więc po przejściu na cale model też pokazuje cale. Kształt się nie zmienia.
- Przy pierwszym uruchomieniu w systemie z ustawieniami USA wybrane są cale.
- **Dziewięć trudniejszych części w autoteście**: rowek pod pierścień, tuleja stopniowana, śruba sześciokątna, fasolki, zaokrąglona kieszeń z otworem w dnie, oprawa łożyska, stożek, ścięte naroże, gwint z podcięciem. Wersja 2.0 nie rysowała dobrze żadnej z nich. Przed testem wybierasz zestaw.
- Rysunek dostaje brakujące położenia: każdą płaszczyznę, oś i kieszeń można zmierzyć od brzegu części. Jednakowe fasolki opisuje jeden wymiar, na przykład 2×40.
- Rowki pod pierścienie, stożki, podcięcia gwintu i otwory stopniowane mają wymiary. Położenie rowka wpustowego liczy się od najbliższego odsadzenia.
- Liczby pod przekrojem nie wchodzą na jego podpis. Linie pomocnicze czasem jeszcze go przecinają.

## 2.0 — 31.12.2026

Naprawione błędy, które wykrył autotest wersji 1.9. Teraz przechodzi 10 z 10 części w obu rzutowaniach.

- **Rowki wpustowe** na wałku i w piaście mają szerokość, długość, położenie od czoła i głębokość (d − t1 na wałku, d + t2 w piaście). Wałek dostaje przekrój przez rowek, a zaokrąglone końce rowka są okrągłe także na papierze.
- **Modelowany gwint zewnętrzny** ma oznaczenie, na przykład M16, długość i umowny rysunek według PN-EN ISO 6410-1 zamiast zwojów. Rozmiar pochodzi z dodatku Gwintownik albo z pomiaru zwojów. Klasę tolerancji podajesz sam.
- **Średnice otworów i promienie nie giną**, gdy rysunek ma linie niewidoczne. W FreeCAD 26.3 ginęły na przykład na płycie z kieszenią.
- Długość czopu obejmuje fazę. Otwory i kieszenie mają położenie od brzegów. Otwór przecięty rowkiem ma średnicę.
- Jednakowe zaokrąglenia opisuje jeden wymiar, na przykład 4×R5.
- Krótsze wymiary stoją bliżej części, każdy po stronie tego, co opisuje. Linie mają odstęp co najmniej 5,6 mm i omijają litery przekroju, tabliczkę i sąsiednie rzuty.
- Znikły powtórzone wymiary, zamknięte łańcuchy, podwójny opis fazy i drugi, identyczny rzut wałka.
- Na okręgu podziałowym zamiast „co 60°” jest samo (60°), zrozumiałe w każdym języku.
- Zmiana rzutowania na ciasnym arkuszu przestawia wymiary, gdy rzuty weszły na napisy. Na bardzo pełnym arkuszu lepiej utworzyć rysunek od nowa; dodatek wymieni zasłonięte napisy.
- Przekrój przez rowek i umowny gwint powstają w stylach ISO i warsztatowym. W pozostałych stylach szerokość i głębokość rowka oraz oznaczenie modelowanego gwintu dodaj ręcznie.
- Autotest ma dziesiątą część: płytę z kieszenią i zaokrąglonymi narożami.

## 1.9 — 31.12.2026

- **Rzutowanie europejskie albo amerykańskie jednym kliknięciem.** Przełącznik z symbolem jest w karcie „Najważniejsze ustawienia”. Zmienia nowe rysunki i arkusz otwarty w oknie: rzuty zmieniają miejsce, symbol w tabliczce też, a wymiary i ręczne poprawki zostają. Działa w obie strony, Ctrl+Z cofa.
- To samo robi przycisk **Rzutowanie: Europa ↔ USA** na pasku narzędzi, na przykład dla rysunku otrzymanego od kogoś z innego kraju.
- Przy pierwszym uruchomieniu w systemie z ustawieniami USA lub Kanady wybrane jest rzutowanie amerykańskie. Wcześniejszy wybór zostaje.
- **Autotest na częściach wzorcowych** (menu ☰, „Dane wykonawcze i kontrola”). Dodatek rysuje dziewięć części o znanych wymiarach: wałki, rowki wpustowe, gwinty, kołnierz, wspornik. Potem sprawdza komplet wymiarów i zasady norm. Raport można skopiować i wysłać.
- Autotest znalazł błędy w siedmiu z dziewięciu części. Ta wersja jeszcze ich nie poprawia; kolejność prac jest w [planie](https://github.com/SQ2KRR/RysunekTechniczny/blob/main/docs/PLAN_WYMIAROWANIA.md).

## 1.8 — 31.12.2026

- Po angielsku i rosyjsku obok polskiej nazwy jest dopisek, co dodatek robi: **Rysunek Techniczny (Technical Drawing)**. Widać go na liście środowisk, w menu i na stronie projektu. Po polsku nazwa jest bez zmian.
- Polskie i rosyjskie litery w menu dodatku są poprawne od pierwszego otwarcia. Wcześniej FreeCAD pokazywał na przykład „Arkusz i ukÅ‚ad”.
- Rysunki są takie same jak w 1.7.

## 1.7 — 31.12.2026

- **Rysunek powstaje także z dużych modeli.** Wcześniej statyw z moletowanymi pokrętłami (2772 ściany) kończył się komunikatem „Ponad 2000 ścian” albo „Przekroczono limit ścian dla projekcji HLR”. Teraz limit to 12 000 ścian. Ten statyw przechodzi we wszystkich ośmiu stylach.
- Rozpoznawanie otworów i walców jest dużo szybsze: dla całego statywu 9 sekund zamiast ponad 7 minut.
- Model powyżej 2000 ścian albo z wielu części dostaje rysunek złożeniowy: rzuty, izometrię i wymiary gabarytowe. Pełne wymiary i opisy otworów powstają, gdy zaznaczysz pojedynczą część.
- W bardzo gęstych rzutach wymiar gabarytowy trzyma się skrajnych krawędzi. Po zmianie modelu utwórz taki rysunek ponownie.
- **Panel zawsze otwiera się na pełną wysokość okna po prawej**, na zakładce obok „Zadań”. Wcześniej pusty panel „Zadania” zabierał miejsce i dodatek kulił się w dolnym rogu.
- Wygląd jest wspólny dla wszystkich dodatków SQ2KRR: ten sam nagłówek z przyciskami „?”, „◐” (wygląd), flagą i „☰”, te same kolory pól, list i przycisków.
- Przycisk „◐” daje cztery ustawienia: Auto (jak FreeCAD), Jasny, Ciemny i Wysoki kontrast. Wybór działa od razu we wszystkich dodatkach. Auto rozpoznaje teraz ciemny motyw FreeCAD, więc znikły białe pola na ciemnym tle.
- Szerokość panelu jest zapamiętywana i wspólna. Panel odpięty lub przeniesiony zostaje tam, gdzie go położysz.

## 1.6 — 31.12.2026

- **Przycisk języka z flagą w nagłówku panelu.** Do wyboru: Auto (jak FreeCAD), polski, angielski i rosyjski. Wygląda tak samo we wszystkich dodatkach SQ2KRR.
- Wybór języka jest wspólny: zmiana w jednym dodatku działa w pozostałych. Program proponuje ponowne uruchomienie FreeCAD, żeby cały interfejs zmienił się naraz.
- Wybrany wcześniej język zostaje zachowany.

## 1.5 — 30.12.2026

Poprawki po recenzji mnesarco ([zgłoszenie 2](https://github.com/SQ2KRR/RysunekTechniczny/issues/2)) i dalszy ciąg języków.

- **Rosyjski interfejs**: panel, komunikaty, raporty i dymki. Tabliczka ISO i warsztatowa ma rosyjskie nagłówki.
- **Plakat i plansza Leonarda także po angielsku.** Wybierasz to w polu **Opisy**. Historyczne pisma nie mają cyrylicy, więc przy rosyjskim interfejsie napisy plansz są angielskie.
- Po angielsku są już pytania w oknach potwierdzeń i pola tabliczki, wcześniej pominięte.
- Raport nazywa cechy słowami, na przykład „Kieszeń”, zamiast pokazywać wewnętrzny zapis programu.
- Panel nie zaczyna własnych obliczeń, gdy polecenie z menu czeka na geometrię rysunku.
- Ustawienia, informacje i kontrola rysunku działają także podczas edycji innego obiektu.
- Dla programistów: próby w GitHub Actions, `pyproject.toml`, test jednej wersji w całym wydaniu. Usunięto stare skrypty wydania 1.0 i pocięte archiwum; samo wydanie 1.0.0 pozostaje w Releases.

Bez zmian pozostają skrót `RT_` w nazwach poleceń i układ folderów. Ich zmiana usunęłaby polecenia z pasków narzędzi, które ktoś już ustawił.

## 1.4 — 30.12.2026

Poprawki po raporcie, który przysłał JohnOCFII ([zgłoszenie 3](https://github.com/SQ2KRR/RysunekTechniczny/issues/3)).

- **Angielski interfejs** obejmuje teraz także komunikaty, raporty, dymki, nazwy rzutów i nagłówki tabliczki. Wcześniej tłumaczona była tylko część okna.
- **Krótki raport** po opracowaniu rysunku ma trzy części: co się nie udało, co sprawdzić i informacje. Powtarzające się uwagi są połączone. Pełny raport techniczny włącza się jednym polem wyboru.
- **Rzut z osiami otworów** nie jest już pomijany przy sprawdzaniu wymiarów. Dodatek brał własne osie za część obrysu.
- **Izometria części z zaokrągleniami** powstaje; wcześniej odrzucała ją zbyt ostra kontrola rozmiaru. Jeśli się nie uda, komunikat podaje przyczynę.
- **Fałszywe konflikty wymiarów** w oknie wyniku zniknęły. Kontrola czeka na przeliczenie rysunku.
- Kontrola układu liczy zasłonięte napisy, a nie dozwolone przecięcia linii pomocniczych.
- `testy/test_tlumaczenia.py` wykrywa tekst bez angielskiego odpowiednika.

Treść plansz historycznych i plakatu pozostaje polska, jeśli jej nie zmienisz. Pełny raport nadal jest długi.

## 1.3 — 30.12.2026

- Dodatek można zainstalować i aktualizować z menedżera dodatków FreeCAD. Adres repozytorium podajesz raz w ustawieniach menedżera.
- Dodatek nie zmienia już listy ścieżek Pythona; robi to sam FreeCAD.

## 1.2 — 30.12.2026

Poprawka brakujących wymiarów, zgłoszona przez JohnOCFII ([zgłoszenie 3](https://github.com/SQ2KRR/RysunekTechniczny/issues/3)).

- **Głębokość kieszeni** pojawia się także wtedy, gdy kieszeń ma zaokrąglone naroża lub brzegi albo przecina ją otwór. Wymiar dostają też stopnie.
- **Dwa jednakowe otwory** dostają położenie i rozstaw. Wcześniej para otworów zostawała bez położenia.
- **Równe kieszenie obrócone względem siebie** są zwymiarowane osobno, choć w szkicu liczbę ma tylko jedna z nich.
- **Rzuty pokazują część od strony kieszeni**, jeśli nie pogarsza to widoczności otworów i przekrojów.
- Zaokrąglone naroża kieszeni nie dostają osi, jakby były otworami.
- Próby tych poprawek są w `testy/wymiary_freecad.py`.

Nadal trzeba dodać ręcznie długość, szerokość i położenie zaokrąglonej kieszeni, jeśli model nie ma szkicu PartDesign z wymiarami.

## 1.1 — 30.12.2026

- Dodatek nazywa się teraz **Rysunek Techniczny** (dawniej TechDraw Studio): w menu, oknach, komunikatach i dokumentacji.
- Numer wersji ma postać X.Y.
- Folder dodatku, nazwy poleceń i ustawienia użytkownika zostają bez zmian, więc wcześniejsze rysunki się otwierają.

## 1.0.10 · Wersja testowa

- Rzuty i przekroje tworzą zwarty, wyśrodkowany zespół. Po wymiarowaniu generator może przesunąć cały zestaw nad tabliczką z zachowaniem wzajemnego wyrównania.
- Współczesny generator automatyczny planuje izometrię po wymiarach i odnośnikach. Widok poglądowy zajmuje miejsce przy rzucie głównym i jest ograniczony rozmiarem jego obrysu.
- Przy ręcznej podziałce automatyczny dobór formatu preferuje najmniejszy mieszczący wyrównane widoki arkusz.

## 1.0.9 · Wersja testowa

- Dla płyt o takim samym pokryciu otworów i przekrojów planer preferuje mniejszą obwiednię rzutu, a przy remisie szerszy układ. Na modelu „holebox” eliminuje to obrót rzutu o 45° i umożliwia użycie wymiarów ze szkicu.
- W układzie trzech rzutów domyślne położenie przekroju pozwala użyć rozpoznanego cięcia przez oś otworu w wybranym kierunku.
- Odnośniki wybierają grot z dostępnych wartości FreeCAD. Poprawny odnośnik fazy powstaje przed usunięciem zastępowanych wymiarów.

## 1.0.8 · Wersja testowa

- Pusty rzut nie blokuje pomiarów na gotowych widokach. Raport wskazuje pominięty rzut, a jego obwiednia służy wyłącznie do zarezerwowania miejsca.
- Układ trzech rzutów wypełnia arkusz przy podziałce automatycznej, również po wczytaniu wcześniejszych preferencji. Podziałka ręczna jest respektowana.
- Osobny przycisk „PNG…” otwiera zapis arkusza w 300 DPI.

## 1.0.7 · Wersja testowa

- Wybranie układu trzech rzutów przełącza skalę zalecaną na wypełnienie arkusza. Podziałkę można potem zmienić w panelu.
- W tym układzie przekrój ustawiony na 50% przechodzi przez oś kanału, jeśli analiza rozpoznała dominujący kanał. Można wyłączyć cięcie lub ustawić własne położenie.
- Przed wymiarowaniem dodatek czeka na rzuty i ponawia obliczanie brakujących obrysów. Gabaryt może zostać przeniesiony na gotowy rzut tej samej grupy, a brak obrysu trafia do raportu.
- Jeżeli pierwsza z równoważnych projekcji nie mieści wymiaru długości, planer sprawdza następne projekcje.

## 1.0.6 · Wersja testowa

- Przycisk „Zapisz jako…” przy opracowaniu rysunku zapisuje bieżący arkusz jako PNG lub JPG w 300 DPI albo jako natywny PDF lub SVG.
- Ustawienie „3 rzuty i maks. 1 przekrój” we współczesnych stylach ISO i warsztatowym tworzy przód, górę i lewy bok w jednej podziałce. Przekrój wynika z ustawienia panelu. Widoki dodatkowe są dostępne w trybie doboru automatycznego.

## 1.0.5 · Wersja testowa

- Analiza w kreatorze przelicza zaległe operacje modelu przed pobraniem geometrii. Dotyczy również zależności źródła, które FreeCAD oznaczył jako oczekujące na przeliczenie.
- Komunikat podaje nazwę operacji i stan FreeCAD, gdy geometria nadal wymaga przeliczenia lub zawiera błąd. Kontrola po analizie zachowuje porównanie podpisu BREP.

## 1.0.4 · Wersja testowa na bazie 1.0.2 MOD

- Głębokość potwierdzonej zamkniętej kieszeni można wymiarować na bocznym rzucie z liniami niewidocznymi. Automat sprawdza obie krawędzie ścian między wlotem a dnem i tworzy natywny wymiar TechDraw. Przekrój i linie widoczne mają pierwszeństwo, gdy dają ten sam wymiar.
- Dobór widoków zachowuje dodatkowy rzut boczny, jeśli przekrój omija dno kieszeni. Przeliczenie linii niewidocznych odbywa się przed planowaniem wymiarów.
- Raport po dopracowaniu ponownie odczytuje geometrię i zapisane wymiary. Dwie potwierdzone współrzędne środka od krawędzi obrysu na jednym rzucie pokrywają położenie osi w raporcie.

## 1.0.2 · 13 grudnia 2026 · Uwagi z forum FreeCAD (klocek „holebox”)

**Rzuty bez nadmiaru.** Płyta z wyciągnięcia (stały przekrój: dwa poziomy czół, ściany boczne i otwory równoległe do wyciągnięcia) dostaje rzut główny wzdłuż wyciągnięcia i przekrój przez otwory zamiast trzech rzutów. Bez otworów — rzut główny i jeden rzut boczny. Grubość wymiarowana na przekroju. Przekrój stoi w rzucie (pod rzutem przy cięciu poziomym, obok przy pionowym), gdy nie zmniejsza to podziałki; odstęp mieści strzałkę z literą cięcia i pas wymiarów.

**Osie otworów.** Krzyż osi (cienka kreska–kropka, ISO 128-20 typ 04, 3 mm poza obrysem) w rzucie od czoła, oś wzdłuż otworu w przekroju i w rzucie z liniami niewidocznymi. Współosiowe stopnie dzielą jedną oś. Osie części obrotowych także w rzutach bocznych.

**Położenie otworów.** Wymiary ze szkicu konstruktora (więzy odległości punkt–prosta, punkt–punkt, DistanceX/Y) trafiają na rzut równoległy do szkicu jako natywne wymiary TechDraw; wymiar, który już jest na arkuszu (także gabaryt na innym rzucie), nie jest powtarzany. Otwór bez więzów położenia: od osi części obrotowej, a w płycie od najbliższej prostej krawędzi obrysu. Szyki i wzory na okręgu opisuje rozstaw. Wymiar szczegółowy stoi bliżej rzutu, gabaryt dalej; gdy drugi pas wymiarów wychodzi poza ramkę, rzuty przesuwają się w stronę wolnego miejsca.

**Faza zawsze opisana, jednym zapisem.** Rozpoznanie płaskiej fazy krawędzi (dwie płaszczyzny w wypukłym narożniku) i odnośnik „5 × 45°” na linii fazy zamiast dwóch wymiarów nóg; jednakowe fazy — „4× 5 × 45°”. Fazy stożkowe części toczonych też dostają odnośnik. Przyczyna braku opisu: przy włączonych liniach niewidocznych automat nie łączył nóg fazy w parę.

**Linie niewidoczne.** Rzut, który przy włączonych liniach niewidocznych ich nie pokazał (HLR liczone w tle), jest liczony ponownie. Automat sam włącza je w rzutach bocznych, gdy głębokości otworu lub dna kieszeni nie pokazuje żaden przekrój.

**Sprawdzono** w FreeCAD 26.3.0 (Linux, GUI pod Xvfb): holebox.FCStd z forum (ISO, warsztatowy, GOST PL), płyta z kieszenią i dwoma otworami (więzy w szkicach), pokrętło (ISO, warsztatowy, linie niewidoczne włączone i wyłączone), kołnierz z gwintami w szyku, zespół kołnierza i pokrętła; plansze Leonardo, Tesla i plakat bez zmian.

## 1.0.1 · 12 grudnia 2026 · Poprawki plakatu

**Kolorowy model na plakacie także dla zespołów.** Ramię koparki (przykład AssemblyExample z FreeCAD) wychodziło jako sam rysunek konturowy, choć wybrano „Kolorowy model”. Przyczyna: OCCT zwracał pustą siatkę dla płaskich ścian ogniwa łyżki złożonych z samych łuków, a jedna pusta ściana odrzucała siatkę całego widoku. Teselacja ponawia teraz próbę z drobniejszą odchyłką, a potem przez MeshPart; pomijalnie mała ściana nie blokuje reszty. Dotyczy też cieniowania rzutów, kreskowania przekrojów i tworzących walców.

**Większe rzuty wokół widoku ogólnego.** Układ centralny dobiera szerokość kolumn bocznych, podział rzutów na strony i ułożenie w jednej lub dwóch podkolumnach tak, by podziałka rzutów była największa, a widok ogólny pozostał wyraźnie największy. Pokrętło Ø40 z pięcioma rzutami: 1:1 zamiast 1:4; ramię koparki: 1:10 zamiast 1:20. Krótkie wymiary mają groty na zewnątrz („103,4” nie ginie pod strzałkami), a litery odnośników omijają pasy wymiarów.

**Dane i legenda plakatu.**
- Zespół: najpierw liczba części, gabaryt, materiał i masa, potem cechy wykonawcze z nazwą części („Bucket: gwint …”). Zwykłe otwory poszczególnych części nie zajmują już karty — podsumowuje je wiersz „Otwory: …”. Długie wyliczenia średnic skrócone wielokropkiem (pełne w raporcie).
- Legenda objaśnia tylko litery widoczne na plakacie; gdy brakuje miejsca, najpierw mniejsze pismo i więcej kolumn.
- Nazwy części bez przyrostków łączy FreeCAD („Boom001” → „Boom”), gdy skrót jest jednoznaczny.
- „Widok od +Z” z arkusza podpisany względem znanych rzutów („widok z tyłu”).
- Litery na dużym widoku ogólnym znajdują miejsce dalej od kotwicy (wcześniej pokrętło nie miało ani jednej).

**Przekroje na planszach** dostają opisy cech jak pozostałe figury (gwintowany otwór w przekroju to „Gwint M3 – 6H”, a nie „otwór Ø2,5”). Ściany przekroju są wiązane ze ścianami modelu geometrycznie, nie po numerze. Jedna ściana należąca do kilku cech dostaje opis najważniejszej (gwint przed otworem pod gwint).

**Notatki Leonarda** dzielone między pola na granicy zdań — gabaryt nie urywa się w pół liczby.

**Sprawdzono** w FreeCAD 26.3.0 (Linux, GUI pod Xvfb): plakat AssemblyExample (13 części) w trybach jeden kolor, kolory części i pióro; plakat pokrętła z modelu (5 rzutów) i z arkusza; plansze Leonardo, Tesla, Edison; arkusze ISO i warsztatowy.

## 1.0.0 · 12 grudnia 2026 · Wydanie

**Rozpoznawanie cech bryły (nowy moduł rt_rozpoznanie_cech).** Analiza ścian B-Rep zamiast krawędzi rzutu: otwory przelotowe i nieprzelotowe, wytoczenia, wybrania pierścieniowe wokół piasty, gwinty z PartDesign::Hole (także kilka okręgów w jednym szkicu i operacje powielone szykiem), wielowypusty i uzębienia z liczbą zębów, wzory otworów na okręgu podziałowym, czopy, fazy, stożki oraz moletowanie z danych Surface Studio. Wynik w raporcie („Rozpoznane cechy”), w opisach plansz i w odnośnikach arkusza. W zespole każda bryła jest rozpoznawana osobno.

**Gwint i moletowanie na każdym arkuszu wykonawczym** (ISO, warsztatowy, GOST PL, Lwów 1931 — wcześniej tylko ISO i warsztat, a opis moletowania nie powstawał wcale):
- odnośnik z półką „M3 – 6H” wskazujący otwór (w widoku od czoła — łuk 3/4 średnicy nominalnej, w przekroju — cienkie linie gwintu); jednakowe otwory jednym odnośnikiem „2× M5 – 6H, gł. 8”;
- automatyczny wymiar Ø wiertła pod gwint (np. Ø2,5) zastąpiony oznaczeniem gwintu;
- „Moletowanie RGE 1,0 DIN 82” z fragmentem wzoru moletu na tworzącej walca (kąty wg DIN 82, linie cienkie ciągłe).
- Przyczyna braku opisu moletowania: podpis geometrii liczony z eksportu BREP zmieniał się po dobudowaniu siatki wyświetlania, więc kontrola odrzucała każdy opis. Podpis liczony jest teraz z niezmienników geometrii.

**Plansze epok.**
- Przywrócono pismo historyczne: domyślnie litery rysowane piórem STUDIO (Leonardo, Tesla, Edison). Nowy przełącznik „Pismo”: Pióro historyczne / Druk klasyczny (Old Standard, Fondamento) z próbką w panelu. „Fig.” Tesli zawsze kaligrafią.
- Widok ogólny (izometria) pokazuje czoło części, także gdy kamera 3D patrzyła od tyłu (pokrętło od strony wskaźnika, nie kieszeni). Dotyczy plansz, plakatu i izometrii arkusza.
- Plakat z arkusza: większe rzuty boczne (koniec podziałek 1:10 dla małych części) i podpisy rzutów bez przyrostków FreeCAD („przód001” → „widok z przodu”).
- Opisy techniczne zwięzłe i warsztatowe („Gwint M3 – 6H”, „Moletowanie RGE 1,0 DIN 82 na Ø40”, „Wielowypust wewnętrzny z = 18”) zamiast wpisów diagnostycznych Surface Studio.
- Tytuł, podpisy figur i notatki planszy należą do modelu: po wybraniu innego modelu wracają do domyślnych (wcześniej np. „Ramię koparki” trafiało na planszę pokrętła).

**Panel.** Karta „Najważniejsze ustawienia” zaraz pod stylem: nazwa, numer, materiał, autor i — zależnie od stylu — format, orientacja, podziałka, przekrój, izometria albo pismo, papier, pismo lustrzane, format planszy. Pozostałe kroki w zwiniętej karcie „Więcej ustawień”, narzędzia specjalne w „Zaawansowane”.

**Arkusze.**
- Wymiary zaokrąglane jak przy ręcznym wymiarowaniu: najwyżej 2 miejsca po przecinku (kąty 1) — 9,93 zamiast 9,925278.
- Podpis przekroju („Przekrój A–A”) jest przeszkodą przy układaniu wymiarów i odnośników; na kolejnych arkuszach tego samego modelu bez przyrostka „001”.
- Zgodność z Pythonem 3.10–3.11: usunięto zapis f-string wymagający Pythona 3.12 (panel nie otwierał się w części instalacji FreeCAD).

**Sprawdzono** w FreeCAD 26.3.0 (conda-forge, Linux, GUI pod Xvfb) na modelu pokrętła z gwintem M3, moletowaniem RGE i wielowypustem, na kołnierzu z gwintami M6 i 2× M5 oraz na zespole obu części: arkusze ISO, warsztatowy, GOST PL i Lwów 1931, plansze Leonardo, Tesla, Edison w obu trybach pisma, plakat z modelu i z arkusza, kamera od przodu i od tyłu. Windows i wydruk fizyczny nie były sprawdzane.

## 0.9.2 · 12 grudnia 2026 · Wydanie testowe

- Rejestracja środowiska poprzedza import tłumaczeń, modułów rysunkowych i czcionek. Zachowano identyfikator RysunekTechnicznyWorkbench.
- Samodzielne makro instalacyjne wybiera profil używany przez uruchomiony FreeCAD, kontroluje integralność plików, rozpoznaje ukrycie środowiska i zachowuje kopie przy aktualizacji.
- Instalacja ręczna używa bezpośrednio InitGui.py. W repozytorium pozostaje package.xml. Silnik rysunkowy jest zgodny z 0.9.1.

## 0.9.1 · 12 grudnia 2026 · Wydanie testowe

- Rejestracja środowiska i menu po dodaniu obsługi języków. Zachowano identyfikator RysunekTechnicznyWorkbench.
- Rozpoznawanie nadrzędnego arkusza w FreeCAD 1.0, także dla elementów grupy rzutów. Kontrola BREP korzysta z niezależnej kopii kształtu.
- Dodatkowe propozycje położenia wymiarów i rezerwa na oznaczenia przekrojów. Kontrola rzeczywistej pozycji adnotacji po przyciągnięciu w TechDraw.
- Widoczne ostrzeżenie o rozbieżności danych gwintu. Odczyt nie zmienia parametrów Hole.
- Czytelny postęp, powrót obsługi zaznaczenia po zamknięciu panelu oraz okno informacji z pomocą offline i kopiowaniem wersji.
- Obsługa układu pisma w Qt 5. Nowe tła i miniatury utworzone lokalnie. Dodano metadane FreeCAD, instrukcję PL/EN i informacje licencyjne.

## 0.9.0

- Polski i angielski interfejs, wybór języka tabliczki, odczyt danych gwintu z zapisanego dokumentu.
- W archiwum do przeglądu źródeł brakowało zasobów potrzebnych do normalnego użycia. Instalację należy wykonać z kompletnego wydania.

## 0.8.x

- Automatyczny układ i wymiarowanie, kontrola arkuszy, dobór rzutów, numeracja i warianty szablonów.
