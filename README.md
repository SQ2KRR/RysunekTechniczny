<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/RysunekTechniczny.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Rysunek Techniczny"></p>

# Rysunek Techniczny (Technical Drawing) 3.0

**Polski** · [English](README.en.md) · [Русский](README.ru.md)

**Od modelu 3D do edytowalnego rysunku technicznego.**

Zaznaczasz bryłę, wybierasz styl, a dodatek proponuje rzuty, przekroje i wymiary. Rysunek dalej poprawiasz w TechDraw. Działa bez internetu. Dawniej TechDraw Studio.

| Wersja | Stan | Wymagania | Licencja |
|:---:|:---:|:---:|:---:|
| 3.0 | do prób | FreeCAD 1.0+, TechDraw | [MIT](LICENSE) |

### [⬇ Pobierz wersję 3.0](https://github.com/SQ2KRR/RysunekTechniczny/raw/main/docs/downloads/RysunekTechniczny-3.0.zip)

<table>
<tr>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-workshop-final.jpg" alt="Styl warsztatowy"><br><sub>Styl warsztatowy</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-leonardo-calligraphy.jpg" alt="Styl Leonardo"><br><sub>Styl Leonardo</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v2/style-plakatu.jpg" alt="Style plakatu"><br><sub>Style plakatu</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/statyw_arkusz_prezentacyjny.webp" width="100%" alt="Statyw do anteny — plansza prezentacyjna, studium konstrukcyjne z modelu 3D"><br><sub>Statyw do anteny — plansza prezentacyjna, studium konstrukcyjne z modelu 3D</sub></p>

<table>
<tr>
<td width="50%" align="center"><a href="grafiki/mikrofon-sojuz-17-leonardo.webp"><img src="grafiki/mikrofon-sojuz-17-leonardo.webp" alt="Mikrofon Sojuz 17 — styl Leonardo"></a><br><sub>Mikrofon Sojuz 17 — styl Leonardo</sub></td>
<td width="50%" align="center"><a href="grafiki/gornoplat-art-deco.webp"><img src="grafiki/gornoplat-art-deco.webp" alt="Górnopłat — plakat art déco"></a><br><sub>Górnopłat — plakat art déco</sub></td>
</tr>
<tr>
<td width="50%" align="center"><a href="grafiki/gornoplat-cyjanotypia.webp"><img src="grafiki/gornoplat-cyjanotypia.webp" alt="Górnopłat — białe linie na granatowym tle"></a><br><sub>Górnopłat — białe linie na granatowym tle</sub></td>
<td width="50%" align="center"><a href="grafiki/gornoplat-czerwone-kolo.webp"><img src="grafiki/gornoplat-czerwone-kolo.webp" alt="Górnopłat — plakat z czerwonym kołem"></a><br><sub>Górnopłat — plakat z czerwonym kołem</sub></td>
</tr>
</table>

## Możliwości

- Automatyczne rzuty, przekroje, izometria i wymiary
- Rysunek dla Europy (ISO, milimetry, A4 i A3) albo dla USA (ASME Y14.5, cale, ANSI A i ANSI B) jednym kliknięciem
- Opisy otworów, gwintów metrycznych i calowych, rowków wpustowych i moletu; duże modele z moletem upraszczają się same
- Osiem stylów: ISO, warsztatowy, Lwów 1931, GOST, Leonardo, Edison, Tesla i plakat z 15 gotowymi wyglądami
- Tabliczki rysunkowe i stała numeracja
- Eksport SVG, PDF i PNG 300 dpi
- Tryb prosty i zaawansowany oraz opis każdego ustawienia pod ręką, także przy wyłączonych dymkach

## Instalacja

**Z menedżera dodatków FreeCAD.** Usuń z katalogu `Mod` kopię zainstalowaną ręcznie. W ustawieniach menedżera, w tabeli **Custom repositories**, dodaj adres `https://github.com/SQ2KRR/RysunekTechniczny` i gałąź `main`. Potem znajdź dodatek na liście i zainstaluj go.

**Ręcznie z paczki:**

1. Zamknij FreeCAD i przenieś poprzednią wersję poza katalog `Mod`.
2. Rozpakuj folder `RysunekTechniczny` do `Mod`. Katalog danych pokaże `App.getUserAppDataDir()` w konsoli Pythona FreeCAD.
3. Uruchom FreeCAD i wybierz środowisko **Rysunek Techniczny**.

## Pierwsze kroki

1. Otwórz model i zaznacz gotową bryłę lub Body.
2. Wybierz styl, na przykład **ISO**, i skalę. **Wypełnij** dopasuje rysunek do arkusza.
3. Naciśnij **Opracuj rysunek** i przeczytaj raport.
4. Popraw wymiary i tabliczkę w TechDraw, a potem zapisz PDF, SVG lub PNG.

## Zanim użyjesz

- Przed wykonaniem części sprawdź rzuty, wymiary i tolerancje.
- Wersję 2.3 sprawdzono w FreeCAD 26.3 pod Linuksem, na dwudziestu dziewięciu częściach wzorcowych w obu rzutowaniach. Klasę tolerancji gwintu podajesz sam. Zgłoszony w Windows błąd z kołnierzem i modelowanym gwintem pozostaje otwarty.
- Plansze historyczne to współczesne interpretacje, a nie dokumenty patentowe.

## Dokumentacja

- [Instalacja i pomoc](docs/INSTALL.md)
- [Galeria 20 przykładów](docs/GALLERY.md)
- [Plan poprawek wymiarowania](docs/PLAN_WYMIAROWANIA.md)
- [Historia zmian](CHANGELOG.md)
- [Materiały innych autorów](THIRD_PARTY.md)
- [Szczegółowy opis](docs/OPIS_SZCZEGOLOWY.md)
- [Zgłoś błąd](https://github.com/SQ2KRR/RysunekTechniczny/issues)

## Licencja

Kod i dokumentacja projektu: [MIT](LICENSE). Biblioteki i materiały innych autorów zachowują własne licencje.

---

<p align="center"><a href="https://github.com/SQ2KRR">Wszystkie projekty</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Zasady projektów</a></p>
