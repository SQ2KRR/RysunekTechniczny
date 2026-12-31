"""Duże modele: molet i siatka jako ogólny zarys, a przed naprawdę długim liczeniem pytanie z czasem."""
import json

from rt_granice import GDZIE, granica, przekroczona, tryb_moletu
from rt_jezyk import tr

ZYSK = .8                  # uproszczenie musi ubyć co najmniej jedną piątą ścian, inaczej tylko zmienia rysunek
NARZUT_WYMIAROW = 5        # tyle razy dłużej powstaje arkusz z pełnymi wymiarami; zmierzone na części z 1761 ścianami
CZAS_WZORCA_S, SCIANY_WZORCA, WYKLADNIK = 19., 2800, 1.5   # cały arkusz: 2772 ściany 75 s, 7716 ścian 648 s, 15432 ściany 418 s (prostszy rysunek)
WLASNOSC, FAKTURY, PRETY = 'RTModelPelny', 'RTFaktury', 'RTPretySiatki'

_zgoda = False
_pamiec = {}               # ostatnie uproszczenia, żeby podgląd nie liczył ich przy każdym ruchu suwaka


def zezwol(tak=True):
    """Użytkownik wybrał pełne liczenie: do końca operacji granice liczby ścian nie przerywają pracy."""
    global _zgoda
    _zgoda = tak


def sprawdz_liczbe(liczba, klucz='podglad'):
    if liczba > granica(klucz) and not _zgoda:
        raise ValueError(przekroczona(klucz, liczba))


def minuty(liczba_scian, granica_wymiarow=None, rzuty=4):
    """Orientacyjny czas w minutach; zależy od komputera."""
    narzut = NARZUT_WYMIAROW if granica_wymiarow and liczba_scian <= granica_wymiarow else 1
    return max(1, round(narzut * rzuty * CZAS_WZORCA_S * (liczba_scian / SCIANY_WZORCA) ** WYKLADNIK / 60))


def umownie(pelna, uproszczona, tryb, od):
    """Czy molet ma być umowny bez pytania."""
    if uproszczona >= pelna or tryb in ('nigdy', 'pytaj'):
        return False
    return tryb == 'zawsze' or pelna > od and uproszczona <= ZYSK * pelna


# ---------------------------------------------------------------- uproszczenie w pamięci

def uprosc(ksztalt):
    """(kształt, liczba usuniętych ścian, faktury), z pamięcią kilku ostatnich brył."""
    from rt_faktury_cad import uprosc as licz
    bb = ksztalt.BoundBox
    klucz = (len(ksztalt.Faces), len(ksztalt.Edges), round(ksztalt.Volume, 6), round(ksztalt.Area, 6),
             *(round(getattr(bb, k), 6) for k in ('XMin', 'XMax', 'YMin', 'YMax', 'ZMin', 'ZMax')))
    if klucz not in _pamiec:
        while len(_pamiec) > 7:
            _pamiec.pop(next(iter(_pamiec)))
        _pamiec[klucz] = licz(ksztalt)
    return _pamiec[klucz]


def _kopia(ob):
    """Kopia uproszczona, z której powstał obiekt, albo None. Między nimi bywa część z gwintem umownym."""
    from rt_gwint_zewnetrzny import czesc_zrodlowa
    ob = czesc_zrodlowa(ob)
    return ob if WLASNOSC in getattr(ob, 'PropertiesList', ()) else None


def _zapisane(ob):
    """Faktury kopii uproszczonej, zapisane razem z nią w dokumencie."""
    from rt_faktury import ze_slownika
    ob = _kopia(ob)
    return [ze_slownika(d) for d in json.loads(getattr(ob, FAKTURY, '') or '[]')]


def faktury_zrodel(obs):
    """Faktury kopii uproszczonych; numery brył liczone przez wszystkie źródła po kolei."""
    from dataclasses import replace
    wynik, przesuniecie = [], 0
    for o in obs:
        wynik += [replace(f, bryla=f.bryla + przesuniecie) for f in _zapisane(o)]
        przesuniecie += len(o.Shape.Solids)
    return wynik


def _razem(ksztalty):
    import Part
    return ksztalty[0] if len(ksztalty) == 1 else Part.makeCompound(ksztalty)


def uprosc_grupy(ksztalty):
    """[(numery źródeł, kształt, liczba usuniętych ścian, faktury)]; druty siatki stojące w drzewie osobno idą razem."""
    from rt_siatka_cad import grupy
    return [(g, *uprosc(_razem([ksztalty[i] for i in g]))) for g in grupy(ksztalty)]


def ksztalty_podgladu(obs):
    """(kształty, faktury, czy uproszczono, źródło każdego kształtu) bez zmiany dokumentu; dla rysunku robi to kopia_uproszczona."""
    from dataclasses import replace
    from rt_bryla import ksztalt_globalny
    obs = list(obs)
    ks = [ksztalt_globalny(o) for o in obs]
    if sum(len(k.Faces) for k in ks) <= granica('umownie_od') and tryb_moletu() != 'zawsze' or tryb_moletu() == 'nigdy':
        return ks, faktury_zrodel(obs), False, obs
    wynik, faktury, zrodla, przesuniecie, ubylo = [], [], [], 0, 0
    for numery, s, n, fs in uprosc_grupy(ks):
        o = obs[numery[0]]
        if _kopia(o) is not None:
            s, n, fs = ks[numery[0]], 0, _zapisane(o)
        wynik.append(s)
        zrodla.append(o)
        ubylo += n
        faktury += [replace(f, bryla=f.bryla + przesuniecie) for f in fs]
        przesuniecie += len(s.Solids)
    return wynik, faktury, ubylo > 0, zrodla


# ---------------------------------------------------------------- kopia w dokumencie

class ModelUproszczony:
    """Ukryta kopia bez moletu i drutów. Przelicza się po zmianie modelu, więc rysunek nadąża."""

    def __init__(self, obj, zrodlo, prety=()):
        obj.addProperty('App::PropertyLink', WLASNOSC, 'Rysunek techniczny', tr('Model, z którego powstaje wersja uproszczona'))
        obj.addProperty('App::PropertyString', FAKTURY, 'Rysunek techniczny', tr('Położenie i podziałka moletu rysowanego umownie'))
        setattr(obj, WLASNOSC, zrodlo)
        if prety:
            obj.addProperty('App::PropertyLinkList', PRETY, 'Rysunek techniczny', tr('Druty, które na rysunku tworzą jedną siatkę'))
            setattr(obj, PRETY, list(prety))
        for nazwa in (WLASNOSC, FAKTURY, *((PRETY,) if prety else ())):
            obj.setEditorMode(nazwa, 1)
        obj.Proxy = self

    def execute(self, obj):
        from rt_bryla import ksztalt_globalny, ustaw_ksztalt
        from rt_faktury import do_slownika
        ksztalt, _, faktury = uprosc(_razem([ksztalt_globalny(o) for o in zrodla_kopii(obj)]))
        ustaw_ksztalt(obj, ksztalt)
        if FAKTURY in obj.PropertiesList:     # rysunki z wersji 2.1 nie mają tej własności
            setattr(obj, FAKTURY, json.dumps([do_slownika(f) for f in faktury]))

    def dumps(self):
        return None

    def loads(self, stan):
        return None


def zrodla_kopii(ob):
    """Obiekty użytkownika, z których powstała kopia: zwykle jeden, a przy siatce z osobnych drutów wszystkie druty."""
    return getattr(ob, PRETY, None) or [getattr(ob, WLASNOSC)]


def kopia_uproszczona(zrodla):
    zrodlo, prety = zrodla[0], zrodla if len(zrodla) > 1 else ()
    doc = zrodlo.Document
    if WLASNOSC in zrodlo.PropertiesList:
        return zrodlo
    gotowa = next((o for o in doc.Objects if getattr(o, WLASNOSC, None) is zrodlo and FAKTURY in o.PropertiesList
                   and zrodla_kopii(o) == list(zrodla)), None)
    if gotowa is not None:
        return gotowa
    doc.openTransaction(tr('Wersja uproszczona do rysunku'))
    try:
        kopia = doc.addObject('Part::FeaturePython', 'ModelUproszczony')
        ModelUproszczony(kopia, zrodlo, prety)
        kopia.Label = zrodlo.Label + ' – ' + tr('uproszczony')
        if kopia.ViewObject is not None:
            kopia.ViewObject.Proxy = 0
            kopia.ViewObject.Visibility = False
            if hasattr(kopia.ViewObject, 'ShapeAppearance') and hasattr(zrodlo.ViewObject, 'ShapeColor'):
                kopia.ViewObject.ShapeColor = zrodlo.ViewObject.ShapeColor
        doc.recompute()
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    return kopia


def zrodlo_pelne(ob):
    """Model użytkownika, także wtedy, gdy rysunek powstaje z kopii uproszczonej."""
    return getattr(ob, WLASNOSC, None) or ob


# ---------------------------------------------------------------- pytanie

def _opis_czasu(liczba, granica_wymiarow):
    m = minuty(liczba, granica_wymiarow)
    return tr(f'{liczba} ścian, około {m} min') if m > 1 else tr(f'{liczba} ścian, około minuty')


def zapytaj(okno, pelna, uproszczona, granica_wymiarow=None):
    """'uproszczony', 'pelny', 'granice' albo None, gdy użytkownik zrezygnował."""
    from PySide import QtWidgets as Q
    pytanie = Q.QMessageBox(okno)
    pytanie.setIcon(Q.QMessageBox.Question)
    pytanie.setWindowTitle(tr('Duży model'))
    pytanie.setText(tr(f'Model ma {pelna} ścian, a im ich więcej, tym dłużej liczą się rzuty.'))
    if uproszczona < pelna:
        opis = 'Molet i siatka umownie to ogólny zarys z cienkim wzorem, bez liczenia każdego ząbka i drutu. Wymiary gabarytowe się nie zmieniają.'
        prosty = pytanie.addButton(tr('Wzór umownie') + f' ({_opis_czasu(uproszczona, granica_wymiarow)})', Q.QMessageBox.AcceptRole)
        pytanie.setDefaultButton(prosty)
    else:
        opis = 'Nie ma tu moletu ani siatki, które można pokazać umownie. Szybciej będzie zaznaczyć jedną część.'
        prosty = None
    opis = tr(opis)
    if granica_wymiarow and pelna > granica_wymiarow:
        opis += '\n\n' + tr(f'Powyżej {granica_wymiarow} ścian arkusz dostaje tylko wymiary gabarytowe.')
    pytanie.setInformativeText(opis + '\n\n' + tr('FreeCAD nie odpowiada w trakcie liczenia rzutu i nie da się go wtedy przerwać. Czas jest orientacyjny.')
                               + '\n\n' + tr(f'Pytam powyżej {granica("pytaj_od")} ścian.'))
    pelny = pytanie.addButton(tr('Pełny') + f' ({_opis_czasu(pelna, granica_wymiarow)})', Q.QMessageBox.DestructiveRole)
    zmiana = pytanie.addButton(tr('Granice liczenia…'), Q.QMessageBox.ActionRole)
    pytanie.addButton(tr('Anuluj'), Q.QMessageBox.RejectRole)
    pytanie.exec_()
    wybor = pytanie.clickedButton()
    if wybor is zmiana:
        return 'granice'
    return 'uproszczony' if prosty is not None and wybor is prosty else 'pelny' if wybor is pelny else None


def przygotuj(okno, obiekty, granica_wymiarow=None):
    """Obiekty do rysunku. InterruptedError, gdy użytkownik zrezygnował.

    granica_wymiarow: powyżej tylu ścian arkusz ma same gabaryty; plansze jej nie podają."""
    from rt_bryla import ksztalt_globalny
    ksztalty = [ksztalt_globalny(o) for o in obiekty]
    pelna = sum(len(k.Faces) for k in ksztalty)
    if sum(len(k.Solids) for k in ksztalty) != 1:
        granica_wymiarow = None   # zespół i tak dostaje same gabaryty, niezależnie od liczby ścian
    while True:
        tryb = tryb_moletu()
        prog = 0 if tryb == 'zawsze' else min(granica('umownie_od'), granica('pytaj_od'))
        if pelna <= prog:
            return obiekty
        grupy = [] if tryb == 'nigdy' else uprosc_grupy(ksztalty)
        uproszczona = pelna - sum(n for _, _, n, _ in grupy)
        sam = umownie(pelna, uproszczona, tryb, granica('umownie_od'))
        zostaje = uproszczona if sam else pelna
        warto = tryb == 'pytaj' and pelna > granica('umownie_od') and uproszczona <= ZYSK * pelna
        if zostaje <= granica('pytaj_od') and not warto:
            wybor = 'uproszczony' if sam else 'pelny'
            break
        wybor = zapytaj(okno, pelna, uproszczona, granica_wymiarow)
        if wybor == 'granice':
            from rt_granice_okno import zmien_granice
            zmien_granice(okno)
            continue
        break
    if wybor is None:
        raise InterruptedError
    zezwol()
    return obiekty if wybor == 'pelny' else [kopia_uproszczona([obiekty[i] for i in g]) for g, *_ in grupy]


def uwaga_moletu(obiekty):
    """Zdanie do raportu: co na rysunku jest umowne i jak wrócić do pełnej geometrii."""
    kopie = [k for k in map(_kopia, obiekty) if k is not None]
    faktury = [f for o in kopie for f in _zapisane(o)]
    if not faktury:
        return ''
    przed = sum(len(z.Shape.Faces) for o in kopie for z in zrodla_kopii(o))
    po = sum(len(o.Shape.Faces) for o in kopie)
    return tr(f'Drobny wzór (molet, siatka) pokazany umownie na {len(faktury)} powierzchniach. Liczenie objęło {po} ścian zamiast {przed}. Zmienisz to w {GDZIE}.')
