"""Dopracowanie arkusza po automatycznym wymiarowaniu.

Kolejność ma znaczenie: najpierw wymiary (ze szkicu, położenia otworów)
i ewentualne dosunięcie rzutów do ramki, potem osie, na końcu odnośniki —
te ostatnie szukają wolnego miejsca między wszystkim, co już stoi na arkuszu.
"""
from rt_jezyk import tr
import FreeCAD as App


def linie_niewidoczne(strony):
    """Rzut z włączonymi liniami niewidocznymi, który ich nie pokazał, liczymy ponownie.

    TechDraw liczy HLR w tle; zmiana HardHidden w trakcie liczenia potrafi
    zostawić jeden rzut z wynikiem sprzed zmiany. Zwraca uwagi raportu.
    """
    from rt_izometria import pomocnicza
    from rt_proces_cad import gotowy
    from rt_warsztat import widoki_strony
    uwagi = []
    for page in strony:
        do_odswiezenia = [v for v in widoki_strony(page)
                          if getattr(v, 'HardHidden', False) and not pomocnicza(v) and not v.getHiddenEdges()]
        if not do_odswiezenia:
            continue
        for v in do_odswiezenia:
            v.touch()
        page.Document.recompute()
        try:
            gotowy(page)
        except RuntimeError as e:
            uwagi.append(str(e))
            continue
        naprawione = [v.Label for v in do_odswiezenia if v.getHiddenEdges()]
        if naprawione:
            uwagi.append(f'{page.Label}: przeliczono linie niewidoczne — {", ".join(naprawione)}.')
    return uwagi


def dopracuj(strony, obs, rozpoznania, nowe):
    """Wymiary ze szkiców, położenia otworów, osie, odnośniki gwintów, moletowania i faz."""
    from rt_dopasowanie_ramki_cad import dosun_arkusze
    from rt_bryla import ksztalt_globalny
    from rt_porzadek_cad import dopasuj_do_arkusza, uporzadkuj
    from rt_komplet_wymiarow_cad import wneki
    from rt_rowki import rowki
    from rt_objasnienia_cad import uzupelnij as objasnij
    from rt_osie_otworow_cad import osie_arkuszy
    from rt_wymiary_szkicu_cad import uzupelnij_wymiary
    wpusty = []
    if len(obs) == 1:
        ksztalt = ksztalt_globalny(obs[0])
        wpusty = [*rowki(ksztalt, rozpoznania[0]), *wneki(ksztalt)]   # ich łuki nie są osobnymi otworami
    uwagi, konieczne, bylo = [], set(), {o.Name for o in strony[0].Document.Objects} - set(nowe)

    def utworzone():
        return {o.Name for o in strony[0].Document.Objects} - bylo

    for krok in (lambda: uzupelnij_wymiary(strony, obs, rozpoznania, wpusty),
                 lambda: wymiary_czesci(strony, obs, rozpoznania, utworzone(), konieczne),
                 lambda: okregi(strony, utworzone()),   # skraca napis, więc przed układaniem linii wymiarowych
                 lambda: uporzadkuj(strony, utworzone(), konieczne),
                 lambda: dosun_arkusze(strony),
                 lambda: dopasuj_do_arkusza(strony, utworzone()),
                 lambda: dosun_arkusze(strony),
                 lambda: wiecej_miejsca(strony, utworzone()),
                 lambda: osie_arkuszy(strony, obs, rozpoznania),
                 lambda: linie_umowne(strony, obs, rozpoznania, utworzone()),
                 lambda: objasnij(strony, obs, rozpoznania, utworzone())):
        try:
            uwagi.extend(krok())
        except Exception as e:
            # Jeden krok nie może zablokować pozostałych; arkusz zostaje ważny.
            App.Console.PrintWarning(tr(f'Rysunek Techniczny: dopracowanie arkusza — {type(e).__name__}: {e}\n'))
            uwagi.append(f'Dopracowanie arkusza: {type(e).__name__}: {e}')
        uwagi.extend(przelicz(strony))
    return uwagi


def bez_kompletu(strony, obs):
    """Osie i gwint umowny na rysunku z samymi gabarytami. Bez nich część z gwintem wyglądałaby jak gładki wałek."""
    from rt_osie_otworow_cad import osie_arkuszy
    from rt_rozpoznanie_cech import rozpoznaj
    if len(obs) != 1 or len(obs[0].Shape.Solids) != 1:
        return []
    rozpoznania, uwagi = [rozpoznaj(obs[0])], []
    for krok in (lambda: osie_arkuszy(strony, obs, rozpoznania), lambda: linie_umowne(strony, obs, rozpoznania, set(), opisz=False)):
        uwagi += krok()
        uwagi += przelicz(strony)
    return uwagi


def okregi(strony, nowe):
    from rt_osie_otworow_cad import okregi_podzialowe
    from rt_polecenia import USTAWIENIA
    norma = App.ParamGet(USTAWIENIA).GetString('Norma', 'iso')
    for page in strony:
        okregi_podzialowe(page, nowe, norma)
    return []


def wiecej_miejsca(strony, nowe):
    from rt_wiecej_miejsca_cad import daj_miejsce
    return [opis for opis in (daj_miejsce(page, nowe) for page in strony) if opis]


def _rzuty_czesci(page, zrodlo):
    from rt_bryla import ten_sam
    from rt_warsztat import widoki_strony
    return [v for v in widoki_strony(page) if any(ten_sam(o, zrodlo) for o in (getattr(v, 'Source', ()) or ()))]


def wymiary_czesci(strony, obs, rozpoznania, nowe, konieczne):
    """Stopnie wałka, rowki, gwint. Tylko pojedyncza część: w zespole te wymiary należą do rysunków części."""
    from rt_wymiary_czesci_cad import uzupelnij
    if len(obs) != 1:
        return []
    page = strony[0]
    dodane, uwagi = uzupelnij(page, _rzuty_czesci(page, obs[0]), obs[0], rozpoznania[0], nowe)
    konieczne.update(dodane)
    return uwagi


def linie_umowne(strony, obs, rozpoznania, nowe, opisz=True):
    """Gwint według normy i zaokrąglone końce rowków. Opis gwintu stoi na wymiarze średnicy, więc bez kompletu go nie ma."""
    from rt_bryla import ksztalt_globalny
    from rt_gwint_zewnetrzny import gwint_obiektu, narysuj, oznacz
    from rt_porzadek_cad import konce_rowkow, otwory_na_walcu, ukryj_szwy
    from rt_rowki import rowki
    if len(obs) != 1:
        return []
    gwint, uwagi = gwint_obiektu(obs[0]), []
    ksztalt = ksztalt_globalny(obs[0])
    wpusty = rowki(ksztalt, rozpoznania[0])
    for page in strony:
        widoki = _rzuty_czesci(page, obs[0])
        konce_rowkow(widoki, wpusty)
        otwory_na_walcu(widoki, rozpoznania[0].cechy)
        ukryj_szwy(widoki, ksztalt)
        if gwint is not None:
            narysuj(page, widoki, gwint)
    if gwint is not None and opisz:
        uwagi += oznacz(strony[0], _rzuty_czesci(strony[0], obs[0]), gwint, nowe)
    return uwagi


def przelicz(strony):
    """Linie kosmetyczne i nowe wymiary oznaczają rzut jako zmieniony; następny krok
    odczytuje układ arkusza, więc czekamy na zakończenie przeliczenia."""
    from rt_proces_cad import gotowy
    uwagi = []
    for page in strony:
        page.Document.recompute()
        try:
            gotowy(page)
        except RuntimeError as e:
            uwagi.append(str(e))
    return uwagi
