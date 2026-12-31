"""Jedno miejsce obsługi zdarzeń Qt w trakcie długiej operacji.

TechDraw liczy widoczność krawędzi w osobnych wątkach i oddaje wynik przez pętlę zdarzeń.
Bez jej obsłużenia czekalibyśmy na geometrię, która nigdy nie nadejdzie, dlatego jedno
przeliczenie nie wystarcza. Zdarzenia użytkownika są wyłączone, ale liczniki Qt działają:
panel pyta więc trwa(), zanim zacznie własne obliczenia w środku cudzej transakcji.
"""
import time
from contextlib import contextmanager

_poziom = 0


SCIANY_NA_PODSTAWOWY_CZAS = 300


def czas_na_rzuty(widoki, limit):
    """Najdłuższe oczekiwanie na rzuty. Radełkowany zespół TechDraw liczy wielokrotnie dłużej niż prostą część."""
    sciany = max((sum(len(o.Shape.Faces) for o in getattr(v, 'Source', None) or () if hasattr(o, 'Shape'))
                  for v in widoki), default=0)
    return limit * max(1., sciany / SCIANY_NA_PODSTAWOWY_CZAS)


GRANICA_POL = 500    # do tylu ścian wypełnienia rzutów powstają od ręki


@contextmanager
def bez_pol_kreskowania(wlacz):
    """Na czas pracy TechDraw nie szuka zamkniętych pól między krawędziami.

    Służą do kreskowania i wypełnień, których rysunek złożeniowy nie używa, a przy tysiącach
    krawędzi ich szukanie trwa dłużej niż same rzuty. Ustawienie użytkownika wraca zawsze.
    """
    if not wlacz:
        yield
        return
    import FreeCAD as App
    grupa = App.ParamGet('User parameter:BaseApp/Preferences/Mod/TechDraw/General')
    poprzednie = grupa.GetBool('HandleFaces', True)
    grupa.SetBool('HandleFaces', False)
    try:
        yield
    finally:
        grupa.SetBool('HandleFaces', poprzednie)


def trwa():
    return _poziom > 0


def obsluz_zdarzenia(przerwa=0.):
    """Przetwórz zdarzenia bez myszy i klawiatury, a potem odczekaj chwilę."""
    global _poziom
    from PySide import QtCore
    _poziom += 1
    try:
        QtCore.QCoreApplication.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents)
    finally:
        _poziom -= 1
    if przerwa:
        time.sleep(przerwa)
