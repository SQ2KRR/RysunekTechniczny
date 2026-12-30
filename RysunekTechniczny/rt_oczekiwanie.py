"""Jedno miejsce obsługi zdarzeń Qt w trakcie długiej operacji.

TechDraw liczy widoczność krawędzi w osobnych wątkach i oddaje wynik przez pętlę zdarzeń.
Bez jej obsłużenia czekalibyśmy na geometrię, która nigdy nie nadejdzie, dlatego jedno
przeliczenie nie wystarcza. Zdarzenia użytkownika są wyłączone, ale liczniki Qt działają:
panel pyta więc trwa(), zanim zacznie własne obliczenia w środku cudzej transakcji.
"""
import time

_poziom = 0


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
