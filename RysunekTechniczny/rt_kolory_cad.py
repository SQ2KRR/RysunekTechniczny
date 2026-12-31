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


def barwy_bryl(obiekty, ksztalty):
    """Kod barwy #rrggbb dla każdej bryły każdego obiektu."""
    from rt_duzy_model import zrodlo_pelne
    return tuple(_barwa(zrodlo_pelne(o)) for o, k in zip(obiekty, ksztalty) for _ in k.Solids)
