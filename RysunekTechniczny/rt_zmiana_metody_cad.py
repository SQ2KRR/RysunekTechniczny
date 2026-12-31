"""Zmiana metody rzutowania gotowego arkusza: Europa (pierwszy kąt) ↔ USA (trzeci kąt).

Rzuty się nie zmieniają, bo widok z góry jest w obu metodach tym samym widokiem.
Zmienia się miejsce na arkuszu i symbol w tabliczce, dlatego wymiary i ręczne
poprawki użytkownika zostają na swoich rzutach.
"""
from dataclasses import replace
import math
import os

import FreeCAD as App
import FreeCADGui as Gui

from rt_jezyk import tr
from rt_rzutowanie import METODY, NAZWY, nachodzi, odbicie, wystaje, z_arkusza, zmiesc, zsuniecie
from rt_zgodnosc import ustaw_enum


DOTYK_MM = 1.    # tyle pola napisów mogą się zetknąć, zanim oko zobaczy kolizję


def arkusz_w_oknie():
    """Zaznaczony arkusz albo ten, na który użytkownik właśnie patrzy; None, gdy nie ma żadnego."""
    from rt_wskaznik import widok_grafiki
    doc = App.ActiveDocument
    if doc is None:
        return None
    zaznaczone = [o for o in Gui.Selection.getSelection(doc.Name) if o.TypeId == 'TechDraw::DrawPage']
    if len(zaznaczone) == 1:
        return zaznaczone[0]
    for page in doc.Objects:
        if page.TypeId != 'TechDraw::DrawPage':
            continue
        widok = widok_grafiki(page)
        if widok is not None and widok.isVisible():
            return page
    return None


def grupy_rzutow(page):
    return [o for o in page.Views if o.isDerivedFrom('TechDraw::DrawProjGroup')]


def sprawdz(page, metoda):
    """Odmowa z przyczyną, zanim cokolwiek zmienimy."""
    from rt_szablony import rozpoznaj_szablon
    if len(grupy_rzutow(page)) != 1:
        raise ValueError('Zmiana rzutowania wymaga arkusza z jedną grupą rzutów.')
    if metoda == 'A' and rozpoznaj_szablon(page.Template.Template)[1] not in ('iso', 'warsztat'):
        raise ValueError('Rzutowanie amerykańskie jest dostępne w stylach ISO i warsztatowym.')
    if metoda == 'A' and 'Wlasciciel' in page.Template.EditableTexts:
        raise ValueError('Arkusz PN-EN jest z założenia europejski. Utwórz zwykły arkusz ISO.')


def blok(widok, page, odnosniki=True):
    """Rzut z wymiarami, odnośnikami i podpisem przekroju w mm arkusza."""
    from rt_audyt_ukladu import przesun_prostokat
    from rt_dodatkowe_cad import na_arkusz
    from rt_objasnienia_cad import obwiednia_balonu
    from rt_plan_wymiarow import obszar_napisu
    from rt_porzadek_cad import obszary_sladow
    from rt_warsztat import opis_istniejacego, wymiary_widoku
    from rt_wymiary import obwiednia_z_geometrii
    obrys = obwiednia_z_geometrii(widok)
    if obrys is None:
        raise ValueError('Rzut jeszcze się przelicza. Spróbuj ponownie za chwilę.')
    poczatek = na_arkusz(widok, (0, 0))
    czesci = [obrys, *(obszar_napisu(opis_istniejacego(d), (float(d.X), float(d.Y))) for d in wymiary_widoku(widok))]
    if widok.isDerivedFrom('TechDraw::DrawViewSection'):
        czesci.append((obrys[0], obrys[1], obrys[2] - 13, obrys[2]))
    elif widok.isDerivedFrom('TechDraw::DrawProjGroupItem'):
        czesci += obszary_sladow(widok)
    czesci = [przesun_prostokat(r, poczatek) for r in czesci]
    czesci += [obwiednia_balonu(b) for b in page.Views
               if odnosniki and b.TypeId == 'TechDraw::DrawViewBalloon' and getattr(b.SourceView, 'Name', '') == widok.Name]
    return poczatek, (min(r[0] for r in czesci), max(r[1] for r in czesci),
                      min(r[2] for r in czesci), max(r[3] for r in czesci))


def przesun(page, ruch, glowny):
    """Rzuty grupy mają współrzędne względem grupy, a przekroje i izometria względem arkusza."""
    grupa = grupy_rzutow(page)[0]
    nazwy_grupy = {v.Name for v in grupa.Views}
    gx, gy = ruch[glowny]
    grupa.X, grupa.Y = float(grupa.X) + gx, float(grupa.Y) + gy
    for v in grupa.Views:
        if v.Name != glowny:
            v.X, v.Y = float(v.X) + ruch[v.Name][0] - gx, float(v.Y) + ruch[v.Name][1] - gy
    for v in page.Views:
        if v.Name in ruch and v.Name not in nazwy_grupy:
            v.X, v.Y = float(v.X) + ruch[v.Name][0], float(v.Y) + ruch[v.Name][1]


def wymien_tabliczke(page, nowy_format=None, **zmiany):
    """Szablon z nowym symbolem rzutowania, jednostką albo formatem; wpisy użytkownika w tabliczce zostają."""
    from rt_szablony import rozpoznaj_szablon
    from rt_uklad import nazwa_formatu
    from rt_wyglad import domyslny, plik_szablonu
    from rt_wyglad_cad import katalog_szablonow, profil_arkusza
    fmt, styl, orientacja, tabliczka = rozpoznaj_szablon(page.Template.Template)
    wyglad = replace(profil_arkusza(page) or domyslny(styl), **zmiany)
    pola = dict(page.Template.EditableTexts)
    if nowy_format:
        fmt = nowy_format
        pola['Format'] = nazwa_formatu(fmt)
    page.Template.Template = plik_szablonu(katalog_szablonow(), fmt, orientacja == 'P', tabliczka, wyglad)
    page.Document.recompute()
    page.Template.EditableTexts = {**dict(page.Template.EditableTexts), **pola}
    if 'RTWyglad' not in page.PropertiesList:
        page.addProperty('App::PropertyString', 'RTWyglad', 'Rysunek techniczny', 'Ustawienia wyglądu arkusza')
    page.RTWyglad = wyglad.zapis()


def pomiary(page):
    return {d.Name: float(d.getRawValue()) for d in page.Views if d.isDerivedFrom('TechDraw::DrawViewDimension')}


def te_same(przed, po):
    return all(math.isclose(po[n], w, rel_tol=1e-6, abs_tol=1e-6) for n, w in przed.items())


def liczba_zaslonietych(page):
    from rt_audyt_ukladu_cad import diagnostyka
    from rt_odbior_wykonawczy import istotna_kolizja
    try:
        return sum(istotna_kolizja(k, b) for k, _, b in diagnostyka(page)['kolizje'])
    except (ValueError, RuntimeError):
        return 0   # arkusza, którego nie umiemy sprawdzić, nie poprawiamy, ale rzutowanie wolno zmienić


def _bloki(page, odnosniki=True):
    from rt_warsztat import widoki_strony
    dane = {v.Name: blok(v, page, odnosniki) for v in widoki_strony(page)}
    return {n: r for n, (_, r) in dane.items()}, {n: xy for n, (xy, _) in dane.items()}


def mieszcza_sie(page, bloki):
    """Czy rzuty razem z wymiarami stoją w ramce, obok tabliczki i nie wchodzą na siebie."""
    from rt_izometria import pomocnicza
    from rt_plan_wymiarow import przecina, zawiera
    from rt_skala_zlozona_cad import granice
    ramka, tabliczki = granice(page)
    zajete = [*tabliczki, *(bloki[v.Name] for v in page.Views if v.Name in bloki and pomocnicza(v))]
    same_rzuty = _bloki(page, odnosniki=False)[0]    # odnośnik wolno poprowadzić obok sąsiedniego rzutu
    if nachodzi(same_rzuty, dict.fromkeys(same_rzuty, (0., 0.))) > DOTYK_MM:
        return False
    return all(zawiera(ramka, r) and not any(przecina(r, t) for t in zajete if t is not r) for r in bloki.values())


def obrys(widok):
    """Sam rzut w mm arkusza, a przekrój razem z podpisem."""
    from rt_audyt_ukladu import przesun_prostokat
    from rt_dodatkowe_cad import na_arkusz
    from rt_wymiary import obwiednia_z_geometrii
    a, b, c, d = obwiednia_z_geometrii(widok)
    pod_spodem = 13 if widok.isDerivedFrom('TechDraw::DrawViewSection') else 0
    return przesun_prostokat((a, b, c - pod_spodem, d), na_arkusz(widok, (0, 0)))


def czytelny(page, zasloniete):
    """Rzuty mają własne miejsce, a zmiana nie zasłoniła kolejnych napisów. Prostokąty wymiarów mogą się przy tym
    stykać: rogi prostokąta bywają puste, więc samo ich zetknięcie nie znaczy, że arkusz jest za mały."""
    from rt_objasnienia_cad import obwiednia_balonu
    from rt_plan_wymiarow import zawiera
    from rt_skala_zlozona_cad import granice
    from rt_warsztat import widoki_strony
    ramka, tabliczki = granice(page)
    rzuty = {v.Name: obrys(v) for v in widoki_strony(page)}
    rzuty.update({f'tabliczka {i}': t for i, t in enumerate(tabliczki)})
    wymiary = _bloki(page, odnosniki=False)[0]
    odnosniki = [obwiednia_balonu(b) for b in page.Views if b.TypeId == 'TechDraw::DrawViewBalloon']
    return (all(zawiera(ramka, r) for r in odnosniki) and nachodzi(rzuty, dict.fromkeys(rzuty, (0., 0.))) <= DOTYK_MM
            and wystaje(wymiary, dict.fromkeys(wymiary, (0., 0.)), ramka) <= DOTYK_MM
            and liczba_zaslonietych(page) <= zasloniete)


def uwaga_o_miejscu(page, zasloniete=0):
    """Zdanie dla użytkownika, gdy po zmianie układu arkusz okazał się za mały; inaczej pusty tekst.
    zasloniete: ile napisów było zasłoniętych przed zmianą."""
    if mieszcza_sie(page, _bloki(page)[0]) or czytelny(page, zasloniete):
        return ''
    return 'Ten arkusz jest za mały na nowy układ: rzuty lub wymiary wchodzą na siebie albo na tabliczkę. Utwórz rysunek od nowa, a dodatek dobierze arkusz i skalę.'


def upakuj(page):
    """Zsuwa rzuty do siebie, gdy razem z wymiarami wychodzą poza ramkę, na tabliczkę albo na izometrię. Zwraca True po zmianie."""
    from rt_skala_zlozona_cad import granice
    grupy = grupy_rzutow(page)
    if len(grupy) != 1:
        return False
    if mieszcza_sie(page, _bloki(page)[0]):
        return False
    ramka, tabliczki = granice(page)
    glowny = grupy[0].Anchor.Name
    same_rzuty, proby = _bloki(page, odnosniki=False)[0], []

    def klopot(ruch):
        return wystaje(same_rzuty, ruch, ramka) + nachodzi(same_rzuty, ruch)
    # Długi odnośnik potrafi stanąć nad sąsiednim rzutem i sam znajdzie nowe miejsce, więc druga próba go pomija.
    for nr, odnosniki in enumerate((True, False)):
        bloki, poczatki = _bloki(page, odnosniki)
        ruch = zmiesc(zsuniecie(bloki, poczatki, glowny), bloki, poczatki, glowny, ramka, tabliczki)
        proby.append((klopot(ruch), nr, ruch))
    najlepsza = min(proby, key=lambda p: p[:2])
    # Rzut wypchnięty za ramkę jest gorszy od ciasnego, dlatego nieudane zsunięcie zostawia arkusz w spokoju.
    if najlepsza[0] > klopot(dict.fromkeys(same_rzuty, (0., 0.))):
        return False
    przesun(page, najlepsza[2], glowny)
    page.Document.recompute()
    return True


def popraw_wymiary(page, wycentruj=False):
    """Na ciasnym arkuszu odbite rzuty potrafią wejść na wymiary; wtedy wymiary szukają nowego miejsca.
    wycentruj: po zmianie normy pasy mają inną szerokość, więc przesuwa się cały rysunek razem z izometrią."""
    from rt_dopasowanie_ramki_cad import dosun_do_ramki, wycentruj_kompozycje
    from rt_objasnienia_cad import odsun_odnosniki
    from rt_porzadek_cad import ustaw_pasy, ustaw_srednice
    from rt_proces_cad import gotowy
    from rt_rowki_pochyle_cad import ustaw_katy
    nazwy = set(pomiary(page))
    kroki = [lambda: ustaw_pasy(page, nazwy, na_arkuszu=False), lambda: dosun_do_ramki(page), lambda: ustaw_pasy(page, nazwy)]
    if wycentruj:
        kroki[1] = lambda: wycentruj_kompozycje(page, transakcja=False) or dosun_do_ramki(page, razem=True)
        kroki.insert(2, lambda: upakuj(page))
        kroki += [lambda: dosun_do_ramki(page, razem=True), lambda: upakuj(page),
                  lambda: ustaw_katy(page, nazwy), lambda: ustaw_srednice(page, nazwy), lambda: odsun_odnosniki(page)]
    for krok in kroki:
        krok()
        gotowy(page)


def zmien(page, metoda):
    """Zwraca True, gdy arkusz zmieniono, a False, gdy ma już tę metodę. Jeden krok cofania."""
    from rt_dodatkowe_cad import otworz
    from rt_proces_cad import gotowy
    from rt_skala_zlozona_cad import granice
    if z_arkusza(page) == metoda:
        return False
    sprawdz(page, metoda)
    grupa = grupy_rzutow(page)[0]
    glowny = grupa.Anchor.Name
    # Tuż po otwarciu pliku wymiary mają wartość zero; taki odczyt nie nadaje się do porównania.
    gotowy(page, warunek=lambda: all(pomiary(page).values()))
    bloki, poczatki = _bloki(page)
    ruch = zmiesc(odbicie(bloki, poczatki, glowny), bloki, poczatki, glowny, *granice(page))
    przed, zakryte = pomiary(page), liczba_zaslonietych(page)
    doc = page.Document
    doc.openTransaction(tr('Zmiana rzutowania'))
    try:
        grupa.AutoDistribute = False
        ustaw_enum(grupa, 'ProjectionType', METODY[metoda])
        if 'ProjectionType' in page.PropertiesList:
            ustaw_enum(page, 'ProjectionType', METODY[metoda])
        przesun(page, ruch, glowny)
        wymien_tabliczke(page, metoda=metoda)
        doc.recompute()
        # Rzuty liczą się w tle; do tego czasu wymiar potrafi zwrócić zero.
        gotowy(page, warunek=lambda: te_same(przed, pomiary(page)))
        otworz(page)
        if liczba_zaslonietych(page) > zakryte:
            popraw_wymiary(page)
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction()
        raise
    otworz(page)
    return True


def opis_zmiany(page, metoda):
    """Komunikat dla użytkownika razem z wynikiem kontroli układu po zmianie."""
    from rt_kontrola_rzutow_cad import uwagi_koncowe
    zasloniete = [u for u in uwagi_koncowe(page) if 'zasłonięty' in u]
    return ' '.join([tr(f'Rzutowanie arkusza: {NAZWY[metoda]}. Wymiary bez zmian, Ctrl+Z cofa.'), *map(tr, zasloniete)])


class ZmienRzutowanie:
    def GetResources(self):
        return {'CmdType': 'AlterDoc', 'MenuText': tr('Rzutowanie: Europa ↔ USA'),
                'ToolTip': tr('Przełącz otwarty arkusz między pierwszym kątem (Europa, Polska) a trzecim kątem (USA). '
                              'Zmienia położenie rzutów i symbol w tabliczce. Wymiary zostają bez zmian.'),
                'Pixmap': os.path.join(os.path.dirname(__file__), 'ikona_rzutowanie.svg')}

    def IsActive(self):
        return App.ActiveDocument is not None

    def Activated(self):
        from rt_wymiary import komunikat
        try:
            page = arkusz_w_oknie()
            if page is None:
                raise ValueError('Otwórz rysunek albo zaznacz arkusz w drzewie.')
            metoda = 'E' if z_arkusza(page) == 'A' else 'A'
            zmien(page, metoda)
            powiadom_panel(page, metoda)
        except Exception as e:
            komunikat('Rzutowanie: Europa ↔ USA', e)


def powiadom_panel(page, metoda):
    import rt_panel
    if rt_panel._panel is not None:
        rt_panel._panel.przyjmij_metode(metoda, opis_zmiany(page, metoda))
