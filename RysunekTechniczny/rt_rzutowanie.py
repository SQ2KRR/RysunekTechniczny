"""Konwencja rzutowania; zmiana położenia widoków nie zmienia ich kierunku."""
METODY={'E':'First angle','A':'Third angle'}
NAZWY={'E':'europejskie (pierwszy kąt)','A':'amerykańskie (trzeci kąt)'}
# Kraje, w których zwyczajowo rysuje się trzecim kątem. Gdzie indziej domyślna jest metoda europejska.
KRAJE_TRZECIEGO_KATA={'US','CA'}
WYROWNANIE_MM=.5
ODDECH_MM=2.
KROK_MM=2.
KROK_GRUPY_MM=10.   # przestawianie powiązanych rzutów razem; za każdym razem trzeba na nowo ułożyć resztę
ZSUNIETE_MM=5.   # między wymiarami sąsiednich rzutów, gdy na arkuszu brakuje miejsca

def domyslna_metoda(ustawienia_regionu):
    """'en_US' → 'A', 'pl_PL' → 'E'. Dotyczy tylko osoby, która jeszcze nic nie wybrała."""
    kraj=str(ustawienia_regionu).replace('-','_').rpartition('_')[2].upper()
    return 'A' if kraj in KRAJE_TRZECIEGO_KATA else 'E'

def znak(metoda):
    if metoda not in METODY: raise ValueError('Nieznana metoda rzutowania.')
    return 1 if metoda=='E' else -1

def plan_metody(plan, metoda):
    """Plan wejściowy pierwszego kąta. Odbicie położeń, nigdy geometrii.
    Oś odbicia przechodzi przez środek użytecznej części arkusza, bez tabliczki.
    """
    if znak(metoda)==1: return dict(plan)
    from rt_uklad import STYLE, rozmiar_tabliczki
    l,r,t,b=STYLE[plan['styl']]; h=plan['wysokosc']; w=plan['szerokosc']
    xsum=l+w-r; ysum=b+rozmiar_tabliczki(plan['styl'])[1]+h-t
    wynik=dict(plan)
    for k in ('x','sx'): wynik[k]=xsum-plan[k]
    for k in ('y','sy'): wynik[k]=ysum-plan[k]
    return wynik

def z_arkusza(page):
    grupy=[o for o in page.Views if o.isDerivedFrom('TechDraw::DrawProjGroup')]
    opcje={str(o.ProjectionType).capitalize() for o in grupy}
    if not opcje: return 'E'
    if len(opcje)!=1: raise ValueError('Arkusz zawiera grupy różnych metod rzutowania.')
    wartosc=opcje.pop()
    if wartosc not in METODY.values(): raise ValueError('Nierozpoznana metoda rzutowania: '+wartosc)
    return next(k for k,v in METODY.items() if v==wartosc)


def _suma(prostokaty):
    return (min(r[0] for r in prostokaty),max(r[1] for r in prostokaty),
            min(r[2] for r in prostokaty),max(r[3] for r in prostokaty))

def _przesuniety(r,d):
    return r[0]+d[0],r[1]+d[0],r[2]+d[1],r[3]+d[1]

def linie_rzutowania(poczatki,glowny):
    """Rzuty na wspólnej linii z głównym: ([w kolumnie], [w wierszu]), bez głównego."""
    return tuple([n for n,xy in poczatki.items() if n!=glowny and abs(xy[os]-poczatki[glowny][os])<=WYROWNANIE_MM]
                 for os in (0,1))

def odbicie(bloki, poczatki, glowny):
    """Przesunięcia rzutów przy zmianie metody: {nazwa: (dx, dy)}.

    Blok to rzut razem z wymiarami. Odbijamy położenia bloków względem środka kompozycji.
    Rzuty na wspólnej linii z głównym muszą na niej zostać (to istota rzutowania), dlatego
    w poprzek tej linii przesuwają się razem, a wzdłuż niej odsuwają, aż wymiary się zmieszczą.
    """
    calosc=_suma(bloki.values())
    linie=linie_rzutowania(poczatki,glowny)
    ruch={n:[0.,0.] for n in bloki}
    for os in (0,1):
        razem=[glowny,*linie[os]]
        for n in bloki:
            r=_suma([bloki[k] for k in razem]) if n in razem else bloki[n]
            ruch[n][os]=calosc[2*os]+calosc[2*os+1]-r[2*os]-r[2*os+1]
    for os,nazwy in enumerate(linie): _rozsun(ruch,bloki,glowny,nazwy,1-os)
    return {n:tuple(d) for n,d in ruch.items()}

def zsuniecie(bloki, poczatki, glowny):
    """Przesunięcia, po których powiązane rzuty stoją przy głównym najbliżej, jak pozwalają wymiary."""
    ruch={n:[0.,0.] for n in bloki}
    for os,nazwy in enumerate(linie_rzutowania(poczatki,glowny)): _rozsun(ruch,bloki,glowny,nazwy,1-os,ZSUNIETE_MM)
    return {n:tuple(d) for n,d in ruch.items()}

def wystaje(bloki, ruch, ramka):
    """Ile milimetrów rzutów z wymiarami wychodzi po przesunięciu poza ramkę."""
    razem=0.
    for n,r in bloki.items():
        a,b,c,d=_przesuniety(r,ruch[n])
        razem+=max(0.,ramka[0]-a)+max(0.,b-ramka[1])+max(0.,ramka[2]-c)+max(0.,d-ramka[3])
    return razem

def nachodzi(bloki, ruch):
    """Ile milimetrów rzuty z wymiarami wchodzą na siebie po przesunięciu; zero, gdy każdy ma własne miejsce."""
    rzuty=[_przesuniety(r,ruch[n]) for n,r in bloki.items()]
    return sum(max(0.,min(min(p[1],q[1])-max(p[0],q[0]),min(p[3],q[3])-max(p[2],q[2]))) for i,p in enumerate(rzuty) for q in rzuty[i+1:])

def _rozsun(ruch,bloki,glowny,nazwy,os,na_styk=None):
    """Odsuwa rzuty od głównego wzdłuż osi, po kolei od najbliższego. na_styk: odstęp, do którego także dosuwa."""
    def zakres(n): return tuple(z+ruch[n][os] for z in bloki[n][2*os:2*os+2])
    def srodek(n): return sum(zakres(n))/2
    s0=srodek(glowny)
    for strona in (1,-1):
        granica=zakres(glowny)[strona>0]
        for n in sorted((n for n in nazwy if (srodek(n)-s0)*strona>0),key=lambda n:abs(srodek(n)-s0)):
            brak=strona*(granica-zakres(n)[strona<0])+(ODDECH_MM if na_styk is None else na_styk)
            if brak>0 or na_styk is not None: ruch[n][os]+=strona*brak
            granica=zakres(n)[strona>0]

def _miejsca(rzuty,ramka,pasuje,krok=KROK_MM):
    """Wspólne przesunięcia, przy których każdy rzut się mieści, od najmniejszego.

    Rzuty tworzą zwykle literę L, której wcięcie obejmuje tabliczkę, dlatego sprawdzamy je
    osobno, a nie ich wspólny prostokąt. Siatka 2 mm wystarcza dla oka i jest szybka.
    """
    a,b,c,d=_suma(rzuty)
    def kroki(od,do): return [0.,*(od+i*krok for i in range(int((do-od)/krok)+1))] if do>=od else []
    kandydaci=[(x,y) for x in kroki(ramka[0]-a,ramka[1]-b) for y in kroki(ramka[2]-c,ramka[3]-d)]
    return (k for k in sorted(kandydaci,key=lambda k:k[0]**2+k[1]**2) if all(pasuje(_przesuniety(r,k)) for r in rzuty))

def zmiesc(ruch, bloki, poczatki, glowny, ramka, tabliczki):
    """Mieści odbite rzuty w ramce i obok tabliczki.

    Rzuty powiązane liniami rzutowania jadą razem. Izometria i przekroje poza tymi liniami
    mogą stanąć gdziekolwiek, więc szukają najbliższego wolnego miejsca. Gdy któryś go nie ma,
    powiązane rzuty ustępują mu razem. Czego nadal nie da się zmieścić, zostaje na odbitym
    miejscu, a kontrola układu to zgłosi.
    """
    from rt_dodatkowe_widoki import miesci, powieksz
    powiazane=[glowny,*(n for l in linie_rzutowania(poczatki,glowny) for n in l)]
    zajete=[powieksz(t,ODDECH_MM) for t in tabliczki]
    def miejsca(nazwy,stan,przeszkody,krok=KROK_MM):
        return _miejsca([_przesuniety(bloki[n],stan[n]) for n in nazwy],ramka,lambda r:miesci(r,ramka,przeszkody),krok)
    def dosun(nazwy,stan,d):
        return {**stan,**{n:(stan[n][0]+d[0],stan[n][1]+d[1]) for n in nazwy}}
    def uloz(d):
        """(liczba rzutów bez miejsca, przesunięcia), gdy powiązane rzuty odjadą o d."""
        stan,gotowe,bez_miejsca=dosun(powiazane,ruch,d),list(powiazane),0
        for n in (n for n in bloki if n not in powiazane):
            m=next(miejsca([n],stan,[*zajete,*(_przesuniety(bloki[k],stan[k]) for k in gotowe)]),None)
            if m is None: bez_miejsca+=1
            else: stan=dosun([n],stan,m)
            gotowe.append(n)
        return bez_miejsca,stan
    najlepszy=uloz(next(miejsca(powiazane,ruch,zajete),(0.,0.)))
    for d in miejsca(powiazane,ruch,zajete,KROK_GRUPY_MM) if najlepszy[0] else ():
        najlepszy=min(najlepszy,uloz(d),key=lambda p:p[0])
        if not najlepszy[0]: break
    return najlepszy[1]
