"""Modele z tysiącami ścian: wersja uproszczona albo świadomie długie liczenie.

Prawie zawsze winna jest faktura: każdy ząbek radełkowania to kilka ścian, a na rysunku
w skali zlewa się w czarną plamę. Uproszczenie usuwa ząbki i zostawia powierzchnię pod nimi.
"""
from collections import defaultdict

from rt_jezyk import tr

PYTAJ_OD = 5000            # poniżej rysunek powstaje w kilka minut i pytanie tylko by przeszkadzało
PYTAJ_O_CZESC_OD = 1000    # jedna część z fakturą: bez niej wymiarowanie trwa minutę zamiast kilku
NARZUT_WYMIAROW = 5        # tyle razy dłużej powstaje arkusz z pełnymi wymiarami; zmierzone na części z 1761 ścianami
MIN_WYSP = 20              # tyle jednakowych wypustek na jednej ścianie to faktura, a nie cechy części
MAKS_SCIAN_WYSPY = 60
MAKS_POLE_WYSPY = .01      # część pola całej bryły
CZAS_WZORCA_S, SCIANY_WZORCA, WYKLADNIK = 19., 2800, 1.5   # cały arkusz: 2772 ściany 75 s, 7716 ścian 648 s, 15432 ściany 418 s (prostszy rysunek)
WLASNOSC = 'RTModelPelny'

_zgoda = False


def zezwol(tak=True):
    """Użytkownik wybrał pełne liczenie: do końca operacji granice liczby ścian nie przerywają pracy."""
    global _zgoda
    _zgoda = tak


def sprawdz_liczbe(liczba, granica):
    if liczba > granica and not _zgoda:
        raise ValueError(f'Model ma {liczba} ścian, a bez pytania liczę do {granica}. Użyj głównego przycisku panelu: zaproponuje wersję uproszczoną.')


def minuty(liczba_scian, granica_wymiarow=None, rzuty=4):
    """Orientacyjny czas w minutach; zależy od komputera."""
    narzut = NARZUT_WYMIAROW if granica_wymiarow and liczba_scian <= granica_wymiarow else 1
    return max(1, round(narzut * rzuty * CZAS_WZORCA_S * (liczba_scian / SCIANY_WZORCA) ** WYKLADNIK / 60))


# ---------------------------------------------------------------- usuwanie faktury

def _sasiedztwo(sciany):
    krawedzie = defaultdict(list)
    for i, f in enumerate(sciany):
        for e in f.Edges:
            krawedzie[e.hashCode()].append(i)
    return krawedzie


def _wyspa(start, podloze, sciany, krawedzie, maks_pole):
    """Numery ścian wypustki otoczonej jedną ścianą albo None, gdy to otwór, uskok lub duża cecha."""
    import Part
    znane, kolejka = set(start), list(start)
    while kolejka:
        i = kolejka.pop()
        f = sciany[i]
        if f.Area > maks_pole or len(znane) > MAKS_SCIAN_WYSPY:
            return None
        if isinstance(f.Surface, Part.Cylinder) and any(e.isClosed() for e in f.Edges):
            return None    # okrągły otwór lub czop jest cechą części
        for e in f.Edges:
            for j in krawedzie[e.hashCode()]:
                if j != podloze and j not in znane:
                    znane.add(j)
                    kolejka.append(j)
    return znane


def _bez_dziur(f, zostaja):
    import Part
    nowa = Part.makeFace(f.OuterWire, 'Part::FaceMakerSimple').Faces[0]
    if zostaja:
        nowa.cutHoles(zostaja)
        nowa.validate()
    return nowa


def bez_faktury(bryla):
    """(kształt, liczba usuniętych ścian). Bryła bez faktury wraca nietknięta."""
    sciany = bryla.Faces
    krawedzie, usuniete, nowe = _sasiedztwo(sciany), set(), {}
    maks_pole = MAKS_POLE_WYSPY * bryla.Area
    for i, f in enumerate(sciany):
        if len(f.Wires) <= MIN_WYSP:
            continue
        obrys = f.OuterWire   # każdy odczyt liczy obrys od nowa, a przy setkach dziur to cała minuta
        dziury = [w for w in f.Wires if not w.isSame(obrys)]
        zostaja, wyspy = [], []
        for w in dziury:
            start = {j for e in w.Edges for j in krawedzie[e.hashCode()] if j != i}
            wyspa = _wyspa(start, i, sciany, krawedzie, maks_pole)
            (zostaja if wyspa is None else wyspy).append(w if wyspa is None else wyspa)
        if len(wyspy) >= MIN_WYSP:
            nowe[i] = _bez_dziur(f, zostaja)
            usuniete.update(*wyspy)
    if not usuniete:
        return bryla, 0
    zostalo = [nowe.get(i, f) for i, f in enumerate(sciany) if i not in usuniete]
    return _zloz(zostalo), len(usuniete)


def _zloz(sciany):
    """Bryła, jeśli ściany się domykają; do samych rzutów wystarczy też ich zbiór."""
    import Part
    try:
        powloka = Part.Shell(sciany)
        powloka.sewShape()
        bryla = Part.Solid(powloka)
        bryla.fix(1e-6, 1e-6, 1e-4)
        if bryla.isValid() and bryla.Volume > 0:
            return bryla
    except Exception:  # OCCT zgłasza własne błędy; zbiór ścian nadal da poprawny rzut
        pass
    return Part.makeCompound(sciany)


def uprosc(ksztalt):
    """(kształt, liczba usuniętych ścian) dla części albo zespołu."""
    import Part
    if not ksztalt.Solids:
        return ksztalt, 0
    wyniki = [bez_faktury(b) for b in ksztalt.Solids]
    usuniete = sum(n for _, n in wyniki)
    if not usuniete:
        return ksztalt, 0
    czesci = [s for s, _ in wyniki]
    return czesci[0] if len(czesci) == 1 else Part.makeCompound(czesci), usuniete


# ---------------------------------------------------------------- kopia w dokumencie

class ModelUproszczony:
    """Ukryta kopia bez faktury. Przelicza się po zmianie modelu, więc rysunek nadąża."""

    def __init__(self, obj, zrodlo):
        obj.addProperty('App::PropertyLink', WLASNOSC, 'Rysunek techniczny', tr('Model, z którego powstaje wersja uproszczona'))
        setattr(obj, WLASNOSC, zrodlo)
        obj.setEditorMode(WLASNOSC, 1)
        obj.Proxy = self

    def execute(self, obj):
        from rt_bryla import ksztalt_globalny
        obj.Shape = uprosc(ksztalt_globalny(getattr(obj, WLASNOSC)))[0]

    def dumps(self):
        return None

    def loads(self, stan):
        return None


def kopia_uproszczona(zrodlo):
    doc = zrodlo.Document
    if WLASNOSC in zrodlo.PropertiesList:
        return zrodlo
    gotowa = next((o for o in doc.Objects if getattr(o, WLASNOSC, None) is zrodlo), None)
    if gotowa is not None:
        return gotowa
    doc.openTransaction(tr('Wersja uproszczona do rysunku'))
    try:
        kopia = doc.addObject('Part::FeaturePython', 'ModelUproszczony')
        ModelUproszczony(kopia, zrodlo)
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


# ---------------------------------------------------------------- pytanie

def _opis_czasu(liczba, granica_wymiarow):
    m = minuty(liczba, granica_wymiarow)
    return tr(f'{liczba} ścian, około {m} min') if m > 1 else tr(f'{liczba} ścian, około minuty')


def warto_pytac(pelna, uproszczona, granica_wymiarow=None):
    """Pytanie ma sens przy długim liczeniu albo gdy uproszczenie dużo daje jednej części."""
    return pelna > PYTAJ_OD or bool(granica_wymiarow) and pelna > PYTAJ_O_CZESC_OD and uproszczona <= min(granica_wymiarow, pelna / 2)


def zapytaj(okno, pelna, uproszczona, granica_wymiarow=None):
    """'uproszczony', 'pelny' albo None, gdy użytkownik zrezygnował."""
    from PySide import QtWidgets as Q
    pytanie = Q.QMessageBox(okno)
    pytanie.setIcon(Q.QMessageBox.Question)
    pytanie.setWindowTitle(tr('Duży model'))
    pytanie.setText(tr(f'Model ma {pelna} ścian, a im ich więcej, tym dłużej liczą się rzuty.'))
    if uproszczona < pelna:
        opis = 'Wersja uproszczona pomija radełkowanie i drobne wypustki. Kształt i wymiary części zostają bez zmian.'
        prosty = pytanie.addButton(tr('Uproszczony') + f' ({_opis_czasu(uproszczona, granica_wymiarow)})', Q.QMessageBox.AcceptRole)
        pytanie.setDefaultButton(prosty)
    else:
        opis = 'Nie znalazłem faktury, którą dałoby się pominąć. Szybciej będzie zaznaczyć jedną część.'
        prosty = None
    opis = tr(opis)
    if granica_wymiarow and pelna > granica_wymiarow:
        opis += '\n\n' + tr(f'Powyżej {granica_wymiarow} ścian arkusz dostaje tylko wymiary gabarytowe.')
    pytanie.setInformativeText(opis + '\n\n' + tr('FreeCAD nie odpowiada w trakcie liczenia rzutu i nie da się go wtedy przerwać. Czas jest orientacyjny.'))
    pelny = pytanie.addButton(tr('Pełny') + f' ({_opis_czasu(pelna, granica_wymiarow)})', Q.QMessageBox.DestructiveRole)
    pytanie.addButton(tr('Anuluj'), Q.QMessageBox.RejectRole)
    pytanie.exec_()
    wybor = pytanie.clickedButton()
    return 'uproszczony' if prosty is not None and wybor is prosty else 'pelny' if wybor is pelny else None


def przygotuj(okno, obiekty, granica_wymiarow=None):
    """Obiekty do rysunku po wyborze użytkownika. InterruptedError, gdy zrezygnował.

    granica_wymiarow: powyżej tylu ścian arkusz ma same gabaryty; plansze jej nie podają."""
    from rt_bryla import ksztalt_globalny
    ksztalty = [ksztalt_globalny(o) for o in obiekty]
    pelna = sum(len(k.Faces) for k in ksztalty)
    if sum(len(k.Solids) for k in ksztalty) != 1:
        granica_wymiarow = None   # zespół i tak dostaje same gabaryty, niezależnie od liczby ścian
    if pelna <= (PYTAJ_O_CZESC_OD if granica_wymiarow else PYTAJ_OD):
        return obiekty
    uproszczona = pelna - sum(uprosc(k)[1] for k in ksztalty)
    if not warto_pytac(pelna, uproszczona, granica_wymiarow):
        return obiekty
    wybor = zapytaj(okno, pelna, uproszczona, granica_wymiarow)
    if wybor is None:
        raise InterruptedError
    zezwol()
    return obiekty if wybor == 'pelny' else [kopia_uproszczona(o) for o in obiekty]
