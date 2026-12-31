"""Neutralne wartości początkowe; żadnych zgadywanych wymagań wykonawczych."""
import re

from rt_jezyk import JEZYKI, katalog, tr

KLUCZE_PREFERENCJI={'Material':'PoleMaterialV7','Autor':'Autor','Rewizja':'PoleRewizjaV7','Tolerancje':'PoleTolerancjeV7','Technologia':'PoleTechnologiaV7', **{k:'Pole'+k+'V8' for k in ('Masa','Litera','Jednostka','Sprawdzil','Zatwierdzil')}}

def domyslne(nazwa,data):
    return dict(Nazwa=nazwa,Numer='001',Material=tr('Nie ustalono'),Autor=tr('Do uzupełnienia'),Data=data,Rewizja='A',Tolerancje=tr('Nie ustalono'),Technologia=tr('Nie ustalono'),Masa='—',Litera='—',Jednostka=tr('Warsztat'),Sprawdzil='—',Zatwierdzil='—')


DO_UZUPELNIENIA = ('Nie ustalono', 'Do uzupełnienia')
_BRAK = (*DO_UZUPELNIENIA, 'ISO 2768:2026 — ustal klasę')
# Rysunek mógł powstać w innym języku interfejsu niż obecny, dlatego sprawdzamy wszystkie katalogi.
PUSTE = {'', '—', '-', '–', 'not specified', 'unspecified'} | {
    katalog(kod).get(t, t).casefold() for kod in JEZYKI for t in _BRAK}


def brak_danych(wartosc):
    return str(wartosc or '').strip().casefold() in PUSTE


def nazwa_modelu(obs):
    """Nazwa dokumentu źródłowego (korzeń drzewa), nie nazwa Body/cechy.
    Brak etykiety: nazwa pliku bez ścieżki, następnie nazwa wewnętrzna.
    """
    obs=tuple(obs)
    if not obs:
        return 'Model'
    doc=getattr(obs[0],'Document',None)
    return nazwa_dokumentu(doc, getattr(obs[0],'Label',''))


def domyslna_nazwa(nazwa):
    """„Nienazwany”, „Unnamed1”: tak FreeCAD nazywa dokument, którego nikt jeszcze nie zapisał."""
    return re.fullmatch(r'(nienazwany|unnamed|без имени|безымянный)\d*', str(nazwa or '').strip().casefold()) is not None


def _nazwa_calosci(doc):
    """Etykieta jedynego zespołu lub grupy na szczycie drzewa, na przykład „Mikrofon”."""
    szczyt=[o for o in getattr(doc,'RootObjects',()) or () if hasattr(o,'Group') and not o.TypeId.startswith('TechDraw::')]
    return str(szczyt[0].Label).strip() if len(szczyt)==1 else ''


def nazwa_dokumentu(doc, awaryjna=''):
    from pathlib import PureWindowsPath
    def tekst(v): return str(v or '').strip()
    etykieta=tekst(getattr(doc,'Label',''))
    if domyslna_nazwa(etykieta): return _nazwa_calosci(doc) or etykieta
    if etykieta: return etykieta
    plik=tekst(getattr(doc,'FileName',''))
    if plik:
        # PureWindowsPath obsługuje także ukośniki z Linuksa.
        nazwa=PureWindowsPath(plik).stem
        if nazwa: return nazwa
    return tekst(getattr(doc,'Name','')) or tekst(awaryjna) or 'Model'


def nazwa_rysunku(obs, wpisana=''):
    """Jawny tytuł konstruktora ma zawsze pierwszeństwo przed automatem."""
    return str(wpisana or '').strip() or nazwa_modelu(obs)


def nazwa_nowego_modelu(obs, wpisana, pochodzenie=None):
    """Odróżnia ręczny tytuł bieżącego dokumentu od odczytanego z arkusza.
    Wpis przed otwarciem dokumentu jest traktowany jako jawne żądanie.
    """
    obs=tuple(obs)
    ident=getattr(getattr(obs[0],'Document',None),'Name',None) if obs else None
    if pochodzenie is not None:
        rodzaj, dokument=pochodzenie
        if rodzaj!='reczna' or (dokument is not None and dokument!=ident):
            wpisana=''
    return nazwa_rysunku(obs,wpisana)
