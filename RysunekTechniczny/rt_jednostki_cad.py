"""Przełączanie arkusza między milimetrami a calami.

TechDraw przelicza wymiary według układu jednostek dokumentu, więc wymiar calowy nadal
mierzy model. Napisy, które TechDraw traktuje jak zwykły tekst (fazy), przeliczamy sami.
"""
import FreeCAD as App

from rt_jednostki import faza_w_calach, format_calowy
from rt_jezyk import tr

UKLADY = {'mm': 'Standard', 'cal': 'Imperial decimal'}
ZAPIS_MM = 'RTZapisMm'       # napis sprzed zamiany; powrót do milimetrów nie może niczego zaokrąglić


_straznik = None


def uklad_dokumentu(doc):
    return str(doc.UnitSystem) if 'UnitSystem' in doc.PropertiesList else ''


def ustaw_uklad(doc, jednostka):
    if 'UnitSystem' not in doc.PropertiesList:
        if jednostka == 'mm':
            return
        raise ValueError('Cale wymagają FreeCAD z układem jednostek w dokumencie. Zaktualizuj FreeCAD.')
    if jednostka == 'cal' and App.ParamGet('User parameter:BaseApp/Preferences/Units').GetBool('IgnoreProjectSchema', False):
        raise ValueError('W ustawieniach FreeCAD (Jednostki) wyłącz ignorowanie układu jednostek projektu. Inaczej wymiary zostaną w milimetrach.')
    nazwa = next(n for n in doc.getEnumerationsOfProperty('UnitSystem') if n.startswith(UKLADY[jednostka]))
    if uklad_dokumentu(doc) != nazwa:
        doc.UnitSystem = nazwa


def z_arkusza(page):
    from rt_wyglad_cad import profil_arkusza
    profil = profil_arkusza(page)
    return profil.jednostka if profil else 'mm'


def arkusze(doc):
    return [o for o in doc.Objects if o.TypeId == 'TechDraw::DrawPage']


def _zapamietaj(o, tekst):
    if ZAPIS_MM not in o.PropertiesList:
        o.addProperty('App::PropertyString', ZAPIS_MM, 'Rysunek techniczny', tr('Zapis w milimetrach'))
        o.setEditorMode(ZAPIS_MM, 2)
    setattr(o, ZAPIS_MM, tekst)


def _przepisz(o, pole, zamiana, jednostka):
    obecny, zapisany = str(getattr(o, pole)), getattr(o, ZAPIS_MM, '')
    if jednostka == 'mm':
        if zapisany:
            setattr(o, pole, zapisany)
            _zapamietaj(o, '')
        return
    nowy = zamiana(obecny)
    if not zapisany and nowy != obecny:
        _zapamietaj(o, obecny)
        setattr(o, pole, nowy)


def _napisy(page, jednostka):
    for o in page.Views:
        if o.isDerivedFrom('TechDraw::DrawViewDimension'):
            if not o.Arbitrary and str(o.Type) not in ('Angle', 'Angle3Pt'):
                _przepisz(o, 'FormatSpec', format_calowy, jednostka)
        elif o.TypeId == 'TechDraw::DrawViewBalloon':
            _przepisz(o, 'Text', faza_w_calach, jednostka)


def _pasy(page):
    """Napis calowy jest dłuższy; po zamianie wymiary dostają nowe miejsce, jeśli coś zasłoniły."""
    from rt_zmiana_metody_cad import liczba_zaslonietych, popraw_wymiary
    from rt_dodatkowe_cad import otworz
    otworz(page)
    if liczba_zaslonietych(page):
        popraw_wymiary(page)


class PilnujCofania:
    """Cofnięcie przywraca napisy i tabliczkę, ale nie układ jednostek dokumentu. Bez tej poprawki
    arkusz milimetrowy pokazałby wartości w calach."""

    def slotUndoDocument(self, doc):
        strony = arkusze(doc)
        if strony:
            ustaw_uklad(doc, 'cal' if any(z_arkusza(p) == 'cal' for p in strony) else 'mm')

    slotRedoDocument = slotUndoDocument


def pilnuj_cofania():
    global _straznik
    if _straznik is None:
        _straznik = PilnujCofania()
        App.addDocumentObserver(_straznik)


def zmien(page, jednostka, *, poprawiaj=True):
    """Układ jednostek jest wspólny dla dokumentu, dlatego zmieniają się wszystkie jego arkusze."""
    from rt_proces_cad import gotowy
    from rt_zmiana_metody_cad import wymien_tabliczke
    doc = page.Document
    pilnuj_cofania()
    doc.openTransaction(tr('Jednostki rysunku'))
    try:
        ustaw_uklad(doc, jednostka)
        for p in arkusze(doc):
            _napisy(p, jednostka)
            if z_arkusza(p) != jednostka:
                wymien_tabliczke(p, jednostka=jednostka)
        doc.recompute()
        gotowy(page)
        if poprawiaj:
            _pasy(page)
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise


class PracaWMilimetrach:
    """Automatyka czyta napisy TechDraw w milimetrach także wtedy, gdy dokument pokazuje cale."""

    def __init__(self, doc):
        self.doc, self.nazwa = doc, doc.Name if doc is not None else ''
        self.uklad = uklad_dokumentu(doc) if doc is not None else ''

    def __enter__(self):
        if self.uklad:
            ustaw_uklad(self.doc, 'mm')
        return self

    def __exit__(self, *_):
        # Dokument mógł zostać zamknięty w trakcie operacji.
        if not self.uklad or self.nazwa not in App.listDocuments():
            return
        strony = arkusze(self.doc)
        if any(z_arkusza(p) == 'cal' for p in strony):
            ustaw_uklad(self.doc, 'cal')
        elif not strony:
            self.doc.UnitSystem = self.uklad
