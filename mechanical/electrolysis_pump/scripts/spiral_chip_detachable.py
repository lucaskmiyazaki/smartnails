"""Spiral chip with a removable rear-left reservoir shell.

The left shell is on the side opposite valve 1 (+X in spiral_chip).
The shell slides off toward the back (+Y). Both legs of the L-shaped
seam use a lap joint through the floor, roof, and side walls.
"""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq

from spiral_chip import (
    check_real_step,
    inset_face,
    lifted_slab,
    make_chip,
    make_outline,
    round_top,
    spiral_frame,
    tall,
)
from spiral_index import params as index_params
from spiral_thumb import params as thumb_params


DETACHABLE_DIMENSIONS = {"wall_th": 0.4, "nail_h": 3.4}


def make_detachable_chip(p, overlap=0.65, glue_gap=0.05):
    """Return (main body, left shell, path, outline), in assembled positions."""
    p = replace(p, **DETACHABLE_DIMENSIONS)
    if not 0 < glue_gap < min(overlap, p.wall_th / 2):
        raise ValueError("Glue gap must be smaller than the overlap and half the wall")

    chip, path, outline = make_chip(p)
    face, _ = make_outline(p)
    reservoir_y = spiral_frame(p, outline)[1]
    seam_x = p.nail_w / 2
    seam_y = reservoir_y + 1.2
    if seam_y + overlap + glue_gap >= p.nail_l - p.wall_th:
        raise ValueError("Reservoir is too short for the lap joint")

    def shell_region(inset):
        return cq.Solid.makeBox(
            p.nail_w + 2 - (seam_x + inset),
            p.nail_l + 5 - (seam_y + inset),
            chip.BoundingBox().zmax + 10,
            cq.Vector(seam_x + inset, seam_y + inset, -5),
        )

    def midwall_envelope(depth):
        # Use the original lifted roof and concentric top round so the ledge
        # follows the wall through the transitions from the roof to the sides.
        envelope = tall(inset_face(face, depth), p).intersect(
            lifted_slab(p, depth, p.nail_h - depth)
        )
        return round_top(envelope, p.nail_h - depth, p.top_fillet - depth, p, depth)

    socket = midwall_envelope((p.wall_th - glue_gap) / 2)
    tongue = midwall_envelope((p.wall_th + glue_gap) / 2)

    # The outer layer stays with the shell up to the visible seam. The inner
    # layer stays with the main body and projects under the shell on both legs.
    shell = chip.intersect(shell_region(0)).cut(
        socket.cut(shell_region(overlap + glue_gap))
    ).clean()
    outer_relief = shell_region(-glue_gap).cut(tongue)
    main = chip.cut(shell_region(overlap), outer_relief).clean()

    for label, piece in (("main body", main), ("left shell", shell)):
        if len(piece.Solids()) != 1 or not piece.isValid() or piece.Volume() <= 0:
            raise RuntimeError(f"Invalid {label}")
    if main.intersect(shell).Volume() > 1e-6:
        raise RuntimeError("The reservoir joint has interference")

    return main, shell, path, outline


def build(p, name, output_dir):
    """Verify the two STEP parts before writing them to the output directory."""
    p = replace(p, **DETACHABLE_DIMENSIONS)
    main, shell, path, outline = make_detachable_chip(p)
    parts = {"main": main, "left_reservoir": shell}
    with TemporaryDirectory() as temporary:
        staged = Path(temporary)
        for label, piece in parts.items():
            filename = staged / f"{name}_{label}.step"
            cq.exporters.export(piece, str(filename))
            if label == "main":
                check_real_step(filename, p, path, outline)
            else:
                imported = cq.importers.importStep(str(filename)).val()
                if len(imported.Solids()) != 1 or not imported.isValid():
                    raise RuntimeError("Reimported left reservoir is invalid")

        output_dir.mkdir(parents=True, exist_ok=True)
        for filename in sorted(staged.iterdir()):
            output = output_dir / filename.name
            output.write_bytes(filename.read_bytes())
            print(output)


if __name__ == "__main__":
    output_dir = Path(__file__).resolve().parent.parent / "output"
    build(index_params(), "spiral_index_detachable", output_dir)
    build(thumb_params(), "spiral_thumb_detachable", output_dir)
