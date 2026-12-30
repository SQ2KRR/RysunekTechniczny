<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/RysunekTechniczny.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Rysunek Techniczny"></p>

# Rysunek Techniczny 1.0.10

[Polski](README.md) · **English** · [Русский](README.ru.md)

**From a 3D model to an editable engineering drawing.**

Select a solid and a style, and the add-on proposes views, sections and dimensions. You can then refine the drawing in TechDraw. It works offline. Formerly TechDraw Studio.

| Version | Status | Requires | Licence |
|:---:|:---:|:---:|:---:|
| 1.0.10 | for testing | FreeCAD 1.0+, TechDraw | [MIT](LICENSE) |

### [⬇ Download version 1.0.10](https://github.com/SQ2KRR/RysunekTechniczny/raw/main/docs/downloads/TechDrawStudio_1.0.10_MOD.zip)

<table>
<tr>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-workshop-final.jpg" alt="Workshop style"><br><sub>Workshop style</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-leonardo-calligraphy.jpg" alt="Leonardo style"><br><sub>Leonardo style</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/excavator-poster-blue.jpg" alt="Technical poster"><br><sub>Technical poster</sub></td>
</tr>
</table>

## Features

- Automatic views, sections, isometric view and dimensions
- Callouts for holes, threads and knurling
- Eight styles: ISO, workshop, Lwów 1931, GOST, Leonardo, Edison, Tesla and poster
- Title blocks and persistent drawing numbers
- SVG, PDF and 300 dpi PNG export

## Installation

1. Close FreeCAD and move any previous version out of the `Mod` folder.
2. Extract the `RysunekTechniczny` folder into `Mod`. Run `App.getUserAppDataDir()` in the FreeCAD Python console to find the data folder.
3. Start FreeCAD. The workbench list still shows the old name, **TechDraw Studio**.

## Before you use it

- Check the views, dimensions and tolerances before making a part.
- Tested on selected models in FreeCAD 1.0 on Linux. A reported Windows issue with a flange and fully modelled thread remains open.
- The historical plates are modern interpretations, not patent documents.

## Documentation

- [Installation and help](docs/INSTALL.md)
- [Gallery of 18 examples](docs/GALLERY.md)
- [What is new in 1.0.10](RELEASE_NOTES_1.0.10.md)
- [Changelog](CHANGELOG.md)
- [Third-party notices](THIRD_PARTY.md)
- [Detailed description (Polish)](docs/OPIS_SZCZEGOLOWY.md)
- [Report a problem](https://github.com/SQ2KRR/RysunekTechniczny/issues)

## Licence

Project code and documentation: [MIT](LICENSE). Third-party libraries and materials keep their own licences.

---

<p align="center"><a href="https://github.com/SQ2KRR">All projects</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Project standard (Polish)</a></p>
