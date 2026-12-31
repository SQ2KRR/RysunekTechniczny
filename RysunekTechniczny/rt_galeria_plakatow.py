"""Galeria gotowych stylów plakatu w panelu: najpierw kilka miniatur, reszta po rozwinięciu."""
from pathlib import Path

from PySide import QtCore, QtGui
try:
    from PySide import QtWidgets as Q
except ImportError:
    Q = QtGui

import rt_studio_ui as S
from rt_gotowe_plakaty import GOTOWE
from rt_jezyk import tr
from rt_motywy_plakatu import MOTYWY, WLASNY

NA_WIERZCHU = 6
MINIATURY = Path(__file__).with_name('zasoby_epoki') / 'miniatury_plakatu'
DAWNE = (('sepia', 'Sepia', '#e9d8b4', '#3a2210'), ('blueprint', 'Atrament niebieski', '#e9d8b4', '#1d3a8c'),
         ('grafit', 'Grafit', '#efe6cf', '#2a2a2a'))


class Galeria(Q.QWidget):
    wybrano = QtCore.Signal(str)

    def __init__(self, rozwinieta=False):
        super().__init__()
        uklad = Q.QVBoxLayout(self)
        uklad.setContentsMargins(0, 0, 0, 0)
        uklad.setSpacing(6)
        self.siatka = S.SiatkaKafli([self._kafel(g) for g in GOTOWE.values()])
        self.siatka.wybrano.connect(self.wybrano)
        uklad.addWidget(self.siatka)
        self.wiecej = Q.QToolButton()
        self.wiecej.setCheckable(True)
        self.wiecej.setSizePolicy(Q.QSizePolicy.Expanding, Q.QSizePolicy.Fixed)
        self.wiecej.setToolTip(tr('Gotowy styl ustawia papier, barwy, cieniowanie, tło, ramę i krój napisów. Każde ustawienie możesz potem zmienić niżej.'))
        self.wiecej.toggled.connect(self.rozwin)
        uklad.addWidget(self.wiecej)
        self.wiecej.setChecked(rozwinieta)
        self.rozwin(rozwinieta)

    @staticmethod
    def _kafel(g):
        plik = MINIATURY / (g.klucz + '.jpg')
        kafel = S.Kafel(g.klucz, g.nazwa, '', QtGui.QPixmap(str(plik)) if plik.is_file() else None, (108, 76))
        kafel.setToolTip(tr(g.opis))
        return kafel

    def rozwin(self, wszystkie):
        for i, k in enumerate(self.siatka.kafle):
            k.setVisible(wszystkie or i < NA_WIERZCHU or k.isChecked())
        self.wiecej.setText(tr('Pokaż mniej stylów' if wszystkie else 'Pokaż wszystkie style plakatu'))

    def zaznacz(self, klucz):
        # Grupa jednokrotnego wyboru nie pozwala odznaczyć ostatniego kafla, a własne ustawienia nie mają żadnego.
        self.siatka.grupa.setExclusive(False)
        self.siatka.ustaw(klucz)
        self.siatka.grupa.setExclusive(True)
        self.rozwin(self.wiecej.isChecked())


def lista_papierow():
    """Lista papierów z próbką tła i napisu."""
    lista = Q.QComboBox()
    lista.setIconSize(QtCore.QSize(34, 18))
    for klucz, nazwa, tlo, tusz in (*DAWNE, *((k, m.nazwa, m.tlo, m.tusz) for k, m in MOTYWY.items())):
        lista.addItem(QtGui.QIcon(_probka(tlo, tusz)), tr(nazwa), klucz)
    lista.addItem(tr('Własne barwy'), WLASNY)
    return lista


def _probka(tlo, tusz):
    obraz = QtGui.QPixmap(68, 36)
    obraz.fill(QtGui.QColor(tlo))
    p = QtGui.QPainter(obraz)
    p.setPen(QtGui.QPen(QtGui.QColor(tusz), 4))
    p.drawLine(12, 13, 56, 13)
    p.drawLine(12, 24, 42, 24)
    p.end()
    return obraz
