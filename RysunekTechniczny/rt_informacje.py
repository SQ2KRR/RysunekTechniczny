"""Informacje o wydaniu i lokalna diagnostyka bez danych dokumentu."""
from pathlib import Path
import platform
from rt_zgodnosc import WERSJA
from rt_jezyk import tr, jezyk_sesji

NAZWA = 'Rysunek Techniczny'
AUTOR = 'SQ2KRR'
KATALOG = Path(__file__).resolve().parent


OPIS = {
    'pl': ('Wydanie', 'Autor',
           'Tworzy rysunki techniczne z modeli 3D w programie FreeCAD. '
           'Rozmieszcza rzuty, proponuje przekroje, dodaje wymiary i rozpoznaje cechy bryły '
           '(otwory, gwinty, moletowanie, wielowypusty) z odnośnikami na arkuszu.\n\n'
           'Przed wykonaniem części sprawdź wymiary, położenie otworów, tolerancje i opisy.'),
    'en': ('Release', 'Author',
           'Creates technical drawings from 3D models in FreeCAD. '
           'Places views, suggests sections, adds dimensions and recognises features '
           '(holes, threads, knurling, splines) for callouts.\n\n'
           'Check dimensions, positions, tolerances and notes before manufacturing.'),
    'ru': ('Выпуск', 'Автор',
           'Создаёт технические чертежи из 3D-моделей во FreeCAD. '
           'Размещает виды, предлагает разрезы, ставит размеры и распознаёт элементы '
           '(отверстия, резьбы, накатку, шлицы) с выносками на листе.\n\n'
           'Перед изготовлением детали проверьте размеры, положение отверстий, допуски и описания.'),
}


def tresc(kod='pl'):
    wydanie, autor, opis = OPIS[kod]
    return f'{NAZWA} {WERSJA}  •  {wydanie}\n{autor}: {AUTOR}  •  2026  •  MIT\n\n{opis}'


def srodowisko():
    import FreeCAD as App
    from PySide import QtCore
    wersja = '.'.join(map(str, App.Version()[:3]))
    return (f'{NAZWA} {WERSJA} ({jezyk_sesji()})\n'
            f'FreeCAD {wersja}  •  Qt {QtCore.qVersion()}  •  Python {platform.python_version()}\n'
            f'{platform.system()} {platform.release()}  •  {platform.machine()}')


def pokaz(rodzic=None):
    from PySide import QtCore, QtGui, QtWidgets as Q
    okno = Q.QDialog(rodzic)
    okno.setObjectName('RTInformacje')
    okno.setWindowTitle(tr('O programie Rysunek Techniczny'))
    okno.setWindowIcon(QtGui.QIcon(str(KATALOG / 'ikona.svg')))
    uklad = Q.QVBoxLayout(okno)
    uklad.setContentsMargins(18, 16, 18, 14)
    uklad.setSpacing(12)
    naglowek = Q.QHBoxLayout()
    znak = Q.QLabel()
    znak.setPixmap(okno.windowIcon().pixmap(44, 44))
    naglowek.addWidget(znak)
    tytul, autor, opis = tresc(jezyk_sesji()).split('\n', 2)
    podpis = Q.QLabel(tr(f'<b>{tytul}</b><br>{autor}'))
    naglowek.addWidget(podpis, 1)
    uklad.addLayout(naglowek)
    tekst = Q.QLabel(opis.strip())
    tekst.setWordWrap(True)
    uklad.addWidget(tekst)
    dane = srodowisko()
    opis_wersji = Q.QLabel(dane)
    opis_wersji.setTextFormat(QtCore.Qt.PlainText)
    opis_wersji.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
    uklad.addWidget(opis_wersji)
    przyciski = Q.QHBoxLayout()
    uklad.addLayout(przyciski)

    def czytaj(plik, nazwa):
        widok = Q.QDialog(okno)
        widok.setWindowTitle(nazwa)
        pion = Q.QVBoxLayout(widok)
        pole = Q.QTextBrowser()
        pole.setOpenLinks(False)
        pole.setOpenExternalLinks(False)
        try:
            dane_pliku = (KATALOG / plik).read_text(encoding='utf-8')
        except OSError as blad:
            Q.QMessageBox.warning(okno, tr(nazwa), tr(str(blad)))
            return
        if hasattr(pole, 'setMarkdown'):
            pole.setMarkdown(dane_pliku)
        else:
            pole.setPlainText(dane_pliku)
        pion.addWidget(pole)
        zamknij = Q.QPushButton(tr('Zamknij'))
        zamknij.clicked.connect(widok.accept)
        pion.addWidget(zamknij)
        widok.resize(660, 490)
        widok.exec_()

    for plik, nazwa in [('README.md', tr('Instrukcja')), ('LICENCJE.md', tr('Licencje'))]:
        przycisk = Q.QPushButton(nazwa)
        przycisk.clicked.connect(lambda _=False, p=plik, n=nazwa: czytaj(p, n))
        przyciski.addWidget(przycisk)
    kopiuj = Q.QPushButton(tr('Kopiuj wersje'))
    kopiuj.setObjectName('RTKopiujWersje')
    kopiuj.setToolTip(tr('Kopiuje wersje programów i systemu bez nazw modeli ani ścieżek.'))

    def skopiuj():
        Q.QApplication.clipboard().setText(dane)
        kopiuj.setText(tr('Skopiowano'))

    kopiuj.clicked.connect(skopiuj)
    przyciski.addWidget(kopiuj)
    przyciski.addStretch()
    zamknij = Q.QPushButton(tr('Zamknij'))
    zamknij.setDefault(True)
    zamknij.clicked.connect(okno.accept)
    przyciski.addWidget(zamknij)
    okno.setMinimumWidth(490)
    tekst.setMinimumHeight(tekst.heightForWidth(442) + tekst.fontMetrics().height())
    okno.adjustSize()
    okno.exec_()


class PolecenieInformacji:
    def GetResources(self):
        return {'CmdType': 'ForEdit', 'MenuText': tr('O programie'), 'ToolTip': tr('Rysunek Techniczny — wersja i autor / version and author')}

    def IsActive(self):
        return True

    def Activated(self):
        import FreeCADGui as Gui
        pokaz(Gui.getMainWindow())
