<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/RysunekTechniczny.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Rysunek Techniczny"></p>

# Rysunek Techniczny 1.0.10

[Polski](README.md) · [English](README.en.md) · **Русский**

**От 3D-модели к редактируемому чертежу.**

Выделите тело и выберите стиль, а дополнение предложит виды, разрезы и размеры. Затем чертёж можно доработать в TechDraw. Работает без интернета. Прежнее название — TechDraw Studio.

| Версия | Состояние | Требования | Лицензия |
|:---:|:---:|:---:|:---:|
| 1.0.10 | для испытаний | FreeCAD 1.0+, TechDraw | [MIT](LICENSE) |

### [⬇ Скачать версию 1.0.10](https://github.com/SQ2KRR/RysunekTechniczny/raw/main/docs/downloads/TechDrawStudio_1.0.10_MOD.zip)

<table>
<tr>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-workshop-final.jpg" alt="Цеховой стиль"><br><sub>Цеховой стиль</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-leonardo-calligraphy.jpg" alt="Стиль Леонардо"><br><sub>Стиль Леонардо</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/excavator-poster-blue.jpg" alt="Технический плакат"><br><sub>Технический плакат</sub></td>
</tr>
</table>

## Возможности

- Автоматические виды, разрезы, изометрия и размеры
- Обозначения отверстий, резьб и накатки
- Восемь стилей: ISO, цеховой, Львов 1931, ГОСТ, Леонардо, Эдисон, Тесла и плакат
- Основные надписи и постоянная нумерация
- Экспорт в SVG, PDF и PNG 300 dpi

## Установка

1. Закройте FreeCAD и переместите прежнюю версию за пределы каталога `Mod`.
2. Распакуйте папку `RysunekTechniczny` в `Mod`. Каталог данных покажет `App.getUserAppDataDir()` в консоли Python FreeCAD.
3. Запустите FreeCAD. В списке верстаков пока осталось старое имя **TechDraw Studio**.

## Перед использованием

- Перед изготовлением детали проверьте виды, размеры и допуски.
- Версия проверена на отдельных моделях в FreeCAD 1.0 под Linux. Ошибка в Windows с фланцем и смоделированной резьбой пока не исправлена.
- Исторические листы — современная интерпретация, а не патентные документы.

## Документация

- [Установка и помощь (на английском)](docs/INSTALL.md)
- [Галерея: 18 примеров](docs/GALLERY.md)
- [Новое в 1.0.10](RELEASE_NOTES_1.0.10.md)
- [История изменений](CHANGELOG.md)
- [Материалы других авторов](THIRD_PARTY.md)
- [Подробное описание (на польском)](docs/OPIS_SZCZEGOLOWY.md)
- [Сообщить об ошибке](https://github.com/SQ2KRR/RysunekTechniczny/issues)

## Лицензия

Код и документация проекта: [MIT](LICENSE). Библиотеки и материалы других авторов сохраняют свои лицензии.

---

<p align="center"><a href="https://github.com/SQ2KRR">Все проекты</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Правила проектов (на польском)</a></p>
