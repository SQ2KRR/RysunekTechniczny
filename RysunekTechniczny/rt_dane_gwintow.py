"""Jawne dane gwintu z historii PartDesign::Hole, bez wnioskowania z średnicy otworu.
Operacja w historii nie jest dowodem, że wybrana krawędź pochodzi z tej operacji.
"""
from dataclasses import dataclass
from math import isfinite
import re


# Skoki gwintu metrycznego zwykłego (ISO 261). Inny skok oznacza gwint drobnozwojowy.
SKOKI_ZWYKLE = {1.0: .25, 1.2: .25, 1.6: .35, 2.0: .4, 2.5: .45, 3.0: .5, 3.5: .6, 4.0: .7, 5.0: .8,
                6.0: 1.0, 8.0: 1.25, 10.0: 1.5, 12.0: 1.75, 14.0: 2.0, 16.0: 2.0, 18.0: 2.5, 20.0: 2.5,
                22.0: 2.5, 24.0: 3.0, 27.0: 3.0, 30.0: 3.5, 33.0: 3.5, 36.0: 4.0, 42.0: 4.5, 48.0: 5.0,
                56.0: 5.5, 64.0: 6.0}


TOL_KONCA = .05   # mm


@dataclass(frozen=True)
class GwintMetryczny:
    operacja: str
    etykieta: str
    srednica: float
    skok: float
    klasa: str
    lewy: bool
    oznaczenie: str = ''   # gwint calowy ma nazwę z tablic, na przykład 1/4-20 UNC; metryczny składamy z liczb
    konce: tuple = ()      # dwa punkty na osi, gdy długość gwintu podano osobno od głębokości otworu


def metryczny(o):
    """Tylko jawny gwint ISO i zgodność rozmiaru z właściwościami liczbowymi."""
    try:
        if o.TypeId!='PartDesign::Hole' or not o.Threaded or getattr(o,'Suppressed',False) or str(o.ThreadType) not in ('ISOMetricProfile','ISOMetricFineProfile'): return None
        if any(s in list(o.State) for s in ('Touched','Invalid','Error')): return None
        if getattr(o,'UseCustomThreadClearance',False): return None
        # Niektóre wydania przechowują średnicę tylko w pełnej nazwie.
        # Samo M3 bez jawnego skoku pozostaje niewystarczające.
        nominal=getattr(o,'ThreadDiameter',None)
        m=re.fullmatch(r'M(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)',str(o.ThreadSize).strip().replace(',','.'))
        if not m: return None
        d=float(m[1])
        if nominal is not None and not abs(d-float(getattr(nominal,'Value',nominal)))<=1e-6: return None
        # W FreeCAD 26.3 skok jest częścią jawnego ThreadSize. ThreadPitch
        # nie jest właściwością Hole. Jeśli dostępny, musi być zgodny.
        p=float(m[2]); skok=getattr(o,'ThreadPitch',None)
        if skok is not None:
            liczba=float(getattr(skok,'Value',skok))
            if not isfinite(liczba) or abs(liczba-p)>1e-6: return None
        if not (isfinite(d) and isfinite(p) and 0<p<d<=2000): return None
        kier=str(o.ThreadDirection); kl=str(o.ThreadClass)
        if kier not in ('Right','Left'): return None
        if not re.fullmatch(r'[0-9][A-Za-z](?:[0-9][A-Za-z])?',kl): return None
        return GwintMetryczny(o.Name,o.Label,d,p,kl,kier=='Left')
    except (AttributeError,TypeError,ValueError,RuntimeError): return None


def calowy(o):
    """Gwint UNC, UNF albo UNEF z operacji Hole; rozmiar musi się zgadzać z tablicą ASME B1.1."""
    from rt_gwinty_calowe import dane, zapis
    try:
        szereg, rozmiar = str(o.ThreadType), str(o.ThreadSize).strip()
        wymiary = dane(rozmiar, szereg)
        if o.TypeId != 'PartDesign::Hole' or not o.Threaded or getattr(o, 'Suppressed', False) or wymiary is None:
            return None
        if any(s in list(o.State) for s in ('Touched', 'Invalid', 'Error')) or getattr(o, 'UseCustomThreadClearance', False):
            return None
        srednica, skok = wymiary
        nominal = getattr(o, 'ThreadDiameter', None)
        if nominal is not None and abs(srednica - float(getattr(nominal, 'Value', nominal))) > .02:
            return None
        klasa = str(o.ThreadClass)
        if not re.fullmatch('[123]B', klasa):
            return None
        return GwintMetryczny(o.Name, o.Label, srednica, skok, klasa, str(o.ThreadDirection) == 'Left', zapis(rozmiar, szereg))
    except (AttributeError, TypeError, ValueError, RuntimeError):
        return None


def gwint_operacji(o):
    return metryczny(o) or calowy(o)


def historia(zrodla):
    """Ograniczone przeszukiwanie historii. Wszystkie pozycje są propozycjami."""
    kolejka=list(zrodla); odwiedzone=set(); wynik=[]
    while kolejka and len(odwiedzone)<2000:
        o=kolejka.pop(0); kl=(getattr(getattr(o,'Document',None),'Name',''),o.Name)
        if kl in odwiedzone: continue
        odwiedzone.add(kl)
        kolejka.extend(getattr(o,'Group',[])); kolejka.extend(getattr(o,'OutList',[]))
        g=gwint_operacji(o)
        if g is not None: wynik.append(g)
    return wynik


def glebokosc_zadana(o):
    """Parametr operacji, nie zmierzona długość użytecznego gwintu."""
    try:
        typ=str(o.ThreadDepthType)
        if typ=='Hole Depth' and str(o.DepthType)=='Dimension': g=float(o.Depth.Value)
        elif typ=='Dimension': g=float(o.ThreadDepth.Value)
        else: return None
        return g if isfinite(g) and g>0 else None
    except (AttributeError,TypeError,ValueError,RuntimeError): return None


def konce_gwintu(o, punkt, normalna):
    """Początek i koniec gwintu na osi, gdy operacja Hole podaje jego długość osobno; inaczej pusta krotka.

    Bez tego rysunek kazałby gwintować aż do dna otworu, czego gwintownik nie zrobi.
    """
    try:
        # „Tapped (DIN76)” też wpisuje długość do ThreadDepth, po odjęciu wybiegu gwintownika.
        if str(o.ThreadDepthType)=='Hole Depth' or str(getattr(o,'StartType','Profile plane'))!='Profile plane': return ()
        g=float(o.ThreadDepth.Value)
        if not (isfinite(g) and g>0): return ()
        # Hole wierci przeciwnie do normalnej szkicu, chyba że odwrócono kierunek.
        znak=1 if o.Reversed else -1
        return tuple(punkt),tuple(p+znak*g*n for p,n in zip(punkt,normalna))
    except (AttributeError,TypeError,ValueError,RuntimeError): return ()


def zakres_czesciowy(otwor, gwint):
    """Część otworu zajęta gwintem albo None, gdy gwint obejmuje cały otwór. Zakresy wzdłuż wspólnej osi.

    ValueError, gdy gwint nie zaczyna się przy żadnym końcu otworu: tak wychodzi dla obróconej kopii z szyku.
    """
    od,do=max(otwor[0],min(gwint)),min(otwor[1],max(gwint))
    konce=od-otwor[0]<=TOL_KONCA,otwor[1]-do<=TOL_KONCA
    if do-od<=TOL_KONCA or not any(konce): raise ValueError('Nie potwierdzono, gdzie kończy się gwint. Sprawdź jego głębokość.')
    return None if all(konce) else (od,do)


def napis_operacji(g, glebokosc=None):
    def liczba(v): return f'{v:g}'.replace('.',',')
    nazwa=g.oznaczenie or 'M'+liczba(g.srednica)+' × '+liczba(g.skok)
    tekst=nazwa+' – '+g.klasa+(' LH' if g.lewy else '')
    return [tekst]+(['Gł. zadana: '+liczba(glebokosc)+' mm'] if glebokosc is not None else [])
