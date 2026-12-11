"""Composable CAD generator for the electrolysis pump."""
from dataclasses import replace
from pathlib import Path

import cadquery as cq
from shapely.affinity import scale, translate
from shapely.geometry import LineString, box

from utils.chip_geometry import lap_joint, shared_volume, tapered_envelope, vertical_bore
from utils.spiral_chip import (
    back_electrodes, floor_z, lift, lifted_slab, make_body_and_cavity_space,
    make_channel_polygon, make_front_path, make_outline, make_spiral_path,
    tall, tip_y, valve1_z, x_limits,
)
from utils.spiral_index import params as index_params
from utils.spiral_thumb import params as thumb_params


def serpentine_path(p, outline, loops):
    """Return the channel from lateral reservoir valve to centered end outlet."""
    r = p.channel_w / 2
    pitch = p.channel_w + p.wall_th
    boundary = p.nail_l - p.wall_th - p.reservoir_w
    first = boundary - p.wall_th - r
    last = tip_y(p) + max(1.8, p.wall_th + r + 0.45)
    if loops is None:
        loops = int((first - last + pitch) / (2 * pitch))
    if not isinstance(loops, int) or loops < 1:
        raise ValueError('loop_n must be a positive integer that fits the body')
    spacing = (first - last) / (2 * loops - 1)
    if spacing < pitch - 1e-8:
        raise ValueError('Requested serpentine loops do not fit')
    rows = [first - i * spacing for i in range(2 * loops)]
    safe = outline.buffer(-(p.wall_th + r + 0.35))
    valve_left = max(x_limits(safe, y)[0] for y in (first, boundary + 0.3))
    points = [(valve_left, first)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        left_a, right_a = x_limits(safe, a)
        left_b, right_b = x_limits(safe, b)
        x = min(right_a, right_b) if i % 2 == 0 else max(left_a, left_b)
        points.extend(((x, a), (x, b)))
    points.append((p.nail_w / 2, rows[-1]))
    return points, boundary


def flat_envelope(p, depth):
    return cq.Solid.makeBox(
        p.nail_w - 2 * depth, p.nail_l - tip_y(p) - 2 * depth,
        p.nail_h - 2 * depth, cq.Vector(depth, tip_y(p) + depth, depth),
    )


def build_chip(shape='index', channel_shape='serpentine', inverse=False,
               detachable=False, baffle=False, *, loop_n=None, overlap=0.65,
               glue_gap=0.05, baffle_gap=0.65, with_volumes=False, **overrides):
    """Return (main, reservoir_shell) as CadQuery solids in assembled coordinates.

    The second item is None for a one-piece chip. Dimensions in overrides
    are keyword fields of spiral_chip.Params. Flat is a rectangular slab.
    With with_volumes=True, append a dict of cavity volumes in mm³.
    """
    if shape not in ('index', 'thumb', 'flat'):
        raise ValueError("shape must be 'index', 'thumb', or 'flat'")
    if channel_shape not in ('serpentine', 'spiral'):
        raise ValueError("channel_shape must be 'serpentine' or 'spiral'")
    flat = shape == 'flat'
    defaults = dict(nail_h=3.3, wall_th=0.4, tip_h=1.5, top_fillet=1.4)
    if flat:
        defaults.update(nail_curvature_height=0, top_fillet=0)
    p = replace((thumb_params if shape == 'thumb' else index_params)(),
                **(defaults | overrides))
    if not 0 < 2 * p.wall_th < p.nail_h or not 0 < p.tip_h <= p.nail_h:
        raise ValueError('Invalid wall, body, or tip thickness')
    tip = tip_y(p)
    if flat:
        outline = box(0, tip, p.nail_w, p.nail_l)

        def envelope(depth):
            return flat_envelope(p, depth)

        outer, space = envelope(0), envelope(p.wall_th)
    else:
        face, outline = make_outline(p)
        outer, space = make_body_and_cavity_space(p, face)
        envelope = tapered_envelope(p, face)

    # Route in coordinates with the reservoir at +Y, then reflect the
    # layout through the chip midpoint for the tip-reservoir version.
    sign = -1 if inverse else 1
    midpoint = (p.nail_l + tip) / 2

    def y_actual(y):
        return midpoint + sign * (y - midpoint)

    def region(x0, y0, x1, y1):
        a, b = sorted((y_actual(y0), y_actual(y1)))
        return tall(box(x0, a, x1, b), p)

    routing_outline = (translate(scale(outline, yfact=-1, origin=(0, 0)),
                                 yoff=2 * midpoint) if inverse else outline)
    spiral = channel_shape == 'spiral'
    if spiral:
        points, boundary = make_spiral_path(p, routing_outline)
    else:
        points, boundary = serpentine_path(p, routing_outline, loop_n)
    refill_xy = None
    if spiral and not inverse:
        if p.hole_diameter > p.channel_w:
            raise ValueError('hole_diameter must not exceed channel_w')
        channel_outline = make_channel_polygon(p, outline, points)
        _, _, refill_xy = make_front_path(p, outline)
    else:
        path = LineString([(x, y_actual(y)) for x, y in points])
        channel_outline = path.buffer(p.channel_w / 2, quad_segs=8)
    channel = tall(channel_outline, p).intersect(space)
    reservoir_outline = routing_outline.buffer(-p.wall_th).intersection(
        box(-1, boundary, p.nail_w + 1, p.nail_l + 1)
    )
    reservoir = region(-1, boundary, p.nail_w + 1, p.nail_l + 1).intersect(space)

    def floor(y):
        return p.wall_th if flat else floor_z(y, p)

    def arch(x):
        return 0 if flat else lift(x, p)

    def y_bore(x, start, end, z, diameter):
        return cq.Solid.makeCylinder(
            diameter / 2, abs(end - start), cq.Vector(x, y_actual(start), z),
            cq.Vector(0, sign if end > start else -sign, 0),
        )

    sx, sy = points[0]
    ex, ey = points[-1]
    ceiling = p.nail_h - p.wall_th
    gallery = None
    if spiral and inverse:
        # The rear outlet crosses the spiral above it with a full wall
        # between the bores. Only the spiral endpoint joins the gallery.
        r = p.valve2_diameter / 2
        gallery_z = ceiling - r - 0.05
        ceiling = gallery_z - r - p.wall_th
        if ceiling <= p.wall_th:
            raise ValueError('The body is too thin for the inverse spiral outlet')
        # Limit the roof only where the gallery crosses the spiral.
        strip = region(ex - r - p.wall_th, tip - 1, ex + r + p.wall_th, ey)
        low_roof = (cq.Solid.makeBox(p.nail_w + 2, p.nail_l - tip + 2, ceiling + 5,
                                    cq.Vector(-1, tip - 1, -5)) if flat else
                    lifted_slab(p, -4, ceiling))
        channel = channel.cut(strip.cut(low_roof))
        gallery = y_bore(ex, ey, tip - 1, arch(ex) + gallery_z, p.valve2_diameter)
        riser = vertical_bore(ex, y_actual(ey), arch(ex) + floor(y_actual(ey)) + 0.05,
                              arch(ex) + gallery_z, p.valve2_diameter)
        outlet = gallery.fuse(riser)
    elif spiral:
        outlet = vertical_bore(ex, ey, arch(ex) - 0.5, arch(ex) + floor(ey) + 0.25,
                               p.valve2_diameter)
    else:
        end_floor = floor(y_actual(tip))
        z = arch(ex) + (end_floor + ceiling) / 2
        outlet = y_bore(ex, ey, tip - 1, z, p.valve2_diameter)

    valve_z = arch(sx) + (floor(y_actual(boundary)) + p.nail_h - p.wall_th) / 2
    if spiral and not inverse and not flat:
        valve_z = valve1_z(p, outer, sx, sy, boundary + 0.3)
    valve = y_bore(sx, sy, boundary + 0.3, valve_z, p.valve1_diameter)
    for label, solid in (('channel', channel), ('reservoir', reservoir)):
        if len(solid.Solids()) != 1 or not solid.isValid():
            raise ValueError(f'The {label} does not fit as one continuous cavity')
        if shared_volume(valve, solid) <= 1e-6:
            raise ValueError(f'The valve misses the {label}')
    if gallery is not None and shared_volume(gallery, channel) > 1e-6:
        raise ValueError('The rear outlet gallery intersects an upstream spiral pass')

    electrode_xs = [p.nail_w / 2 + side * p.electrode_distance / 2 for side in (-1, 1)]
    if inverse:
        electrode_y = y_actual(p.nail_l - 1.8)
        electrodes = [vertical_bore(
            x, electrode_y, arch(x) + (floor(electrode_y) + p.nail_h - p.wall_th) / 2,
            arch(x) + p.nail_h + 1, p.electrode_diameter,
        ) for x in electrode_xs]
    else:
        outer, electrodes = back_electrodes(outer, p, reservoir_outline, flat=flat)
    for bore, cavity in [(outlet, channel), *((e, reservoir) for e in electrodes)]:
        if shared_volume(bore, cavity) <= 1e-6 or not bore.cut(outer).Solids():
            raise ValueError('A port does not connect its cavity to the exterior')
    ports = [valve, outlet, *electrodes]
    if refill_xy is not None:
        x, y = refill_xy
        refill = vertical_bore(x, y, arch(x) + (floor(y) + ceiling) / 2,
                               arch(x) + p.nail_h + 1, p.hole_diameter)
        if shared_volume(refill, channel) <= 1e-6 or not refill.cut(outer).Solids():
            raise ValueError('The refill bore does not connect to the spiral')
        ports.append(refill)
    if baffle:
        # Two longitudinal ribs on the valve side, with three gaps for flow.
        electrode_x = min(electrode_xs, key=lambda x: abs(x - sx))
        x = (sx + electrode_x) / 2
        half = p.wall_th / 2
        if abs(x - sx) <= half + p.valve1_diameter / 2:
            raise ValueError('The baffle intersects the valve')
        if abs(x - electrode_x) <= half + p.electrode_diameter / 2:
            raise ValueError('The baffle intersects the electrode bore')
        rib_edges = [
            reservoir_outline.intersection(box(edge - 0.001, boundary, edge + 0.001, p.nail_l))
            for edge in (x - half, x + half)
        ]
        if any(edge.is_empty for edge in rib_edges):
            raise ValueError('The baffle does not fit inside the reservoir')
        stop = min(edge.bounds[3] for edge in rib_edges)
        length = (stop - boundary - 3 * baffle_gap) / 2
        if min(length, baffle_gap) <= 0:
            raise ValueError('The reservoir is too small for the baffle')
        masks = [region(x - half, y, x + half, y + length)
                 for y in (boundary + baffle_gap, stop - baffle_gap - length)]
        ribs = [reservoir.intersect(mask) for mask in masks]
        if any(len(rib.Solids()) != 1 or not rib.isValid() for rib in ribs):
            raise ValueError('The baffle does not fit inside the reservoir')
        if any(shared_volume(rib, port) > 1e-6 for rib in ribs for port in [valve, *electrodes]):
            raise ValueError('The baffle intersects a reservoir port')
        # Leave the ribs in place when cutting the reservoir. They share the
        # exact cavity surfaces where they meet the floor and roof.
        reservoir = reservoir.cut(*masks).clean()
        if len(reservoir.Solids()) != 1 or not reservoir.isValid():
            raise ValueError('The baffle blocks the reservoir')

    main = outer.cut(channel, reservoir, *ports).clean()
    shell = None
    if detachable:
        shell_end = p.nail_l + (1 if inverse else 2 * p.wall_th + p.electrode_diameter + 1)

        def shell_region(inset):
            return region(p.nail_w / 2 + inset, boundary + 1.2 + inset,
                          p.nail_w + 1, shell_end)

        main, shell = lap_joint(main, shell_region, envelope, overlap, glue_gap, p.wall_th)
    for piece in (main,) if shell is None else (main, shell):
        if len(piece.Solids()) != 1 or not piece.isValid():
            raise RuntimeError('Each chip part must be a single valid solid')
    if with_volumes:
        volumes = {
            'channel': channel.Volume(),
            'reservoir': reservoir.Volume(),
        }
        return main, shell, volumes
    return main, shell


def export_chip(output, **options):
    """Build a chip, export its parts and report the modeled cavity volumes."""
    output = Path(output)
    body, shell, volumes = build_chip(with_volumes=True, **options)
    output.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(body, str(output), exportType='STEP')
    print(f'STEP: {output.resolve()}')
    if shell is not None:
        shell_output = output.with_stem(output.stem + '_reservoir')
        cq.exporters.export(shell, str(shell_output), exportType='STEP')
        print(f'STEP: {shell_output.resolve()}')
    print(f"Storage channel: {volumes['channel']:.1f} uL")
    print(f"Electrolysis chamber: {volumes['reservoir']:.1f} uL")
    print(f"Total cavity volume: {sum(volumes.values()):.1f} uL")


def main(argv=None):
    """Build and export STEP files from the command line."""
    import argparse
    import json
    import math

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument('--shape', choices=('index', 'thumb', 'flat'), default='index')
    parser.add_argument('--channel-shape', choices=('serpentine', 'spiral'),
                        default='serpentine')
    parser.add_argument('--inverse', action='store_true', help='Put the reservoir at the tip')
    parser.add_argument('--detachable', action='store_true', help='Export a separate reservoir shell')
    parser.add_argument('--baffle', action='store_true', help='Add reservoir baffles')
    parser.add_argument('--param', action='append', default=[], metavar='NAME=VALUE',
                        help='Override a numeric or boolean parameter (repeatable)')
    parser.add_argument('--output', type=Path, metavar='FILE.step',
                        help='Main STEP path (default: component output directory)')
    args = parser.parse_args(argv)

    overrides = {}
    for item in args.param:
        name, sep, value = item.partition('=')
        if not sep or not name.isidentifier() or name in {
            'shape', 'channel_shape', 'inverse', 'detachable', 'baffle', 'with_volumes',
        }:
            parser.error(f'invalid parameter override {item!r}')
        try:
            parsed = json.loads(value)
        except ValueError:
            parser.error(f'expected a number or boolean in {item!r}')
        if type(parsed) not in (int, float, bool) or (
            isinstance(parsed, float) and not math.isfinite(parsed)
        ):
            parser.error(f'expected a number or boolean in {item!r}')
        overrides[name] = parsed

    output = args.output
    if output is None:
        parts = [args.shape, args.channel_shape]
        parts.extend(flag for flag in ('inverse', 'detachable', 'baffle') if getattr(args, flag))
        output = Path(__file__).resolve().parents[1] / 'output' / ('_'.join(parts) + '.step')
    if output.suffix.lower() not in ('.step', '.stp'):
        parser.error('--output must end in .step or .stp')

    try:
        export_chip(output, shape=args.shape, channel_shape=args.channel_shape,
                    inverse=args.inverse, detachable=args.detachable,
                    baffle=args.baffle, **overrides)
    except (TypeError, ValueError, RuntimeError, OSError) as exc:
        parser.exit(1, f'{parser.prog}: {exc}\n')


if __name__ == '__main__':
    main()
