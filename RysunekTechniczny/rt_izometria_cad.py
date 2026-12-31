"""Natywna izometria. W razie braku miejsca zachowujemy arkusz wykonawczy."""
from rt_oczekiwanie import czas_na_rzuty, obsluz_zdarzenia
from rt_jezyk import tr
from rt_zgodnosc import arkusz_widoku
import time
from math import isclose
import FreeCAD as App
from rt_bryla import ksztalt_globalny, obwiednia_rzutu
from rt_dodatkowe_cad import czekaj_na_arkusz, na_arkusz, otworz
from rt_dodatkowe_widoki import miesci, powieksz, miejsce
from rt_izometria import osie_izometrii, planuj_izometrie, pomocnicza
from rt_zgodnosc import ustaw_enum
from rt_uklad import opis_skali
from rt_wymiary import obwiednia_z_geometrii
from rt_warsztat import geometria_strony, wymiary_widoku

# TechDraw przybliża kontury zaokrągleń, przez co obrys bywa o ułamek procenta większy
# od wyliczonego z bryły. Kontrola ma wykryć widok nieprzeliczony, a nie tę różnicę.
ROZNICA_OBRYSU=5e-3
# Planista zostawia dokładnie 8 mm, więc kontrola musi dopuścić tę samą różnicę.
ODSTEP_KONTROLI=7.5
# Mały widok poglądowy zespołu rysowany grubą linią zlewa się w plamę. Bierzemy następną grupę linii
# z PN-EN ISO 128-2, więc gruba dalej jest dwa razy szersza od cienkiej.
GRUBA_MM, CIENKA_MM = .25, .13


def _sprawdz(v,oczekiwane,limit=12., *, nazwa='izometrii'):
    koniec=time.monotonic()+czas_na_rzuty([v], limit); powod='FreeCAD nie ukończył obliczeń widoku.'
    while True:
        b=obwiednia_z_geometrii(v)
        if b is not None and not any(k in v.State for k in ('Touched','Invalid','Error')):
            if all(isclose(b[j+1]-b[j],oczekiwane[i],rel_tol=ROZNICA_OBRYSU,abs_tol=.05) for i,j in enumerate((0,2))):
                try:
                    z,g=geometria_strony(v,rygorystycznie=True)
                    if g and miesci(powieksz(b,ODSTEP_KONTROLI),g,[powieksz(r,ODSTEP_KONTROLI) for _,r in z]): return
                    powod='Izometria nie mieści się obok pozostałych widoków. Wybierz większy arkusz.'
                except (ValueError,RuntimeError) as e: powod=str(e)
            else: powod='Rozmiar izometrii nie zgadza się z modelem.'
        if time.monotonic()>=koniec: raise RuntimeError(powod)
        obsluz_zdarzenia(.025); v.Document.recompute()


def _cienkie_linie(v):
    if v.ViewObject is None: return
    v.ViewObject.LineWidth=GRUBA_MM
    for nazwa in ('HiddenWidth','IsoWidth'):
        if hasattr(v.ViewObject,nazwa): setattr(v.ViewObject,nazwa,CIENKA_MM)


def utworz_izometrie(front):
    page=arkusz_widoku(front); doc=page.Document
    if any(pomocnicza(v) for v in page.Views): raise ValueError('Arkusz ma już izometrię.')
    granice,przeszkody=czekaj_na_arkusz(front)
    # Lista przeszkód zna tylko napisy; izometria nie może też stanąć na liniach wymiarowych.
    from rt_porzadek_cad import wymiary_na_arkuszu
    x0,y0=na_arkusz(front,(0,0))
    przeszkody=[*przeszkody,*((a-x0,b-x0,c-y0,d-y0) for a,b,c,d in wymiary_na_arkuszu(page))]
    obs=list(front.Source)
    try:
        from rt_widok_pogladowy import osie_najlepsze
        from rt_czolo import osie_izometrii_czola
        ksztalty=[ksztalt_globalny(o) for o in obs]
        kierunki=tuple(front.Direction),tuple(front.XDirection)
        n,x=osie_najlepsze(ksztalty[0],*kierunki) if len(ksztalty)==1 else osie_izometrii_czola(ksztalty,*kierunki)
    except Exception:   # widok poglądowy jest dodatkiem; nietypowa powierzchnia nie może zatrzymać rysunku
        n,x=osie_izometrii(tuple(front.Direction),tuple(front.XDirection))
    nv,xv=App.Vector(*n),App.Vector(*x)
    roz,_=obwiednia_rzutu([ksztalt_globalny(o) for o in obs],nv,xv)
    plan=planuj_izometrie(roz,float(front.getScale()),granice,przeszkody,
                           glowny=obwiednia_z_geometrii(front))
    if plan is None: raise ValueError('Brak miejsca na czytelną izometrię. Zwiększ format lub zmień układ.')
    s,xy,_=plan; xy=na_arkusz(front,xy)
    doc.openTransaction(tr('Widok izometryczny'))
    try:
        v=doc.addObject('TechDraw::DrawViewPart','IzometriaRT'); page.addView(v)
        v.Source=obs; v.Direction=nv; v.XDirection=xv
        ustaw_enum(v,'ScaleType','Custom'); v.Scale=s; v.X,v.Y=xy
        v.addProperty('App::PropertyBool','RTIzometria','Rysunek techniczny','Widok pomocniczy, bez automatycznych wymiarów')
        v.RTIzometria=True; v.setEditorMode('RTIzometria',1)
        v.Label=tr('Izometria ('+opis_skali(s)+')')
        if 'HardHidden' in v.PropertiesList: v.HardHidden=False
        if s<=float(front.getScale())/2 and sum(len(o.Shape.Solids) for o in obs)>1: _cienkie_linie(v)
        doc.recompute(); otworz(page)
        _sprawdz(v,(roz[0]*s,roz[1]*s))
        from rt_bryla import ten_sam
        from math import dist
        if len(v.Source)!=len(obs) or not all(ten_sam(a,b) for a,b in zip(v.Source,obs)) or not isclose(float(v.getScale()),s,abs_tol=1e-8) or dist(tuple(v.Direction),n)>1e-7 or dist(tuple(v.XDirection),x)>1e-7:
            raise ValueError("Nie potwierdzono parametrów izometrii.")
        doc.commitTransaction()
        return v
    except Exception:
        doc.abortTransaction(); raise


def dopasuj_izometrie(page):
    """W istniejącej transakcji zmiany skali: zachowaj niezależną podziałkę.
    Nie przesuwamy ręcznie zwymiarowanego widoku bez decyzji użytkownika.
    """
    for v in page.Views:
        if not pomocnicza(v): continue
        if wymiary_widoku(v): raise ValueError('Izometria z ręcznymi wymiarami wymaga ręcznego rozmieszczenia.')
        otworz(page); b=obwiednia_z_geometrii(v)
        if b is None: raise ValueError('Nieprzeliczona izometria.')
        z,g=geometria_strony(v,rygorystycznie=True)
        if g is None: raise ValueError('Nie potwierdzono granic arkusza.')
        przeszkody=[powieksz(r,8.) for _,r in z]
        if miesci(powieksz(b,8.),g,przeszkody): continue
        xy=miejsce(g,przeszkody,b[1]-b[0]+16.,b[3]-b[2]+16.,(0.,0.))
        if xy is None: raise ValueError('Brak miejsca na izometrię przy wybranym układzie.')
        # Obwiednia nie musi być idealnie wycentrowana.
        xy=(xy[0]-(b[0]+b[1])/2,xy[1]-(b[2]+b[3])/2)
        cel=na_arkusz(v,xy); v.X,v.Y=cel
        page.Document.recompute(); otworz(page)
        _sprawdz(v,(b[1]-b[0],b[3]-b[2]))
