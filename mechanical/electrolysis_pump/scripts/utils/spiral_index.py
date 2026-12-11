"""Spiral chip for the index finger. Geometry code is in spiral_chip.py;
only the parameters that differ from the Params defaults are set here."""
from .spiral_chip import Params, build


def params():
    return Params(
        nail_curvature_height=3.2,
        channel_w=1.4
    )


if __name__=='__main__':
    build(params(),'spiral_index')
