"""Index and thumb serpentine chips with tip electrodes and a cuticle outlet."""
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
from shapely.geometry import LineString, box

from spiral_chip import (
    bottom_curve, floor_z, inset_face, lift, lifted_slab,
    make_body_and_cavity_space, make_outline, offset_curve, round_top,
    tall, tip_y, valve1_z, x_limits,
)
from spiral_index import params as index_params
from spiral_thumb import params as thumb_params


def layout(p, outline):
    """Route eight transverse passes from the cuticle to the tip reservoir."""
    cx = p.nail_w / 2
    radius = p.channel_w / 2
    pitch = p.channel_w + p.wall_th
    rows = [p.nail_l - 2.4 - i * pitch for i in range(8)]
    safe = outline.buffer(-(p.wall_th + radius + 0.35))
    path = [(cx, rows[0])]
    for i, (upper, lower) in enumerate(zip(rows, rows[1:])):
        # Both ends of the turn must lie inside the convex inset outline.
        left_upper, right_upper = x_limits(safe, upper)
        left_lower, right_lower = x_limits(safe, lower)
        x = min(right_upper, right_lower) if i % 2 == 0 else max(left_upper, left_lower)
        path.extend([(x, upper), (x, lower)])
    reservoir_end = rows[-1] - radius - p.wall_th
    # Carry the full last pass to the left side, allowing for the narrowing
    # outline where the valve enters the reservoir.
    valve_y = reservoir_end - 0.3
    left = max(x_limits(safe, rows[-1])[0], x_limits(safe, valve_y)[0])
    path.append((left, rows[-1]))
    return LineString(path), reservoir_end


def vertical_bore(x, y, z0, z1, diameter):
    return cq.Solid.makeCylinder(diameter / 2, z1 - z0, cq.Vector(x, y, z0))


def shared_volume(a, b):
    return sum(solid.Volume() for solid in a.intersect(b).Solids())


def make_chip(p):
    face, outline = make_outline(p)
    outer, space = make_body_and_cavity_space(p, face)
    path, reservoir_end = layout(p, outline)
    channel = tall(path.buffer(p.channel_w / 2, quad_segs=8), p).intersect(space)
    reservoir = tall(box(-1, tip_y(p) - 1, p.nail_w + 1, reservoir_end), p).intersect(space)
    for cavity in (channel, reservoir):
        if not cavity.isValid() or len(cavity.Solids()) != 1:
            raise RuntimeError('Expected one continuous solid for each cavity')

    sx, sy = path.coords[-1]
    vy = reservoir_end - 0.3
    vz = valve1_z(p, outer, sx, vy, sy)
    valve = cq.Solid.makeCylinder(
        p.valve1_diameter / 2, sy - vy, cq.Vector(sx, vy, vz), cq.Vector(0, 1, 0),
    )
    if any(shared_volume(valve, cavity) <= 1e-6 for cavity in (channel, reservoir)):
        raise RuntimeError('Valve does not connect the reservoir to the serpentine')

    def electrode_bore(x, y):
        local_floor = floor_z(y, p)
        z = lift(x, p)
        return vertical_bore(x, y, z + (local_floor + p.nail_h - p.wall_th) / 2,
                             z + p.nail_h + 1, p.electrode_diameter)

    ex, ey = path.coords[0]
    ez = lift(ex, p) + p.nail_h / 2
    outlet = cq.Solid.makeCylinder(
        p.valve2_diameter / 2, p.nail_l + 1 - ey,
        cq.Vector(ex, ey, ez), cq.Vector(0, 1, 0),
    )
    electrodes = [
        electrode_bore(p.nail_w / 2 + sign * p.electrode_distance / 2,
                       tip_y(p) + 1.8)
        for sign in (-1, 1)
    ]
    ports = [(outlet, channel)]
    ports.extend((electrode, reservoir) for electrode in electrodes)
    for bore, cavity in ports:
        if shared_volume(bore, cavity) <= 1e-6 or not bore.cut(outer).Solids():
            raise RuntimeError('Port does not open its cavity to the exterior')

    chip = outer.cut(channel, reservoir, valve, outlet, *electrodes).clean()
    return (*split_reservoir(p, chip, face, reservoir_end), path)


def split_reservoir(p, chip, face, reservoir_end):
    """Apply the detachable spiral's stepped lap joint at the +X tip corner."""
    overlap = 0.65
    glue_gap = 0.05
    seam_x = p.nail_w / 2
    seam_y = reservoir_end - 1.2
    tip = tip_y(p)

    def shell_region(inset):
        return tall(box(seam_x + inset, tip - 1, p.nail_w + 2, seam_y - inset), p)

    def midwall_envelope(depth):
        envelope = tall(inset_face(face, depth), p).intersect(
            lifted_slab(p, -4, p.nail_h - depth)
        )
        envelope = round_top(envelope, p.nail_h - depth, p.top_fillet - depth, p, depth)
        return envelope.intersect(
            tall(box(-1, tip + depth, p.nail_w + 1, p.nail_l + 1), p),
            lifted_slab(p, depth, p.nail_h * 2, offset_curve(bottom_curve(p), depth)),
        )

    socket = midwall_envelope((p.wall_th - glue_gap) / 2)
    tongue = midwall_envelope((p.wall_th + glue_gap) / 2)
    shell = chip.intersect(shell_region(0)).cut(
        socket.cut(shell_region(overlap + glue_gap))
    ).clean()
    main = chip.cut(shell_region(overlap), shell_region(-glue_gap).cut(tongue)).clean()
    if shared_volume(main, shell) > 1e-6:
        raise RuntimeError('The reservoir joint has interference')
    return main, shell


def check_channel(imported, path, p):
    for i in range(int(path.length) + 1):
        q = path.interpolate(i)
        z = (floor_z(q.y, p) + p.nail_h - p.wall_th) / 2 + lift(q.x, p)
        if imported.isInside(cq.Vector(q.x, q.y, z), 1e-4):
            raise RuntimeError(f'Blocked serpentine at ({q.x:.2f}, {q.y:.2f})')


def build(p, name):
    main, shell, path = make_chip(p)
    output = Path(__file__).resolve().parent.parent / 'output'
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as staging:
        for piece, suffix in ((main, ''), (shell, '_right_reservoir')):
            filename = Path(staging) / f'{name}{suffix}.step'
            if not piece.isValid() or len(piece.Solids()) != 1:
                raise RuntimeError(f'{filename.name} is not a single valid solid')
            cq.exporters.export(piece, str(filename))
            imported = cq.importers.importStep(str(filename)).val()
            if not imported.isValid() or len(imported.Solids()) != 1:
                raise RuntimeError(f'Reimported {filename.name} is not a single valid solid')
            if not suffix:
                check_channel(imported, path, p)
        for filename in Path(staging).glob('*.step'):
            target = output / filename.name
            filename.replace(target)
            print(f'STEP verified: {target}')


if __name__ == '__main__':
    build(index_params(), 'serpentine_tip_index')
    build(thumb_params(), 'serpentine_tip_thumb')
