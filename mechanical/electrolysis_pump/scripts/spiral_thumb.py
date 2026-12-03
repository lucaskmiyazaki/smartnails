"""Spiral chip for the thumb. Geometry code is in spiral_chip.py;
only the parameters that differ from the Params defaults are set here."""
from spiral_chip import Params, build

BASE=Params()
WIDTH=BASE.nail_w+2.0                # widest width, 2 mm wider than the default
SCALE=WIDTH/BASE.nail_curvature_width


def params():
    # Same curvature shape as the default, scaled to the wider nail.
    return Params(
        nail_w=WIDTH,
        nail_curvature_width=BASE.nail_curvature_width*SCALE,
        nail_curvature_height=BASE.nail_curvature_height*SCALE,
    )


if __name__=='__main__':
    build(params(),'spiral_thumb')
