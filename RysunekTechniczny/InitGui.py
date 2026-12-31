import FreeCADGui as Gui


class RysunekTechnicznyWorkbench(Gui.Workbench):
    # Aby środowisko pojawiło się na liście także przy usterce zasobów,
    # na etapie rejestracji potrzebne są jedynie FreeCADGui i biblioteka standardowa.
    MenuText = 'Rysunek Techniczny'
    ToolTip = 'Automatyczne rysunki wykonawcze na natywnym TechDraw'
    WersjaStudio = '2.4'

    def __init__(self):
        # FreeCAD kompiluje InitGui.py z pełną ścieżką. Globalne __file__
        # nie jest gwarantowane, a przy starcie z makra wskazuje inny plik.
        import os
        plik = type(self).__init__.__code__.co_filename
        self.katalog_studio = os.path.dirname(os.path.abspath(plik))
        type(self).Icon = os.path.join(self.katalog_studio, 'ikona.svg')
        self.wczytaj_pismo_asme()
        try:
            from rt_jezyk_wspolny import nazwa_z_dopiskiem
            type(self).MenuText = nazwa_z_dopiskiem(self.MenuText)
        except ImportError:
            pass   # Niepełna instalacja: sama nazwa wystarczy, żeby środowisko było na liście.

    def wczytaj_pismo_asme(self):
        """Zapisany rysunek ASME pokazuje .394 od razu po otwarciu pliku, zanim ktoś włączy to środowisko."""
        import glob
        import os
        try:
            from PySide import QtGui
            for plik in glob.glob(os.path.join(self.katalog_studio, 'czcionki', 'RysunekASME*.ttf')):
                QtGui.QFontDatabase.addApplicationFont(plik)
        except (ImportError, RuntimeError):
            pass   # bez kroju wymiar pokaże 0.394: wartość jest ta sama

    def Initialize(self):
        import FreeCADGui as Gui
        from rt_jezyk import przenies_dawny_wybor, tr
        from rt_jezyk_wspolny import dodaj_menu_jezyka
        przenies_dawny_wybor()
        from rt_informacje import PolecenieInformacji
        import rt_polecenia
        polecenia = rt_polecenia.rejestruj()
        from rt_panel_model import GRUPY, NATYWNE_WYMIARY
        from rt_bezpieczny_wymiar import rejestruj_natywne
        rejestruj_natywne(NATYWNE_WYMIARY)
        skroty=['RT_Nowy','RT_Gabaryty','RT_Okregi','RT_Wskaznik','RT_RozmiescArkusz','RT_Rzutowanie','RT_Kontrola']
        try:
            import rt_panel
            Gui.addCommand('RT_Panel',rt_panel.PoleceniePanelu())
            skroty.insert(0,'RT_Panel')
            self.appendMenu(self.MenuText,['RT_Panel'])
        except Exception as e:
            import FreeCAD as App
            App.Console.PrintWarning(tr('Panel niedostępny; zachowano klasyczne polecenia: '+str(e)+'\n'))
            skroty=polecenia
        Gui.addCommand('RT_Informacje', PolecenieInformacji())
        self.appendMenu(self.MenuText, ['RT_Informacje'])
        self.appendToolbar(tr('Rysunek techniczny'),skroty)
        dostepne=set(polecenia) | set(Gui.listCommands())
        for nazwa,grupa in GRUPY:
            ids=[i for i,_ in grupa if i in dostepne]
            if ids: self.appendMenu([self.MenuText,tr(nazwa)],ids)
        dodaj_menu_jezyka(self, self.MenuText)
        # Wczytanie TechDraw odświeża tłumaczenia FreeCAD, a FreeCAD 26.3 psuje wtedy w menu
        # polskie i rosyjskie litery. Ponowne zbudowanie menu przywraca napisy.
        from PySide import QtCore
        QtCore.QTimer.singleShot(0, self._odswiez_menu)

    @staticmethod
    def _odswiez_menu():
        import FreeCADGui as Gui
        Gui.activeWorkbench().reloadActive()

    def Activated(self):
        try:
            import rt_panel
            rt_panel.pokaz()
        except Exception as e:
            import FreeCAD as App
            from rt_jezyk import tr
            App.Console.PrintWarning(tr('Nie otwarto panelu; użyj menu Rysunek techniczny: '+str(e)+'\n'))

    def Deactivated(self):
        # Tryb Ø/R wskazaniem nie może zostać aktywny po zmianie środowiska pracy.
        import rt_wskaznik
        rt_wskaznik.zakoncz()
        import sys
        panel=sys.modules.get('rt_panel')
        if panel is not None: panel.ukryj()

    def GetClassName(self):
        return 'Gui::PythonWorkbench'


# W starszej wersji błędy zależności mogły zatrzymać wykonanie przed tym krokiem.
Gui.addWorkbench(RysunekTechnicznyWorkbench())

# Pisma są potrzebne także przy otwieraniu zapisanych arkuszy, zanim ktoś wybierze to środowisko.
# Rejestracja dziesięciu małych plików trwa kilka milisekund, więc nie opóźnia startu FreeCAD.
try:
    from rt_kreslarskie_1931 import rejestruj
    rejestruj()
except Exception as e:
    import FreeCAD as App
    from rt_jezyk import tr
    App.Console.PrintWarning(tr('Brak pisma kreślarskiego STUDIO: '+str(e)+'\n'))
