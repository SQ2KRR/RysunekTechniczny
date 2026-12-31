"""Przełączanie arkusza między milimetrami a calami.

TechDraw przelicza wymiary według układu jednostek dokumentu, więc wymiar calowy nadal
mierzy model. Napisy, które TechDraw traktuje jak zwykły tekst (fazy), przeliczamy sami.
"""
import FreeCAD as App

from rt_jednostki import format_calowy, napis_w_calach
from rt_jezyk import katalog, tr
from rt_zapis_asme import MOLET, podpis_przekroju, zapisz

UKLADY = {'mm': ('Internal', 0), 'cal': ('ImperialDecimal', 3)}   # identyfikator w FreeCAD i jego stałe miejsce na liście
ZAPIS_MM = 'RTZapisMm'       # napis sprzed zamiany; powrót do milimetrów nie może niczego zaokrąglić
ZAPIS_PO = 'RTZapisPo'       # napis po zamianie; inny obecny znaczy, że użytkownik wpisał swój
PISMO_ISO = 'RTPismoIso'
PISMO_ASME = {'cal': 'Rysunek ASME Inch', 'mm': 'Rysunek ASME Metric'}


_straznik = None


def uklad_dokumentu(doc):
    return str(doc.UnitSystem) if 'UnitSystem' in doc.PropertiesList else ''


def nazwa_ukladu(doc, jednostka):
    """Dokument ma na liście nazwy w języku FreeCAD, na przykład „Dziesiętny brytyjski” zamiast „Imperial decimal”.
    Kolejność jest za to wszędzie ta sama co kolejność identyfikatorów, więc szukamy po niej, a nie po tekście."""
    klucz, miejsce = UKLADY[jednostka]
    klucze = list(App.Units.listSchemas()) if hasattr(App.Units, 'listSchemas') else []
    return doc.getEnumerationsOfProperty('UnitSystem')[klucze.index(klucz) if klucz in klucze else miejsce]


def ustaw_uklad(doc, jednostka):
    if 'UnitSystem' not in doc.PropertiesList:
        if jednostka == 'mm':
            return
        raise ValueError('Cale wymagają FreeCAD z układem jednostek w dokumencie. Zaktualizuj FreeCAD.')
    if jednostka == 'cal' and App.ParamGet('User parameter:BaseApp/Preferences/Units').GetBool('IgnoreProjectSchema', False):
        raise ValueError('W ustawieniach FreeCAD (Jednostki) wyłącz ignorowanie układu jednostek projektu. Inaczej wymiary zostaną w milimetrach.')
    nazwa = nazwa_ukladu(doc, jednostka)
    if uklad_dokumentu(doc) != nazwa:
        doc.UnitSystem = nazwa


def z_arkusza(page):
    from rt_wyglad_cad import profil_arkusza
    profil = profil_arkusza(page)
    return profil.jednostka if profil else 'mm'


def arkusze(doc):
    return [o for o in doc.Objects if o.TypeId == 'TechDraw::DrawPage']


def norma_arkusza(page):
    from rt_wyglad_cad import profil_arkusza
    profil = profil_arkusza(page)
    return profil.norma if profil else 'iso'


def _ukryta(o, nazwa, wartosc, opis):
    if nazwa not in o.PropertiesList:
        o.addProperty('App::PropertyString', nazwa, 'Rysunek techniczny', tr(opis))
        o.setEditorMode(nazwa, 2)
    setattr(o, nazwa, wartosc)


def _przepisz(o, pole, zamiana):
    """Nowy napis liczymy zawsze z pierwotnego, w milimetrach i według ISO. Tekst poprawiony ręcznie zostaje."""
    obecny, pierwotny = str(getattr(o, pole)), getattr(o, ZAPIS_MM, '')
    if pierwotny and getattr(o, ZAPIS_PO, obecny) != obecny:
        return
    pierwotny = pierwotny or obecny
    nowy = zamiana(pierwotny)
    if nowy != obecny:
        setattr(o, pole, nowy)
    if nowy != pierwotny or ZAPIS_MM in o.PropertiesList:
        zmieniony = nowy != pierwotny
        _ukryta(o, ZAPIS_MM, pierwotny if zmieniony else '', 'Zapis w milimetrach')
        _ukryta(o, ZAPIS_PO, nowy if zmieniony else '', 'Zapis po zamianie jednostek lub normy')


def zamiana(jednostka, norma):
    """Funkcja napis → napis dla wymiarów i odnośników."""
    cale = jednostka == 'cal'
    if norma == 'asme':
        slowa = [k[', gł.'] for k in map(katalog, ('en', 'ru')) if ', gł.' in k]
        molet = [(k.get(pl, pl), us) for k in ({}, katalog('en'), katalog('ru')) for pl, us in MOLET.items()]
        return lambda t: zapisz(t, cale=cale, slowa_glebokosci=slowa, nazwy_moletu=molet)
    return (lambda t: napis_w_calach(format_calowy(t))) if cale else str


def _styl_napisu(o, norma, jednostka, profil):
    """ASME: napisy poziome, wpisane w linię wymiarową, krojem bez zera przed kropką."""
    from rt_zgodnosc import ustaw_enum
    vo = o.ViewObject
    if vo is None:
        return
    if o.isDerivedFrom('TechDraw::DrawViewDimension') and 'StandardAndStyle' in vo.PropertiesList:
        styl = 'ISO Oriented' if norma == 'iso' else 'ASME Referencing' if str(o.Type) in ('Diameter', 'Radius') else 'ASME Inlined'
        if str(vo.StandardAndStyle) != styl:
            ustaw_enum(vo, 'StandardAndStyle', styl)
    if 'Font' not in vo.PropertiesList:
        return
    if norma == 'asme':
        if str(vo.Font) not in PISMO_ASME.values():
            _ukryta(o, PISMO_ISO, str(vo.Font), 'Pismo przed zmianą normy')
        vo.Font = PISMO_ASME[jednostka]
    elif str(vo.Font) in PISMO_ASME.values():
        vo.Font = getattr(o, PISMO_ISO, '') or (profil.pismo if profil else 'osifont')


def _napisy(page, jednostka, norma):
    from rt_wyglad_cad import profil_arkusza
    zmien_napis, zmien_kat, profil = zamiana(jednostka, norma), zamiana('mm', norma), profil_arkusza(page)
    for o in page.Views:
        if o.isDerivedFrom('TechDraw::DrawViewDimension'):
            if o.Arbitrary and not getattr(o, 'RTGwint', ''):
                continue    # własny tekst użytkownika
            _przepisz(o, 'FormatSpec', zmien_kat if str(o.Type) in ('Angle', 'Angle3Pt') else zmien_napis)
        elif o.TypeId == 'TechDraw::DrawViewBalloon':
            _przepisz(o, 'Text', zmien_napis)
        elif o.isDerivedFrom('TechDraw::DrawViewSection'):
            _przepisz(o, 'Label', podpis_przekroju if norma == 'asme' else str)
            continue
        else:
            continue
        _styl_napisu(o, norma, jednostka, profil)


def _pasy(page, zawsze):
    """Napis calowy jest dłuższy, a amerykański stoi poziomo, więc wymiary dostają nowe miejsce."""
    from rt_zmiana_metody_cad import liczba_zaslonietych, popraw_wymiary
    from rt_dodatkowe_cad import otworz
    otworz(page)
    if zawsze or liczba_zaslonietych(page):
        popraw_wymiary(page, wycentruj=zawsze)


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


def zmien(page, jednostka, norma=None, *, poprawiaj=True):
    """Układ jednostek jest wspólny dla dokumentu, dlatego zmieniają się wszystkie jego arkusze.
    norma dotyczy tylko arkuszy w stylu ISO i warsztatowym."""
    from rt_proces_cad import gotowy
    from rt_zmiana_metody_cad import wymien_tabliczke
    doc = page.Document
    pilnuj_cofania()
    doc.openTransaction(tr('Jednostki i zapis rysunku'))
    try:
        ustaw_uklad(doc, jednostka)
        inna_norma = []
        for p in arkusze(doc):
            nowa = (norma or norma_arkusza(p)) if przyjmuje_norme(p) else 'iso'
            if nowa != norma_arkusza(p):
                inna_norma.append(p.Name)
            _napisy(p, jednostka, nowa)
            if (z_arkusza(p), norma_arkusza(p)) != (jednostka, nowa):
                wymien_tabliczke(p, jednostka=jednostka, norma=nowa)
                _rubryki(p, nowa)
        doc.recompute()
        gotowy(page)
        if poprawiaj:
            _pasy(page, page.Name in inna_norma)
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise


def _puste_rubryki(pola, norma):
    """Amerykańska tabliczka ma angielskie nagłówki, więc „Nie ustalono” też ma być po angielsku. Wpisy użytkownika zostają."""
    from rt_dane_tabliczki import DO_UZUPELNIENIA
    for t in DO_UZUPELNIENIA:
        formy = {t, *(katalog(k).get(t) for k in ('en', 'ru'))}
        cel = katalog('en')[t] if norma == 'asme' else tr(t)
        pola = {k: cel if v in formy else v for k, v in pola.items()}
    return pola


def _rubryki(page, norma):
    """W rubryce SIZE amerykańskiej tabliczki stoi sama litera."""
    from rt_szablony import rozpoznaj_szablon
    from rt_uklad import nazwa_formatu
    pola, nazwa = _puste_rubryki(dict(page.Template.EditableTexts), norma), nazwa_formatu(rozpoznaj_szablon(page.Template.Template)[0])
    if 'Format' in pola:
        pola['Format'] = nazwa.removeprefix('ANSI ') if norma == 'asme' else nazwa
    page.Template.EditableTexts = pola


def przyjmuje_norme(page):
    from rt_szablony import rozpoznaj_szablon
    try:
        styl = rozpoznaj_szablon(page.Template.Template)[1]
    except (ValueError, AttributeError):
        return False
    return styl in ('iso', 'warsztat') and 'Wlasciciel' not in page.Template.EditableTexts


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
