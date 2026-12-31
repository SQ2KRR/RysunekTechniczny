"""Rysuje miniatury gotowych stylów plakatu z prawdziwego modelu. Uruchamiany po zmianie stylu.

    CEL=/katalog/na/podglady freecad narzedzia/miniatury_plakatu.py

Bez zmiennej CEL trafiają do zasobów dodatku. Potrzebny jest zainstalowany dodatek i okno FreeCAD,
bo kroje pisma daje dopiero Qt.
"""
import os
from math import cos, radians, sin
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide import QtCore, QtGui, QtSvg

SZEROKOSC = 432     # cztery razy więcej niż kafel w panelu, więc ostro także na ekranach o dużej gęstości
ZASOBY = Path(__file__).resolve().parents[1] / 'RysunekTechniczny' / 'zasoby_epoki' / 'miniatury_plakatu'
DANE = {'Nazwa': 'Sprzęgło', 'Material': 'Stal C45', 'Autor': 'S. Nowak', 'Data': '2026-12-31'}


def kolnierz():
    k = Part.makeCylinder(50, 12).fuse(Part.makeCylinder(28, 48)).removeSplitter()
    k = k.cut(Part.makeCylinder(17, 60)).cut(Part.makeCylinder(22, 10, App.Vector(0, 0, 38)))
    for kat in range(0, 360, 60):
        k = k.cut(Part.makeCylinder(4.5, 20, App.Vector(39 * cos(radians(kat)), 39 * sin(radians(kat)), -1)))
    return k


def walek():
    w = Part.makeCylinder(16.9, 70, App.Vector(0, 0, -14)).fuse(Part.makeCylinder(12, 24, App.Vector(0, 0, 56)))
    return w.makeChamfer(1.5, [e for e in w.Edges if abs(e.BoundBox.ZMin - 80) < .01])


def model(doc):
    obiekty = []
    for nazwa, ksztalt, barwa in (('Kołnierz', kolnierz(), (.15, .45, .75)), ('Wałek', walek(), (.9, .65, .2))):
        o = doc.addObject('Part::Feature', 'Czesc')
        o.Label, o.Shape, o.ViewObject.ShapeColor = nazwa, ksztalt, barwa
        obiekty.append(o)
    doc.recompute()
    return obiekty


def obraz(svg):
    r = QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode('utf-8')))
    rozmiar = r.defaultSize()
    wynik = QtGui.QImage(2 * SZEROKOSC, round(2 * SZEROKOSC * rozmiar.height() / rozmiar.width()), QtGui.QImage.Format_RGB32)
    wynik.fill(QtGui.QColor('white'))
    p = QtGui.QPainter(wynik)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    r.render(p)
    p.end()
    return wynik.scaledToWidth(SZEROKOSC, QtCore.Qt.SmoothTransformation)


def narysuj():
    from rt_gotowe_plakaty import GOTOWE, stylizacja
    from rt_plansza_cad import podglad_epoki
    from rt_plansza_epoki import Opcje
    cel = Path(os.environ.get('CEL') or ZASOBY)
    cel.mkdir(parents=True, exist_ok=True)
    doc = App.newDocument('Miniatury')
    obiekty = model(doc)
    for g in GOTOWE.values():
        opcje = Opcje(format='A3', pion=False, kolor_modelu=g.model, paleta=g.papier, kompozycja_plakatu=g.kompozycja, stylizacja=stylizacja(g, {}))
        wynik = podglad_epoki(obiekty, (0, -1, 0), (1, 0, 0), 'plakat', dict(gora=True, lewy=True, izometria=True), DANE, opcje)
        obraz(wynik.svg).save(str(cel / f'{g.klucz}.jpg'), 'JPG', 90)
    App.closeDocument(doc.Name)


def uruchom():
    try:
        Gui.activateWorkbench('RysunekTechnicznyWorkbench')
        narysuj()
    finally:
        Gui.getMainWindow().close()


QtCore.QTimer.singleShot(3000, uruchom)
