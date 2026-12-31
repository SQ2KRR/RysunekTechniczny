"""Autotest: rysuje części wzorcowe tak, jak zrobiłby to przycisk „Opracuj rysunek”, i ocenia wynik.

Test działa na ustawieniach fabrycznych, żeby raport Stefana i raport z innego kraju
dało się porównać. Własne ustawienia i numeracja rysunków wracają po zakończeniu.
"""
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import tempfile

import FreeCAD as App
import FreeCADGui as Gui

from rt_autotest import Rysunek, Rzut, Wymiar, ocen, raport
from rt_jezyk import tr
from rt_oczekiwanie import obsluz_zdarzenia

PROSTO = 1e-3   # mm papieru


def _kanon(os, zakres):
    """Ten sam odcinek mierzony od lewej i od prawej ma mieć ten sam zapis."""
    znak = next((1 if a > 0 else -1 for a in os if abs(a) > 1e-6), 1)
    return tuple(round(a * znak, 4) + 0. for a in os), tuple(sorted(z * znak for z in zakres))


def czytaj_wymiar(d, widok, uklad):
    podstawa = dict(nazwa=d.Label, widok=widok.Name, wartosc=float(d.getRawValue()), napis=napis(d),
                    pismo=float(d.ViewObject.Fontsize))
    if not d.Type.startswith('Distance'):
        return Wymiar(**podstawa)
    # Punkty podaje sam TechDraw, w mm papieru z osią Y w dół; nie pytamy o nie naszego planu wymiarów.
    a, b = ((float(p.x), -float(p.y)) for p in d.getLinearPoints()[:2])
    poziom = d.Type == 'DistanceX' or (d.Type == 'Distance' and abs(a[1] - b[1]) < PROSTO)
    if d.Type == 'Distance' and not poziom and abs(a[0] - b[0]) > PROSTO:
        return Wymiar(**podstawa)
    nr = 0 if poziom else 1
    papier = tuple(sorted((a[nr], b[nr])))
    os = uklad.x if poziom else uklad.y
    srodek = sum(p * q for p, q in zip(uklad.c, os)) - uklad.korekta()[nr]
    os, zakres = _kanon(os, tuple(srodek + p / uklad.s for p in papier))
    return Wymiar(**podstawa, kierunek='poziom' if poziom else 'pion', os=os, zakres=zakres,
                  zakres_papieru=papier, linia=float(d.Y if poziom else d.X))


def napis(d):
    """getText dopisuje jednostkę i zera, których na arkuszu nie ma; liczy się zapis z formatu."""
    from rt_warsztat import napis_z_formatu
    if d.Arbitrary:
        return str(d.FormatSpec).replace('.', ',')
    stopnie = '°' if str(d.Type).startswith('Angle') else ''   # znak stopnia dopisuje sam TechDraw
    return napis_z_formatu(str(d.FormatSpec), abs(float(d.getRawValue()))).replace('.', ',') + stopnie


def czytaj_rzut(v):
    from rt_izometria import pomocnicza
    from rt_wymiary import krawedzie_modelu, obwiednia_z_geometrii
    a, b, c, d = obwiednia_z_geometrii(v, sama_bryla=True)
    typ = str(getattr(v, 'Type', ''))
    if pomocnicza(v):
        typ = 'Pomocniczy'
    elif v.isDerivedFrom('TechDraw::DrawViewSection'):
        typ = 'Przekroj'
    # Suma długości zamiast spisu krawędzi: ta sama linia bywa w jednym rzucie podzielona na dwie.
    podpis = (round(b - a), round(d - c), round(sum(e.Length for e in krawedzie_modelu(v))))
    osie = len(getattr(v, 'RTOsie', ())) + len(getattr(v, 'CenterLines', ()))
    prosty = typ == 'Pomocniczy' or max(abs(a) for a in v.Direction) > 1 - 1e-6
    return Rzut(v.Label, typ, float(v.X), float(v.Y), (b - a, d - c), podpis, osie, prosty)


def czytaj_rysunek(page):
    from rt_audyt_ukladu import nazwa_obszaru
    from rt_audyt_ukladu_cad import diagnostyka
    from rt_objasnienia_cad import Uklad
    from rt_odbior_wykonawczy import istotna_kolizja
    from rt_rzutowanie import z_arkusza
    from rt_warsztat import widoki_strony, wymiary_widoku
    from rt_wyglad_cad import profil_arkusza
    widoki = widoki_strony(page)
    wymiary = [czytaj_wymiar(d, v, u) for v, u in ((v, Uklad(v)) for v in widoki) for d in wymiary_widoku(v)]
    nazwy = {o.Name: napis(o) if o.isDerivedFrom('TechDraw::DrawViewDimension') else o.Label for o in page.Document.Objects}
    kolizje = [(k, nazwy.get(a, a), nazwy.get(b, tr(nazwa_obszaru(b)))) for k, a, b in diagnostyka(page)['kolizje'] if istotna_kolizja(k, b)]
    zasloniete = [f'{a} / {b}' for k, a, b in kolizje if b != tr('ramka')]
    opisy = [' '.join(o.Text) if isinstance(o.Text, (list, tuple)) else o.Text for o in page.Views if 'Text' in o.PropertiesList]
    grubosci = [v.ViewObject for v in widoki if v.ViewObject is not None]
    cienkie = [float(d.ViewObject.LineWidth) for v in widoki for d in wymiary_widoku(v)]
    profil = profil_arkusza(page)
    metoda = z_arkusza(page)
    return Rysunek(metoda, profil.metoda if profil else 'E', float(page.Scale),
                   tuple(czytaj_rzut(v) for v in widoki), tuple(wymiary), tuple(opisy),
                   tuple(dict.fromkeys(zasloniete)), tuple(dict.fromkeys(a for _, a, b in kolizje if b == tr('ramka'))),
                   min((float(g.LineWidth) for g in grubosci), default=.5), max(cienkie, default=.25))


# ---------------------------------------------------------------- przebieg

@contextmanager
def ustawienia_fabryczne():
    """Czyste ustawienia na czas testu; własne wracają także po błędzie."""
    from rt_polecenia import USTAWIENIA
    pref = App.ParamGet(USTAWIENIA)
    with tempfile.TemporaryDirectory() as katalog:
        kopia = str(Path(katalog) / 'ustawienia.xml')
        pref.Export(kopia)
        try:
            pref.Clear()
            yield pref
        finally:
            pref.Clear()
            pref.Import(kopia)


def nowy_panel(metoda):
    """Osobny panel: test nie rusza stylu, danych tabliczki ani wyboru w panelu użytkownika."""
    from rt_panel import Panel
    from rt_polecenia import USTAWIENIA
    # Oczekiwane wymiary są w milimetrach; w kraju calowym panel wybrałby cale.
    App.ParamGet(USTAWIENIA).SetString('Jednostka', 'mm')
    panel = Panel()
    panel.hide()
    panel.wybierz_styl('iso')
    panel.metoda.setCurrentIndex(panel.metoda.findData(metoda))
    return panel


def rysuj(panel, wzorzec):
    """Nowy dokument z częścią i jej rysunkiem. Zwraca dokument; rysunek może nie powstać."""
    doc = App.newDocument('Wzorzec_' + wzorzec.klucz)
    czesc = wzorzec.buduj(doc, wzorzec.nazwa)
    doc.recompute()
    if not czesc.Shape.isValid():
        raise RuntimeError('Część wzorcowa jest niepoprawną bryłą.')
    App.setActiveDocument(doc.Name)
    obsluz_zdarzenia()
    Gui.Selection.clearSelection()
    panel.analiza_modelu(tryb='auto', zrodla=[czesc])
    return doc


def pierwszy_arkusz(doc, panel):
    from rt_dodatkowe_cad import czekaj_na_arkusz
    page = next((o for o in doc.Objects if o.TypeId == 'TechDraw::DrawPage'), None)
    if page is None:
        raise RuntimeError(panel.status.text() if hasattr(panel.status, 'text') else 'Zobacz widok raportu.')
    czekaj_na_arkusz(next(o for o in page.Views if o.TypeId == 'TechDraw::DrawProjGroup').Anchor)
    return page


def zapisz(doc, page, katalog):
    import TechDrawGui
    nazwa = doc.Name
    TechDrawGui.exportPageAsPdf(page, str(katalog / f'{nazwa}.pdf'))
    doc.saveAs(str(katalog / f'{nazwa}.FCStd'))


def sprawdz_czesc(panel, wzorzec, katalog):
    """Wpisy oceny albo tekst błędu, gdy rysunek nie powstał."""
    przed = set(App.listDocuments())
    try:
        doc = rysuj(panel, wzorzec)
        page = pierwszy_arkusz(doc, panel)
        zapisz(doc, page, katalog)
        return ocen(czytaj_rysunek(page), wzorzec.wymiary, wzorzec.obrotowa, wzorzec.przekroje)
    except Exception as e:  # Jedna zepsuta część nie może zabrać wyniku pozostałych.
        return f'{type(e).__name__}: {e}'
    finally:
        for nazwa in set(App.listDocuments()) - przed:
            App.closeDocument(nazwa)
        obsluz_zdarzenia()


def katalog_wynikow(metoda):
    czas = datetime.now().strftime('%Y-%m-%d_%H-%M')
    katalog = Path(App.getUserAppDataDir()) / 'RysunekTechniczny' / 'autotest' / f'{czas}_{metoda}'
    katalog.mkdir(parents=True, exist_ok=True)
    return katalog


def uruchom(metoda='E', postep=lambda nr, ile, nazwa: True, wzorce=None):
    """(raport, katalog, wyniki). Funkcja postep zwraca False, żeby przerwać między częściami."""
    from rt_rzutowanie import NAZWY
    from rt_wzorce_cad import WZORCE
    from rt_zgodnosc import opis_srodowiska
    wzorce = wzorce or WZORCE
    katalog, wyniki = katalog_wynikow(metoda), []
    with ustawienia_fabryczne():
        panel = nowy_panel(metoda)
        try:
            for nr, w in enumerate(wzorce):
                if not postep(nr, len(wzorce), w.nazwa):
                    break
                wyniki.append((w.nazwa, sprawdz_czesc(panel, w, katalog)))
        finally:
            panel.odlacz()
            panel.deleteLater()
    tekst = raport(wyniki, ' · '.join((tr('Autotest wymiarowania'), opis_srodowiska(App.Version()), tr(NAZWY[metoda]))), tr)
    (katalog / 'raport.txt').write_text(tekst, encoding='utf-8')
    return tekst, katalog, wyniki


# ---------------------------------------------------------------- okno

def pokaz_raport(tekst, katalog):
    from PySide import QtCore, QtGui, QtWidgets as Q
    okno = Q.QDialog(Gui.getMainWindow())
    okno.setWindowTitle(tr('Autotest wymiarowania'))
    okno.resize(860, 620)
    uklad = Q.QVBoxLayout(okno)
    pole = Q.QPlainTextEdit(tekst)
    pole.setReadOnly(True)
    uklad.addWidget(pole)
    przyciski = Q.QDialogButtonBox(Q.QDialogButtonBox.Close)
    kopiuj = przyciski.addButton(tr('Kopiuj raport'), Q.QDialogButtonBox.ActionRole)
    kopiuj.setToolTip(tr('Skopiuj raport, żeby wkleić go w wiadomości lub zgłoszeniu.'))
    kopiuj.clicked.connect(lambda: Q.QApplication.clipboard().setText(pole.toPlainText()))
    folder = przyciski.addButton(tr('Otwórz folder z rysunkami'), Q.QDialogButtonBox.ActionRole)
    folder.setToolTip(tr('Pliki PDF i FCStd części wzorcowych z tego testu.'))
    folder.clicked.connect(lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(katalog))))
    przyciski.rejected.connect(okno.reject)
    uklad.addWidget(przyciski)
    okno.exec_()


def odswiez_panel():
    """Otwarty panel mógł w trakcie testu odczytać numer rysunku z ustawień fabrycznych."""
    import rt_panel
    if rt_panel._panel is not None:
        rt_panel._panel.odswiez_numer(wymus=True)


def wybierz_zestaw():
    """Zestaw części albo None, gdy użytkownik zrezygnował."""
    from PySide import QtWidgets as Q
    from rt_wzorce_cad import WZORCE
    from rt_wzorce_trudne_cad import WZORCE_TRUDNE
    from rt_wzorce_warsztatowe_cad import WZORCE_WARSZTATOWE
    pytanie = Q.QMessageBox(Gui.getMainWindow())
    pytanie.setWindowTitle(tr('Autotest wymiarowania'))
    pytanie.setText(tr('Które części sprawdzić?'))
    pytanie.setInformativeText(tr('Podstawowe: płyty, wałki, piasta, kołnierz. Trudniejsze: podcięcia, otwory stopniowane, fasolki, oprawa łożyska, stożek. '
                                   'Warsztatowe: dźwignia, koło pasowe, obudowa, jaskółczy ogon, dwa wpusty, żebro, nakrętka z gwintem.'))
    zestawy = {}
    wszystkie = (*WZORCE, *WZORCE_TRUDNE, *WZORCE_WARSZTATOWE)
    for nazwa, zestaw in (('Podstawowe', WZORCE), ('Trudniejsze', WZORCE_TRUDNE), ('Warsztatowe', WZORCE_WARSZTATOWE), ('Wszystkie', wszystkie)):
        zestawy[pytanie.addButton(tr(nazwa) + f' ({len(zestaw)})', Q.QMessageBox.AcceptRole)] = zestaw
    pytanie.addButton(tr('Anuluj'), Q.QMessageBox.RejectRole)
    pytanie.exec_()
    return next((z for b, z in zestawy.items() if b is pytanie.clickedButton()), None)


class Autotest:
    def GetResources(self):
        return {'CmdType': 'ForEdit', 'MenuText': tr('Autotest na częściach wzorcowych'),
                'ToolTip': tr('Rysuje części o znanych wymiarach i sprawdza, czy rysunki są kompletne i zgodne z normami. '
                              'Trwa kilka minut. Nie zmienia Twoich dokumentów, ustawień ani numeracji.')}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtCore, QtWidgets as Q
        from rt_polecenia import USTAWIENIA
        from rt_wymiary import komunikat
        wzorce = wybierz_zestaw()
        if wzorce is None:
            return
        okno = Q.QProgressDialog(tr('Autotest wymiarowania'), tr('Przerwij'), 0, 1, Gui.getMainWindow())
        okno.setWindowModality(QtCore.Qt.ApplicationModal)
        okno.setMinimumDuration(0)

        def postep(nr, ile, nazwa):
            okno.setMaximum(ile)
            okno.setValue(nr)
            okno.setLabelText(tr(nazwa))
            obsluz_zdarzenia()
            return not okno.wasCanceled()
        try:
            metoda = App.ParamGet(USTAWIENIA).GetString('MetodaRzutowania', 'E')
            tekst, katalog, _ = uruchom(metoda, postep, wzorce)
        except Exception as e:
            komunikat('Autotest na częściach wzorcowych', e)
            return
        finally:
            okno.close()
            odswiez_panel()
        pokaz_raport(tekst, katalog)
