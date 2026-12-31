"""Okno „Granice liczenia”: suwerenna decyzja użytkownika, kiedy upraszczać i kiedy pytać."""
import FreeCADGui as Gui

from rt_granice import GRANICE, TRYBY_MOLETU, granica, tryb_moletu, ustaw, ustaw_tryb_moletu
from rt_jezyk import tr


def _pole(g):
    from PySide import QtWidgets as Q
    pole = Q.QSpinBox()
    pole.setRange(g.najmniej, g.najwiecej)
    pole.setSingleStep(max(1, g.domyslna // 10))
    pole.setGroupSeparatorShown(True)
    pole.setSuffix(' ' + tr(g.jednostka))
    pole.setValue(granica(g.klucz))
    pole.setToolTip(tr(g.opis))
    return pole


def zmien_granice(rodzic=None):
    """True, gdy użytkownik zapisał nowe wartości."""
    from PySide import QtWidgets as Q
    import rt_studio_ui as S
    okno = Q.QDialog(rodzic or Gui.getMainWindow())
    okno.setWindowTitle(tr('Granice liczenia'))
    okno.setMinimumWidth(560)
    uklad = Q.QVBoxLayout(okno)
    wstep = Q.QLabel(tr('Wartości domyślne pasują do zwykłego komputera. Na szybszym możesz je podnieść. Najedź na pole, aby zobaczyć, co zmienia.'))
    wstep.setWordWrap(True)
    uklad.addWidget(wstep)
    form = Q.QFormLayout()
    form.setHorizontalSpacing(14)
    uklad.addLayout(form)
    molet = S.Segmenty([(k, n) for k, (n, _) in TRYBY_MOLETU.items()], tryb_moletu())
    for k, przycisk in molet.przyciski.items():
        przycisk.setToolTip(tr(TRYBY_MOLETU[k][1]))
    form.addRow(tr('Molet na rysunku'), molet)
    pola = {k: _pole(g) for k, g in GRANICE.items()}
    for k, pole in pola.items():
        wiersz = Q.QHBoxLayout()
        wiersz.setSpacing(10)
        wiersz.addWidget(pole, 1)
        domyslnie = Q.QLabel(tr('domyślnie') + f' {GRANICE[k].domyslna}')
        domyslnie.setToolTip(tr(GRANICE[k].opis))
        domyslnie.setMinimumWidth(130)
        wiersz.addWidget(domyslnie)
        form.addRow(tr(GRANICE[k].nazwa), wiersz)
        form.labelForField(wiersz).setToolTip(tr(GRANICE[k].opis))
    # Przy „Każdy ząbek” i „Zawsze umownie” próg nic nie znaczy.
    def odswiez(*_):
        pola['umownie_od'].setEnabled(molet.wartosc() in ('auto', 'pytaj'))
    molet.zmieniono.connect(odswiez)
    odswiez()

    def domyslne():
        molet.ustaw('auto')
        for k, pole in pola.items():
            pole.setValue(GRANICE[k].domyslna)
    guziki = Q.QHBoxLayout()
    uklad.addLayout(guziki)
    for nazwa, akcja in (('Przywróć domyślne', domyslne), (None, None), ('Anuluj', okno.reject), ('Zapisz', okno.accept)):
        if nazwa is None:
            guziki.addStretch()
            continue
        b = Q.QPushButton(tr(nazwa))
        b.setAutoDefault(nazwa == 'Zapisz')
        b.clicked.connect(akcja)
        guziki.addWidget(b)
    S.ubierz_okno(okno)
    if not okno.exec_():
        return False
    ustaw_tryb_moletu(molet.wartosc())
    for k, pole in pola.items():
        ustaw(k, pole.value())
    return True


class ZmienGranice:
    def GetResources(self):
        return {'CmdType': 'ForEdit', 'MenuText': tr('Granice liczenia'),
                'ToolTip': tr('Kiedy molet ma być umowny, kiedy pytać przed długim liczeniem i do jakiej wielkości modelu dawać kolor i wymiary.')}

    def IsActive(self):
        return True

    def Activated(self):
        zmien_granice()
