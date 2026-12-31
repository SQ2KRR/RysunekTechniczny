"""Pytanie „czy na tej drodze jest materiał” zadawane siatce bryły zamiast samej bryle.

Przecięcie odcinka z bryłą o 600 ścianach trwa w OCCT 0,2 s, a przez siatkę ułamek milisekundy.
Kratka wentylacyjna z setką otworów liczyła się przez to minutę.
"""
DOKLADNOSC = .05      # mm: strzałka łuku siatki; promień kończymy zawsze dalej od ściany niż ten błąd


class Promienie:
    def __init__(self, ksztalt):
        import Mesh
        self.siatka = Mesh.Mesh(ksztalt.tessellate(DOKLADNOSC))

    def _odleglosci(self, poczatek, kierunek):
        trafienia = self.siatka.foraminate(tuple(poczatek), tuple(kierunek)).values()
        return [sum((a - b) * k for a, b, k in zip(p, poczatek, kierunek)) for p in trafienia]

    def wolna(self, poczatek, kierunek, od, do):
        """Czy między odległościami od i do od początku promień nie trafia w żadną ścianę."""
        return not any(od < t < do for t in self._odleglosci(poczatek, kierunek))

    def wyjscie(self, poczatek, kierunek, od=1e-3):
        """Odległość do pierwszej ściany, czyli grubość materiału za ścianą, na której leży początek. None: brak ściany."""
        return min((t for t in self._odleglosci(poczatek, kierunek) if t > od), default=None)
