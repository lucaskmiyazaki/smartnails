"""Shared bores and detachable reservoir joint geometry."""
import cadquery as cq
from shapely.geometry import box

from .spiral_chip import (
    ROOF_CUT_CLEARANCE, bottom_curve, cuticle_curve, inset_face, lifted_slab, offset_curve, round_top,
    round_side_shoulders, tall, tip_roof_clip, tip_y,
)


def vertical_bore(x, y, z0, z1, diameter):
    return cq.Solid.makeCylinder(diameter / 2, z1 - z0, cq.Vector(x, y, z0))


def shared_volume(a, b):
    return sum(solid.Volume() for solid in a.intersect(b).Solids())


def lap_joint(chip, shell_region, midwall_envelope, overlap, glue_gap, wall_th):
    """Split the chip into an outer shell and a main body with an inner ledge."""
    if not 0 < glue_gap < min(overlap, wall_th / 2):
        raise ValueError('Glue gap must be smaller than the overlap and half the wall')
    socket = midwall_envelope((wall_th - glue_gap) / 2)
    tongue = midwall_envelope((wall_th + glue_gap) / 2)
    shell = chip.intersect(shell_region(0)).cut(
        socket.cut(shell_region(overlap + glue_gap))
    ).clean()
    main = chip.cut(shell_region(overlap), shell_region(-glue_gap).cut(tongue)).clean()
    if shared_volume(main, shell) > 1e-6:
        raise RuntimeError('The reservoir joint has interference')
    return main, shell


def tapered_envelope(p, face):
    tip = tip_y(p)
    rear = cuticle_curve(p)
    def midwall_envelope(depth):
        envelope = tall(inset_face(face, depth), p).intersect(
            lifted_slab(p, -4, p.nail_h - depth)
        )
        envelope = round_top(envelope, p.nail_h - depth, p.top_fillet - depth, p, depth)
        envelope = envelope.intersect(
            tall(box(-1, tip + depth, p.nail_w + 1, p.nail_l + 1), p),
            lifted_slab(p, depth, p.nail_h * 2, offset_curve(bottom_curve(p), depth)),
        )
        if rear:
            envelope = envelope.intersect(lifted_slab(
                p, -4, p.nail_h - depth + ROOF_CUT_CLEARANCE, rear_roof=offset_curve(rear, -depth)
            )).clean()
        if p.tip_top_taper_l:
            envelope = envelope.intersect(tip_roof_clip(p,depth)).clean()
        return round_side_shoulders(envelope,p,depth)
    return midwall_envelope
