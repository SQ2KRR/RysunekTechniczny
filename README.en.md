<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/RysunekTechniczny.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Rysunek Techniczny"></p>

# Rysunek Techniczny (Technical Drawing) 3.0

[Polski](README.md) · **English** · [Русский](README.ru.md)

**From a 3D model to an editable engineering drawing.**

Select a solid and a style, and the add-on proposes views, sections and dimensions. You can then refine the drawing in TechDraw. It works offline. Formerly TechDraw Studio.

| Version | Status | Requires | Licence |
|:---:|:---:|:---:|:---:|
| 3.0 | for testing | FreeCAD 1.0+, TechDraw | [MIT](LICENSE) |

### [⬇ Download version 3.0](https://github.com/SQ2KRR/RysunekTechniczny/raw/main/docs/downloads/RysunekTechniczny-3.0.zip)

<table>
<tr>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-workshop-final.jpg" alt="Workshop style"><br><sub>Workshop style</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-leonardo-calligraphy.jpg" alt="Leonardo style"><br><sub>Leonardo style</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v2/style-plakatu.jpg" alt="Poster styles"><br><sub>Poster styles</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/statyw_arkusz_prezentacyjny.webp" width="100%" alt="Antenna tripod — presentation drawing, design study from a 3D model"><br><sub>Antenna tripod — presentation drawing, design study from a 3D model</sub></p>

<table>
<tr>
<td width="50%" align="center"><a href="grafiki/mikrofon-sojuz-17-leonardo.webp"><img src="grafiki/mikrofon-sojuz-17-leonardo.webp" alt="Sojuz 17 microphone — Leonardo style"></a><br><sub>Sojuz 17 microphone — Leonardo style</sub></td>
<td width="50%" align="center"><a href="grafiki/gornoplat-art-deco.webp"><img src="grafiki/gornoplat-art-deco.webp" alt="High-wing aircraft — Art Deco poster"></a><br><sub>High-wing aircraft — Art Deco poster</sub></td>
</tr>
<tr>
<td width="50%" align="center"><a href="grafiki/gornoplat-cyjanotypia.webp"><img src="grafiki/gornoplat-cyjanotypia.webp" alt="High-wing aircraft — blueprint"></a><br><sub>High-wing aircraft — blueprint</sub></td>
<td width="50%" align="center"><a href="grafiki/gornoplat-czerwone-kolo.webp"><img src="grafiki/gornoplat-czerwone-kolo.webp" alt="High-wing aircraft — red circle poster"></a><br><sub>High-wing aircraft — red circle poster</sub></td>
</tr>
</table>

## Features

- Automatic views, sections, isometric view and dimensions
- One click for a European drawing (ISO, millimetres, A4 and A3) or a US drawing (ASME Y14.5, inches, ANSI A and ANSI B)
- Callouts for holes, metric and inch threads, keyways and knurls; large knurled models are simplified automatically
- Eight styles: ISO, workshop, Lwów 1931, GOST, Leonardo, Edison, Tesla and a poster with 15 ready-made looks
- Title blocks and persistent drawing numbers
- SVG, PDF and 300 dpi PNG export
- Simple and advanced mode, and a description of every setting at hand, even with tooltips turned off

## Installation

**From the FreeCAD Addon Manager.** Remove any copy you installed by hand from the `Mod` folder. In the manager settings, under **Custom repositories**, add `https://github.com/SQ2KRR/RysunekTechniczny` with the branch `main`. Then find the add-on in the list and install it.

**By hand from the package:**

1. Close FreeCAD and move any previous version out of the `Mod` folder.
2. Extract the `RysunekTechniczny` folder into `Mod`. Run `App.getUserAppDataDir()` in the FreeCAD Python console to find the data folder.
3. Start FreeCAD and select the **Rysunek Techniczny (Technical Drawing)** workbench.

## First steps

1. Open a model and select the finished solid or Body.
2. Choose a style, for example **ISO**, and a scale. **Fill** fits the drawing to the sheet.
3. Press **Generate drawing** and read the report.
4. Adjust the dimensions and title block in TechDraw, then save as PDF, SVG or PNG.

## Before you use it

- Check the views, dimensions and tolerances before making a part.
- Version 2.3 was checked in FreeCAD 26.3 on Linux, on twenty-nine reference parts in both projections. You add the thread tolerance class yourself. A reported Windows issue with a flange and fully modelled thread remains open.
- The historical plates are modern interpretations, not patent documents.

## Documentation

- [Installation and help](docs/INSTALL.md)
- [Gallery of 20 examples](docs/GALLERY.md)
- [Dimensioning improvement plan (Polish)](docs/PLAN_WYMIAROWANIA.md)
- [Changelog](CHANGELOG.md)
- [Third-party notices](THIRD_PARTY.md)
- [Detailed description (Polish)](docs/OPIS_SZCZEGOLOWY.md)
- [Report a problem](https://github.com/SQ2KRR/RysunekTechniczny/issues)

## Licence

Project code and documentation: [MIT](LICENSE). Third-party libraries and materials keep their own licences.

---

<p align="center"><a href="https://github.com/SQ2KRR">All projects</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Project standard (Polish)</a></p>
