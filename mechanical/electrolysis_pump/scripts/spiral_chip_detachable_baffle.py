"""Detachable spiral chip with a two-segment longitudinal reservoir baffle."""
from dataclasses import replace
from pathlib import Path

import cadquery as cq
from shapely.geometry import box

from spiral_chip import (
    check_real_step, inset_face, lifted_slab, make_outline, round_top,
    spiral_frame, tall,
)
from spiral_chip_detachable import (
    DETACHABLE_DIMENSIONS, index_params, make_detachable_chip, thumb_params,
)


def add_baffle(main, p, path, outline, gap=0.65):
    """Fuse two floor-to-roof segments, with a gap at each end and between them."""
    valve_x = path[0][0]
    electrode_x = min(
        (p.nail_w / 2 + sign * p.electrode_distance / 2 for sign in (-1, 1)),
        key=lambda x: abs(x - valve_x),
    )
    x = (valve_x + electrode_x) / 2
    half = p.wall_th / 2
    if abs(x - valve_x) <= half + p.valve1_diameter / 2:
        raise ValueError("Baffle intersects the valve")
    if abs(x - electrode_x) <= half + p.electrode_diameter / 2:
        raise ValueError("Baffle intersects the electrode bore")

    _, front, *_, reservoir = spiral_frame(p, outline)
    # Find the rear edge across the entire rib width.
    rear = min(
        reservoir.intersection(box(edge - 1e-4, front, edge + 1e-4, p.nail_l)).bounds[3]
        for edge in (x - half, x + half)
    )
    length = (rear - front - 3 * gap) / 2
    if gap <= 0 or length <= 0:
        raise ValueError("Reservoir is too short for two baffle segments and three gaps")

    # Extend slightly into the reservoir floor and roof for a solid union.
    face, _ = make_outline(p)
    depth = p.wall_th - 0.05
    envelope = tall(inset_face(face, depth), p).intersect(
        lifted_slab(p, depth, p.nail_h - depth)
    )
    envelope = round_top(envelope, p.nail_h - depth, p.top_fillet - depth, p, depth)
    ribs = []
    for start in (front + gap, front + 2 * gap + length):
        mask = tall(box(x - half, start, x + half, start + length), p)
        ribs.append(envelope.intersect(mask))

    baffled = main.fuse(*ribs).clean()
    if not baffled.isValid() or len(baffled.Solids()) != 1:
        raise RuntimeError("Baffle did not join into one valid main body")
    return baffled


def export_baffled(main, shell, p, path, outline, name, output_dir):
    main = add_baffle(main, p, path, outline)
    if main.intersect(shell).Volume() > 1e-6:
        raise RuntimeError("The baffle interferes with the detachable shell")
    output_dir.mkdir(parents=True, exist_ok=True)
    main_path = output_dir / f"{name}_main.step"
    shell_path = output_dir / f"{name}_left_reservoir.step"
    cq.exporters.export(main, str(main_path))
    check_real_step(main_path, p, path, outline)
    cq.exporters.export(shell, str(shell_path))
    reimported = cq.importers.importStep(str(shell_path)).val()
    if not reimported.isValid() or len(reimported.Solids()) != 1:
        raise RuntimeError("Reimported reservoir shell is invalid")
    print(main_path)
    print(shell_path)


if __name__ == "__main__":
    output_dir = Path(__file__).resolve().parent.parent / "output"
    for name, params in (("index", index_params), ("thumb", thumb_params)):
        p = replace(params(), **DETACHABLE_DIMENSIONS)
        main, shell, path, outline = make_detachable_chip(p)
        export_baffled(
            main, shell, p, path, outline, f"spiral_{name}_detachable_baffle", output_dir
        )
