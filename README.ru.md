<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/RysunekTechniczny.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Rysunek Techniczny"></p>

# Rysunek Techniczny (Технический чертёж) 3.0

[Polski](README.md) · [English](README.en.md) · **Русский**

**От 3D-модели к редактируемому чертежу.**

Выделите тело и выберите стиль, а дополнение предложит виды, разрезы и размеры. Затем чертёж можно доработать в TechDraw. Работает без интернета. Прежнее название — TechDraw Studio.

| Версия | Состояние | Требования | Лицензия |
|:---:|:---:|:---:|:---:|
| 3.0 | для испытаний | FreeCAD 1.0+, TechDraw | [MIT](LICENSE) |

### [⬇ Скачать версию 3.0](https://github.com/SQ2KRR/RysunekTechniczny/raw/main/docs/downloads/RysunekTechniczny-3.0.zip)

<table>
<tr>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-workshop-final.jpg" alt="Цеховой стиль"><br><sub>Цеховой стиль</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v1/knob-leonardo-calligraphy.jpg" alt="Стиль Леонардо"><br><sub>Стиль Леонардо</sub></td>
<td width="33%" align="center"><img src="docs/gallery-v2/style-plakatu.jpg" alt="Стили плаката"><br><sub>Стили плаката</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/statyw_arkusz_prezentacyjny.webp" width="100%" alt="Штатив для антенны — презентационный лист, исследование конструкции по 3D-модели"><br><sub>Штатив для антенны — презентационный лист, исследование конструкции по 3D-модели</sub></p>

<table>
<tr>
<td width="50%" align="center"><a href="grafiki/mikrofon-sojuz-17-leonardo.webp"><img src="grafiki/mikrofon-sojuz-17-leonardo.webp" alt="Микрофон «Союз 17» — стиль Леонардо"></a><br><sub>Микрофон «Союз 17» — стиль Леонардо</sub></td>
<td width="50%" align="center"><a href="grafiki/gornoplat-art-deco.webp"><img src="grafiki/gornoplat-art-deco.webp" alt="Высокоплан — плакат в стиле ар-деко"></a><br><sub>Высокоплан — плакат в стиле ар-деко</sub></td>
</tr>
<tr>
<td width="50%" align="center"><a href="grafiki/gornoplat-cyjanotypia.webp"><img src="grafiki/gornoplat-cyjanotypia.webp" alt="Высокоплан — белые линии на синем фоне"></a><br><sub>Высокоплан — белые линии на синем фоне</sub></td>
<td width="50%" align="center"><a href="grafiki/gornoplat-czerwone-kolo.webp"><img src="grafiki/gornoplat-czerwone-kolo.webp" alt="Высокоплан — плакат с красным кругом"></a><br><sub>Высокоплан — плакат с красным кругом</sub></td>
</tr>
</table>

## Возможности

- Автоматические виды, разрезы, изометрия и размеры
- Одним нажатием чертёж для Европы (ISO, миллиметры, A4 и A3) или для США (ASME Y14.5, дюймы, ANSI A и ANSI B)
- Обозначения отверстий, метрических и дюймовых резьб, шпоночных пазов и накатки; большие модели с накаткой упрощаются сами
- Восемь стилей: ISO, цеховой, Львов 1931, ГОСТ, Леонардо, Эдисон, Тесла и плакат с 15 готовыми видами
- Основные надписи и постоянная нумерация
- Экспорт в SVG, PDF и PNG 300 dpi
- Простой и расширенный режим и описание каждого параметра под рукой, даже при отключённых подсказках

## Установка

**Через менеджер дополнений FreeCAD.** Удалите из папки `Mod` копию, установленную вручную. В настройках менеджера, в таблице **Custom repositories**, добавьте адрес `https://github.com/SQ2KRR/RysunekTechniczny` и ветку `main`. Затем найдите дополнение в списке и установите его.

**Вручную из пакета:**

1. Закройте FreeCAD и переместите прежнюю версию за пределы каталога `Mod`.
2. Распакуйте папку `RysunekTechniczny` в `Mod`. Каталог данных покажет `App.getUserAppDataDir()` в консоли Python FreeCAD.
3. Запустите FreeCAD и выберите верстак **Rysunek Techniczny (Технический чертёж)**.

## Первые шаги

1. Откройте модель и выделите готовое тело или Body.
2. Выберите стиль, например **ISO**, и масштаб. **Заполнить** подгоняет чертёж под лист.
3. Нажмите **Создать чертёж** и прочитайте отчёт.
4. Исправьте размеры и основную надпись в TechDraw, затем сохраните PDF, SVG или PNG.

## Перед использованием

- Перед изготовлением детали проверьте виды, размеры и допуски.
- Версия 2.3 проверена в FreeCAD 26.3 под Linux на двадцати девяти эталонных деталях в обеих проекциях. Класс точности резьбы укажите сами. Ошибка в Windows с фланцем и смоделированной резьбой пока не исправлена.
- Исторические листы — современная интерпретация, а не патентные документы.

## Документация

- [Установка и помощь (на английском)](docs/INSTALL.md)
- [Галерея: 20 примеров](docs/GALLERY.md)
- [План улучшения размеров (на польском)](docs/PLAN_WYMIAROWANIA.md)
- [История изменений](CHANGELOG.md)
- [Материалы других авторов](THIRD_PARTY.md)
- [Подробное описание (на польском)](docs/OPIS_SZCZEGOLOWY.md)
- [Сообщить об ошибке](https://github.com/SQ2KRR/RysunekTechniczny/issues)

## Лицензия

Код и документация проекта: [MIT](LICENSE). Библиотеки и материалы других авторов сохраняют свои лицензии.

---

<p align="center"><a href="https://github.com/SQ2KRR">Все проекты</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Правила проектов (на польском)</a></p>
