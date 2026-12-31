"""Barwy brył ustawione w FreeCAD, w kolejności brył rysowanych na planszy."""
SZARY = '#cccccc'     # domyślna barwa nowej bryły w FreeCAD


def _barwa(ob):
    """Obiekt z wyłączonym widokiem albo łącze bez własnej barwy pożycza ją od pierwowzoru."""
    vo = getattr(ob, 'ViewObject', None)
    wyglad = getattr(vo, 'ShapeAppearance', None)
    kolor = wyglad[0].DiffuseColor if wyglad else getattr(vo, 'ShapeColor', None)
    if kolor is None:
        zrodlo = getattr(ob, 'LinkedObject', None)
        return _barwa(zrodlo) if zrodlo is not None else SZARY
    return '#' + ''.join(f'{round(255 * float(c)):02x}' for c in kolor[:3])


def barwy_bryl(obiekty, ksztalty=None):
    """Kod barwy #rrggbb dla każdej figury części. Rzut numeruje całe obiekty, a widok rozłożony ich pojedyncze
    bryły; wtedy podaj też ksztalty, żeby barwa obiektu powtórzyła się dla każdej jego bryły."""
    from rt_duzy_model import zrodlo_pelne
    barwy = [_barwa(zrodlo_pelne(o)) for o in obiekty]
    if ksztalty is None:
        return tuple(barwy)
    return tuple(b for b, k in zip(barwy, ksztalty) for _ in k.Solids)
