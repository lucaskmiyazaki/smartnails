
import cadquery as cq
import math
from pathlib import Path

# ==========================================
# PARAMETERS (mm)
# ==========================================

wall_th = 0.60
resevoir_w = 6.00
channel_w = 1.25

nail_w = 15.00
nail_h = 4.00
loop_n = 4

valve1_diameter = 0.50
valve2_diameter = 0.65

electrode_diameter = 0.85
electrode_distance = 9.00

# NEW: Elliptical curvature
nail_curvature_width = 15.00
nail_curvature_height = 2.00

# Loft quality
LOFT_STATIONS = 19


# ==========================================
# 1. ELLIPTICAL CURVATURE
# ==========================================

def dz(x):
    """
    Vertical displacement following
    the upper half of an ellipse.

    All points at the same X receive
    the same vertical translation.
    """

    u = (
        2 * (x - nail_w / 2)
        / nail_curvature_width
    )

    if abs(u) > 1 + 1e-9:
        raise ValueError(
            "Section outside elliptical domain"
        )

    return (
        nail_curvature_height
        * math.sqrt(max(0, 1 - u*u))
    )


# ==========================================
# 2. VERTICAL SECTION
# ==========================================

def vertical_section_wire(
    x, ymin, ymax, zmin, zmax
):
    """
    Creates a rectangular section in YZ.

    Its vertical dimensions remain unchanged.
    Only its position in Z changes.
    """

    displacement = dz(x)

    points = [
        cq.Vector(x, ymin, zmin + displacement),
        cq.Vector(x, ymax, zmin + displacement),
        cq.Vector(x, ymax, zmax + displacement),
        cq.Vector(x, ymin, zmax + displacement),
    ]

    return cq.Wire.makePolygon(
        points + [points[0]]
    )


# ==========================================
# 3. CURVED SOLID
# ==========================================

def curved_box(
    xmin, xmax,
    ymin, ymax,
    zmin, zmax,
    stations=LOFT_STATIONS
):
    """
    Constructs a curved CAD solid by lofting
    vertically translated YZ sections.

    No mesh deformation is involved.
    """

    if xmax <= xmin or ymax <= ymin or zmax <= zmin:
        raise ValueError("Invalid box dimensions")

    wires = []

    for i in range(stations):

        x = (
            xmin
            + (xmax - xmin) * i / (stations - 1)
        )

        wire = vertical_section_wire(
            x, ymin, ymax, zmin, zmax
        )

        wires.append(wire)

    return cq.Solid.makeLoft(
        wires,
        ruled=False
    )


# ==========================================
# 4. CYLINDRICAL HOLE ALONG Y
# ==========================================

def cylinder_along_y(
    x, y0, y1, z, diameter
):
    """
    Cylindrical hole parallel to Y.

    Its center is displaced according
    to the elliptical curvature.
    """

    return cq.Solid.makeCylinder(
        diameter / 2,
        y1 - y0,
        cq.Vector(x, y0, z + dz(x)),
        cq.Vector(0, 1, 0)
    )


# ==========================================
# 5. SERPENTINE
# ==========================================

def create_serpentine():
    """
    Square U-turn serpentine.

    Starts at bottom-left.
    Ends at center of uppermost channel.
    """

    runs = 2 * loop_n
    pitch = channel_w + wall_th

    xc = nail_w / 2

    xl = wall_th + channel_w / 2
    xr = nail_w - wall_th - channel_w / 2

    ytop = wall_th + channel_w / 2
    ybot = ytop + (runs - 1) * pitch

    cuts = []

    zmin = wall_th
    zmax = nail_h - wall_th

    # Horizontal runs
    for i in range(runs):

        yc = ytop + i * pitch

        x0 = xc if i == 0 else xl
        x1 = xr

        segment = curved_box(
            x0 - channel_w / 2,
            x1 + channel_w / 2,
            yc - channel_w / 2,
            yc + channel_w / 2,
            zmin,
            zmax,
            stations=11
        )

        cuts.append(segment)

    # Square U-turn connectors
    for i in range(runs - 1):

        x = xr if i % 2 == 0 else xl

        ym = ytop + (i + 0.5) * pitch

        connector = curved_box(
            x - channel_w / 2,
            x + channel_w / 2,
            ym - (pitch + channel_w) / 2,
            ym + (pitch + channel_w) / 2,
            zmin,
            zmax,
            stations=7
        )

        cuts.append(connector)

    metadata = {
        "runs": runs,
        "pitch": pitch,
        "xc": xc,
        "xl": xl,
        "xr": xr,
        "ytop": ytop,
        "ybot": ybot
    }

    return cuts, metadata


# ==========================================
# 6. RESERVOIR
# ==========================================

def create_reservoir(reservoir_y):
    """
    Rectangular reservoir with the same
    elliptical curvature as the substrate.
    """

    return curved_box(
        wall_th,
        nail_w - wall_th,
        reservoir_y,
        reservoir_y + resevoir_w,
        wall_th,
        nail_h - wall_th
    )


# ==========================================
# 7. VALVE 1
# ==========================================

def create_valve1(x, channel_y, reservoir_y):
    """
    Connects reservoir to serpentine start.

    The hole is positioned wall_th below
    the upper face.
    """

    z = (
        nail_h
        - wall_th
        - valve1_diameter / 2
    )

    return cylinder_along_y(
        x,
        channel_y,
        reservoir_y + 0.01,
        z,
        valve1_diameter
    )


# ==========================================
# 8. VALVE 2 + OUTLET TUBE
# ==========================================

def create_valve2(x, channel_y):
    """
    Outlet hole centered vertically,
    connecting the channel to the outside.
    """

    return cylinder_along_y(
        x,
        -wall_th - 0.02,
        channel_y + 0.01,
        nail_h / 2,
        valve2_diameter
    )


def create_outlet_tube(x):
    """
    Cylindrical external tube.

    Length = wall_th
    Radial wall thickness = wall_th
    """

    outer_radius = (
        valve2_diameter / 2 + wall_th
    )

    return cq.Solid.makeCylinder(
        outer_radius,
        wall_th,
        cq.Vector(
            x,
            -wall_th,
            nail_h / 2 + dz(x)
        ),
        cq.Vector(0, 1, 0)
    )


# ==========================================
# 9. ELECTRODE BLOCKS
# ==========================================

def create_electrode_blocks(length):
    """
    Two blocks below the reservoir.

    Square side = 2*wall_th + electrode_diameter

    Height = 3*wall_th + electrode_diameter
    """

    side = 2 * wall_th + electrode_diameter

    height = (
        3 * wall_th + electrode_diameter
    )

    xc = nail_w / 2

    centers = [
        xc - electrode_distance / 2,
        xc + electrode_distance / 2
    ]

    blocks = []

    for x in centers:

        block = curved_box(
            x - side / 2,
            x + side / 2,
            length,
            length + side,
            nail_h - height,
            nail_h,
            stations=11
        )

        blocks.append(block)

    return blocks, centers, side


# ==========================================
# 10. DIAGONAL ELECTRODE HOLES
# ==========================================

def create_electrode_hole(
    x, length, block_side
):
    """
    45-degree cylindrical hole.

    Starts above the block top face
    and extends toward the reservoir.
    """

    start_y = length + block_side / 2

    reservoir_entry_y = length - wall_th

    stop_y = (
        reservoir_entry_y
        - min(resevoir_w / 2, 1.25)
    )

    axial_y = start_y - stop_y

    end_z = nail_h - axial_y

    if end_z <= wall_th + electrode_diameter / 2:
        raise ValueError(
            "Electrode hole would exit bottom wall"
        )

    direction = cq.Vector(
        0, -1, -1
    ).normalized()

    start_on_top = cq.Vector(
        x, start_y, nail_h + dz(x)
    )

    # Extend beyond top surface
    extra = 3 * electrode_diameter

    start = start_on_top - direction * extra

    drill_length = (
        math.sqrt(2) * axial_y + extra
    )

    return cq.Solid.makeCylinder(
        electrode_diameter / 2,
        drill_length,
        start,
        direction
    )


# ==========================================
# 11. COMPLETE CURVED CHIP
# ==========================================

def create_chip():

    # Calculate serpentine geometry
    channel_cuts, m = create_serpentine()

    reservoir_y = (
        m["ybot"]
        + channel_w / 2
        + wall_th
    )

    length = (
        reservoir_y
        + resevoir_w
        + wall_th
    )

    # Main substrate
    print("Creating curved substrate...")

    chip = curved_box(
        0,
        nail_w,
        0,
        length,
        0,
        nail_h
    )

    # Reservoir
    reservoir = create_reservoir(
        reservoir_y
    )

    # Cut channels + reservoir
    cuts = channel_cuts + [reservoir]

    for i, cavity in enumerate(cuts):

        print(
            f"Cutting cavity {i+1}/{len(cuts)}"
        )

        chip = chip.cut(cavity)

    # Valve 1
    print("Creating Valve 1...")

    valve1 = create_valve1(
        m["xl"],
        m["ybot"],
        reservoir_y
    )

    chip = chip.cut(valve1)

    # Outlet tube
    print("Creating outlet...")

    outlet = create_outlet_tube(m["xc"])

    chip = chip.fuse(outlet)

    # Valve 2
    valve2 = create_valve2(
        m["xc"],
        m["ytop"]
    )

    chip = chip.cut(valve2)

    # Electrode blocks
    print("Creating electrode blocks...")

    blocks, centers, side = (
        create_electrode_blocks(length)
    )

    for block in blocks:
        chip = chip.fuse(block)

    # Electrode holes
    for x in centers:

        drill = create_electrode_hole(
            x,
            length,
            side
        )

        chip = chip.cut(drill)

    chip = chip.clean()

    metadata = {
        "length": length,
        "width": nail_w,
        "height": nail_h,
        "electrode_positions": centers,
        "curvature_height": nail_curvature_height,
        "curvature_width": nail_curvature_width
    }

    return chip, metadata


# ==========================================
# 12. GENERATE AND EXPORT STEP
# ==========================================

chip, info = create_chip()

print("\nChecking geometry...")

print("Valid:", chip.isValid())
print("Number of solids:", len(chip.Solids()))

if not chip.isValid() or len(chip.Solids()) != 1:
    raise RuntimeError(
        "CAD geometry is invalid or disconnected"
    )

# Always write to mechanical/output
OUTPUT_DIR = Path(__file__).resolve().parent.parent / 'output'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
output = OUTPUT_DIR

filename = output / "microfluidic_curved_CAD.step"

cq.exporters.export(
    chip,
    str(filename)
)

print("\nSTEP exported successfully!")
print("File:", filename)
print("Chip width:", info["width"], "mm")
print("Chip length:", info["length"], "mm")
print("Curvature height:", info["curvature_height"], "mm")
