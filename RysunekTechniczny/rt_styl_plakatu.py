"""Ustawienia plakatu. Wszystkie odległości ozdób dotyczą papieru."""
import json
import re
from math import cos, sin, radians

from rt_cieniowanie_plakatu import CIENIE, SPOSOBY
from rt_tlo_modelu import RODZAJE

PALETY = {
    'Stal': ('#3879a7','#cf803d','#63847a','#957caf'),
    'Miedź': ('#c17241','#337b82','#dfb35d','#654c43'),
    'Zieleń': ('#337969','#bd9046','#577aa0','#aa5450'),
    'Karmin': ('#a83648','#40688d','#ce934d','#477774'),
    'Tytan': ('#72869a','#436174','#a7b5bf','#53686a'),
    'Indygo': ('#524ba0','#d58848','#467e94','#7f9872'),
    'Złoto': ('#c99a2e','#8a5a2b','#e6cf8a','#4d4637'),
    'Grafit': ('#4b525b','#d98c2b','#8b949e','#2c3138'),
    'Biel': ('#dfe4e9','#b9c3cc','#8fa3b5','#e9d9c2'),
    'Neon': ('#19c8d6','#ff3d8b','#b6f23c','#8a5bff'),
    'Pastel': ('#86b8d9','#f0a48f','#a9d3a0','#c9b2e4'),
    'Lata 70.': ('#d9672b','#f0b03c','#7a8b3a','#5b2f1c'),
    'Ocean': ('#1f7a8c','#f2a65a','#4fb0a5','#22577a'),
    'Las': ('#4c7a46','#b98b46','#8ba888','#33513a'),
    'Plakatowa': ('#d8342b','#1f5fa8','#f2b21b','#2f8f5b')}
Z_MODELU = 'Barwy z modelu'
BARWY = ('kolor','akcent','tusz','tlo','tlo2','napisy','plama')
# Nazwa w edytorze → rola typograficzna z rt_typografia_planszy.
KROJE = {'Kaligrafia':'plakat','Nowoczesne':'plakat_nowoczesne','Drukarskie':'plakat_drukarskie',
         'Kreślarskie':'plakat_kreslarskie','Maszynowe':'plakat_maszynowe'}
LISTY = dict(tryb=['Dotychczasowy','Automatyczny','Ręczny','Wyłączony'],
             paleta=list(PALETY)+[Z_MODELU,'Własna'], cieniowanie=SPOSOBY, podcien=CIENIE, tlo_modelu=RODZAJE, kroj=list(KROJE),
             motyw=['Klasyczny','Art déco','Techniczny','Botaniczny','Bez ozdób'],
             rama=['Podwójna','Pojedyncza','Potrójna','Gruba','Zaokrąglona','Ścięte rogi','Znaczniki narożne','Brak'],
             pola=['Dane i notatki','Własne pola','Bez dolnego pasa'],
             liczba=['1','2','3'], obrys=['Linia','Karta','Brak'])
ZAKRESY = dict(kat=(0,359,135), wysokosc=(5,90,35), cien=(0,100,52),
               polysk=(0,100,19), jasnosc=(40,160,100), krycie=(10,100,100),
               kontur=(0,250,100), grubosc=(30,230,100), pismo=(70,140,100), moc_tla=(5,100,70))
DOMYSLNE = {k:v[0] for k,v in LISTY.items()}
DOMYSLNE.update({k:v[2] for k,v in ZAKRESY.items()})
DOMYSLNE.update(podklad={},liczba='3', kolor='#3879a7', akcent='#cd793d', tusz='#293f51',
                tlo='#f4f1ea', tlo2='#d9d2c4', napisy='#23262b', plama='#e07a3f', przejscie=False,
                roza=True, pieczec=True, ornament=True, winieta=True, plamy=True)
for i in '123':
    DOMYSLNE['tytul'+i]=''
    DOMYSLNE['tekst'+i]=''


def ustawienia(dane):
    if isinstance(dane,str):
        try:
            dane=json.loads(dane)
        except ValueError:
            dane={}
    wynik=DOMYSLNE.copy()
    if not isinstance(dane,dict):
        return wynik
    for k,v in dane.items():
        if k not in wynik or type(v)!=type(wynik[k]):
            continue
        if k in LISTY and v not in LISTY[k]:
            continue
        if k in ZAKRESY:
            a,b,_=ZAKRESY[k]
            v=min(b,max(a,v))
        if k in BARWY and not re.fullmatch('#[0-9A-Fa-f]{6}',v):
            continue
        if k.startswith(('tytul','tekst')):
            v=''.join(c for c in v if c.isprintable() or c=='\n')[:60 if k.startswith('tytul') else 600]
        if k=='podklad' and v:
            from rt_podklad import ustawienia_papieru
            v=ustawienia_papieru(v)
        wynik[k]=v
    return wynik


def parametry(dane,papier,material):
    u=ustawienia(dane)
    if u['tryb']=='Automatyczny':
        u['paleta']={'sepia':'Zieleń','blueprint':'Miedź','grafit':'Indygo'}.get(papier,'Stal')
        for fragment,paleta in [('mied','Miedź'),('brąz','Miedź'),('mosiądz','Miedź'),('stal','Stal'),('alumin','Tytan'),('copper','Miedź'),('bronze','Miedź'),('brass','Miedź'),('steel','Stal'),('titan','Tytan')]:
            if fragment in str(material).lower():
                u['paleta']=paleta
                break
        u.update(kat=130,wysokosc=38,cien=62,polysk=32 if u['paleta'] in ('Miedź','Tytan','Stal') else 13,
                 krycie=100,jasnosc=104,kontur=75)
    if u['tryb']=='Wyłączony':
        u.update(motyw='Bez ozdób',rama='Brak',winieta=False,plamy=False,roza=False,pieczec=False,ornament=False)
    if u['tryb'] in ('Dotychczasowy','Wyłączony'):
        u['kontur']=100
    return u


def oswietlenie(u):
    kat,h=map(radians,(u['kat'],u['wysokosc']))
    swiatlo=(cos(kat)*cos(h),sin(kat)*cos(h),sin(h))
    kolory=u.get('_barwy_modelu') or PALETY.get(u['paleta'],(u['kolor'],u['akcent']))
    return swiatlo,tuple(tuple(bytes.fromhex(c[1:])) for c in kolory)


def _prostokat(w,h,d,r,barwa,g):
    return f'<rect x="{d:.3f}" y="{d:.3f}" width="{w-2*d:.3f}" height="{h-2*d:.3f}" rx="{r:.3f}" fill="none" stroke="{barwa}" stroke-width="{g:.3f}"/>'


def _gruba(w,h,k,barwa,g):
    return _prostokat(w,h,9.5*k,0,barwa,1.7*g)


def _zaokraglona(w,h,k,barwa,g):
    return _prostokat(w,h,9*k,9*k,barwa,.7*g)+_prostokat(w,h,11*k,7*k,barwa,.18*g)


def _sciete(w,h,k,barwa,g):
    def obrys(d,c):
        return (f'M{d+c:.3f} {d:.3f}H{w-d-c:.3f}L{w-d:.3f} {d+c:.3f}V{h-d-c:.3f}L{w-d-c:.3f} {h-d:.3f}'
                f'H{d+c:.3f}L{d:.3f} {h-d-c:.3f}V{d+c:.3f}Z')
    return ''.join(f'<path d="{obrys(d*k,c*k)}" fill="none" stroke="{barwa}" stroke-width="{s*g:.3f}"/>' for d,c,s in ((9,9,.6),(11,8.2,.18)))


def _narozne(w,h,k,barwa,g):
    d,b=9*k,16*k
    droga=''.join(f'M{x:.3f} {y+sy*b:.3f}V{y:.3f}H{x+sx*b:.3f}' for x,y,sx,sy in ((d,d,1,1),(w-d,d,-1,1),(d,h-d,1,-1),(w-d,h-d,-1,-1)))
    return f'<path d="{droga}" fill="none" stroke="{barwa}" stroke-width="{1.1*g:.3f}"/>'


OSOBNE_RAMY = {'Gruba':_gruba,'Zaokrąglona':_zaokraglona,'Ścięte rogi':_sciete,'Znaczniki narożne':_narozne}


def rama(p):
    u=p.stylizacja
    k=p.k
    linie=p.warstwy['ozdoby']
    if u['rama'] in OSOBNE_RAMY:
        linie.append(OSOBNE_RAMY[u['rama']](p.W,p.H,k,u['tusz'],k*u['grubosc']/100))
    liczba={'Pojedyncza':1,'Podwójna':2,'Potrójna':3}.get(u['rama'],0)
    if not liczba:
        return
    for i in range(liczba):
        d=(9+1.6*i)*k
        g=(.46 if i==0 else .16)*k*u['grubosc']/100
        linie.append(f'<rect x="{d}" y="{d}" width="{p.W-2*d}" height="{p.H-2*d}" fill="none" stroke="{u["tusz"]}" stroke-width="{g}"/>')
    wzory={
        'Art déco':'M0 16V0H16 M3 14V3H14 M6 12V6H12 M0 10L10 0 M0 7L7 0',
        'Techniczny':'M0 5H10 M5 0V10 M2 5A3 3 0 1 0 8 5A3 3 0 1 0 2 5 M0 13H4 M13 0V4',
        'Botaniczny':'M2 2Q4 14 17 10 Q7 9 2 2 M2 2Q14 4 10 17 Q9 7 2 2 M2 2Q12 4 14 14 Q4 12 2 2'}
    for x,y,a,b in [(0,0,1,1),(p.W,0,-1,1),(0,p.H,1,-1),(p.W,p.H,-1,-1)]:
        x+=a*9*k
        y+=b*9*k
        if u['motyw']=='Klasyczny':
            p.naroznik(x,y,a,b)
        elif u['motyw'] in wzory:
            linie.append(f'<path transform="translate({x} {y}) scale({a*k} {b*k})" d="{wzory[u["motyw"]]}" fill="none" stroke="{u["tusz"]}" stroke-width=".34"/>')


def pola(p,strefa):
    u=p.stylizacja
    x,y,w,h=strefa
    k=p.k
    ile=int(u['liczba'])
    szer=(w+4*k)/ile-4*k
    for i in range(ile):
        nr=str(i+1)
        lewo=x+i*(szer+4*k)
        if u['obrys']=='Karta':
            p.warstwy['ozdoby'].append(f'<rect x="{lewo}" y="{y}" width="{szer}" height="{h}" rx="{1.6*k}" fill="#ffffff" fill-opacity=".26" stroke="{u["tusz"]}" stroke-width="{.22*k}"/>')
        if u['obrys']=='Linia':
            p.linia((lewo,y+10*k),(lewo+szer,y+10*k))
        if u['tytul'+nr]:
            p.pisz(u['tytul'+nr],lewo+3*k,y+7*k,5.4*k,'naglowek',limit=szer-6*k)
        r=3.8*k*u['pismo']/100
        linie=[l for akapit in u['tekst'+nr].splitlines() for l in p.zawin(akapit,szer-6*k,r)]
        for j,l in enumerate(linie):
            dol=y+12*k+r*(1+j*1.35)
            if dol>y+h-2*k:
                p.uwagi.append('Pole '+nr+' jest za małe. Zmniejsz pismo lub skróć tekst.')
                break
            p.pisz(l,lewo+3*k,dol,r,limit=szer-6*k)
