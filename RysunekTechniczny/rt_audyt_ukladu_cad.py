"""Odczyt sceny TechDraw w mm papieru; bez zmiany położenia widoków."""
from dataclasses import replace
from math import dist
from rt_audyt_ukladu import WymiarArkusza, przesun_prostokat, przesun_wymiar, audyt
from rt_kolizje_linii import Linia, przebieg
from rt_plan_wymiarow import obrys_napisu, obszar_napisu


def _odnosnik(d):
    """Prosta od okręgu do napisu średnicy albo promienia. Inne wymiary mają własny przebieg."""
    if str(d.Type) not in ('Diameter','Radius'): return ()
    try: srodek=d.getArcPoints()[0]
    except Exception: return ()   # starszy FreeCAD nie podaje łuku; wymiar trafi na listę niesprawdzonych
    return (Linia((float(srodek.x),-float(srodek.y)),(float(d.X),float(d.Y)),'odnosnik'),)


def _narysowane(w, xy, d):
    """Linie tak, jak rysuje je TechDraw. Podaje on środek napisu, a linia wymiarowa ISO biegnie 0,77 wysokości pisma niżej.
    Punkty zaczepienia też bierzemy od niego: wymiar gabarytowy planujemy od narożnika obrysu, który bywa po drugiej stronie części."""
    if w.rodzaj not in ('DistanceX','DistanceY'): return przebieg(w,xy)
    odstep=0. if w.napis_poziomo else .77*w.pismo
    try: a,b=((float(p.x),-float(p.y)) for p in d.getLinearPoints()[:2])
    except Exception: a,b=w.a,w.b   # starszy FreeCAD: zostaje plan
    return przebieg(replace(w,a=a,b=b),(xy[0],xy[1]-odstep) if w.rodzaj=='DistanceX' else (xy[0]+odstep,xy[1]))


def odczytaj(page, dokladnie=False):
    """dokladnie: napisy w rzeczywistej wielkości i linie średnic, czyli ocena gotowego rysunku, a nie planowanie."""
    pole=obrys_napisu if dokladnie else obszar_napisu
    from rt_warsztat import widoki_strony, wymiary_widoku, opis_istniejacego, odczytaj_linie
    from rt_dodatkowe_cad import na_arkusz
    from rt_skala_zlozona_cad import granice
    from rt_wymiary import obwiednia_z_geometrii
    g,tab=granice(page); wid={}; dims=[]; znane=set()
    for v in widoki_strony(page):
        if abs(float(v.Rotation))>1e-8 or any(t in v.State for t in ('Invalid','Touched','Error')):
            raise ValueError('Niepotwierdzony układ widoku: '+v.Name)
        xy=na_arkusz(v,(0,0))
        if any(dist(na_arkusz(v,p),(xy[0]+p[0],xy[1]+p[1]))>1e-6 for p in ((1,0),(0,1))):
            raise ValueError('Niepotwierdzona translacja sceny: '+v.Name)
        b=obwiednia_z_geometrii(v)
        if b is None: raise ValueError('Brak obwiedni: '+v.Name)
        wid[v.Name]=przesun_prostokat(b,xy)
        _,dane,_=odczytaj_linie(v)
        linie={w.klucz:_narysowane(w,p,page.Document.getObject(w.klucz)) if dokladnie else przebieg(w,p) for w,p in dane}
        for d in wymiary_widoku(v):
            if d.Name in znane: raise ValueError('Wymiar między widokami: '+d.Name)
            znane.add(d.Name)
            przebiegi=linie.get(d.Name,()) or (_odnosnik(d) if dokladnie else ())
            dims.append(przesun_wymiar(WymiarArkusza(d.Name,v.Name,pole(opis_istniejacego(d),(float(d.X),float(d.Y))),przebiegi),xy))
    ocz={o.Name for o in page.Views if o.isDerivedFrom('TechDraw::DrawViewDimension')}
    if znane!=ocz or not wid: raise ValueError('Nie odczytano wszystkich wymiarów i widoków arkusza.')
    # Podpis przekroju lub szczegółu („Przekrój A–A”) leży pod obrysem rzutu;
    # wymiary i odnośniki nie mogą na niego wchodzić.
    tab=list(tab)
    for v in widoki_strony(page):
        if v.Name in wid and (v.isDerivedFrom('TechDraw::DrawViewSection') or v.isDerivedFrom('TechDraw::DrawViewDetail')):
            x0,x1,y0,y1=wid[v.Name]; sr=(x0+x1)/2; pol=max(22.,len(str(v.Label))*2.6)
            tab.append((sr-pol,sr+pol,y0-13.,y0-1.))
    tab=tuple(tab)
    from rt_gwint_operacji_cad import obwiednia_notatki, sprawdz_notatke
    from rt_plan_wymiarow import zawiera, przecina
    notatki=[o for o in page.Views if o.TypeId=='TechDraw::DrawViewAnnotation' and (getattr(o,'RTGwintDane','') or 'RTRelief' in o.PropertiesList)]
    tab=list(tab)
    for o in notatki:
        if 'RTRelief' in o.PropertiesList:
            from rt_moletowanie import sprawdz
            sprawdz(o)
        else:
            sprawdz_notatke(o)
        r=obwiednia_notatki(o)
        if not zawiera(g,r) or any(przecina(r,q) for q in tab):
            raise ValueError('Adnotacja poza wolnym obszarem arkusza: '+o.Name)
        tab.append(r)
    nazwy_notatek={o.Name for o in notatki}
    # Linie odniesienia (gwint, moletowanie) zajmują miejsce półki z tekstem.
    for o in page.Views:
        if o.TypeId=='TechDraw::DrawViewBalloon' and o.SourceView is not None:
            try:
                from rt_objasnienia_cad import obwiednia_balonu
                tab.append(obwiednia_balonu(o)); nazwy_notatek.add(o.Name)
            except (ValueError,RuntimeError,AttributeError) as e:
                raise ValueError('Nie odczytano położenia odnośnika: '+o.Name) from e
    if any(o.Name not in nazwy_notatek and not any(o.isDerivedFrom(t) for t in ('TechDraw::DrawProjGroup','TechDraw::DrawViewPart','TechDraw::DrawViewDimension')) for o in page.Views):
        raise ValueError('Arkusz zawiera elementy o nieznanej obwiedni.')
    return g,tuple(tab),wid,tuple(dims)


def diagnostyka(page):
    return audyt(*odczytaj(page,dokladnie=True))
