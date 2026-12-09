"""Flat rectangular serpentine chip (CadQuery). All sizes in millimeters.

Same layout as serpentine_chip.py without the curvature: outlet tube at the
front (y=0), square U-turn serpentine, valve 1 into the electrolysis
reservoir at the back. The two electrodes enter horizontally through the back
wall, parallel to the chip, on the back wall's horizontal middle line.

Two versions:
  closed  one piece, reservoir with its own ceiling.
  open    the reservoir has no ceiling; a separately printed lid closes it.
          The back section's top is lowered by wall_th, so the lid rests on
          the side and back walls and ends flush with the rest of the top.
          A U-shaped rim under the lid (sides and back, open at the front so
          it stays clear of valve 1) locates it inside the reservoir walls.
          A short ledge on the valve 1 wall supports the front edge of the lid.

Coordinates: x across the width, y from the outlet (front, y=0) to the back
wall, z up from the bottom face.
"""
from dataclasses import dataclass
from pathlib import Path
import cadquery as cq


@dataclass
class Params:
    nail_w: float = 15.0
    nail_h: float = 4.0
    wall_th: float = 0.60
    channel_w: float = 1.25
    loop_n: int = 4               # serpentine loops (2 runs each)
    reservoir_w: float = 6.0      # reservoir depth along y
    valve1_diameter: float = 0.50
    valve2_diameter: float = 0.65
    electrode_diameter: float = 0.85
    electrode_distance: float = 9.0
    electrode_reach: float = 0.3  # how far the bore continues into the reservoir
    # Lid (open version)
    lid_clearance: float = 0.10   # gap per side between lid and chip (glue)
    lid_rim_w: float = 0.50       # width of the locating rim under the lid
    lid_rim_h: float = 0.40       # how far the rim reaches into the reservoir
    lid_support_depth: float = 0.80  # ledge projection into reservoir
    lid_support_h: float = 0.50      # ledge thickness below lid
    lid_rim_front_gap: float = 1.0  # rim starts this far behind the front wall


def box(x0, x1, y0, y1, z0, z1):
    if x1<=x0 or y1<=y0 or z1<=z0:
        raise ValueError('Invalid box dimensions')
    return cq.Solid.makeBox(x1-x0, y1-y0, z1-z0, cq.Vector(x0, y0, z0))


def cylinder_y(x, y0, y1, z, d):
    """Cylinder along +y from y0 to y1."""
    return cq.Solid.makeCylinder(d/2, y1-y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0))


def layout(p):
    """Serpentine run positions and the y positions that follow from them."""
    t=p.wall_th; w=p.channel_w
    runs=2*p.loop_n; pitch=w+t
    m=dict(runs=runs, pitch=pitch, xc=p.nail_w/2,
           xl=t+w/2, xr=p.nail_w-t-w/2, ytop=t+w/2)
    m['ybot']=m['ytop']+(runs-1)*pitch
    m['res_y']=m['ybot']+w/2+t                 # reservoir front face
    m['length']=m['res_y']+p.reservoir_w+t
    if m['xr']-m['xl']<w:
        raise ValueError('Chip too narrow for the serpentine')
    return m


def serpentine(p, m):
    """Channel cavity: horizontal runs plus square U-turn connectors.
    Starts at the front center (outlet), ends at the left of the last run."""
    w=p.channel_w; z0=p.wall_th; z1=p.nail_h-p.wall_th
    parts=[]
    for i in range(m['runs']):
        yc=m['ytop']+i*m['pitch']
        x0=m['xc'] if i==0 else m['xl']
        parts.append(box(x0-w/2, m['xr']+w/2, yc-w/2, yc+w/2, z0, z1))
    for i in range(m['runs']-1):
        x=m['xr'] if i%2==0 else m['xl']
        y0=m['ytop']+i*m['pitch']
        parts.append(box(x-w/2, x+w/2, y0, y0+m['pitch'], z0, z1))
    cav=parts[0]
    for q in parts[1:]: cav=cav.fuse(q)
    return cav.clean()


def electrode_x(p):
    xc=p.nail_w/2
    return [xc-p.electrode_distance/2, xc+p.electrode_distance/2]


def make_chip(p, open_top=False):
    t=p.wall_th; H=p.nail_h; W=p.nail_w; m=layout(p)
    ry=m['res_y']; L=m['length']
    chip=box(0, W, 0, L, 0, H)
    if open_top:
        # Lower the back section (side walls, back wall, reservoir) by wall_th:
        # the reservoir opens upward and the lid lands on the walls, flush.
        # The wall between the last run and the reservoir keeps full height.
        chip=chip.cut(box(-1, W+1, ry, L+1, H-t, H+1))
    chip=chip.cut(serpentine(p, m))
    chip=chip.cut(box(t, W-t, ry, ry+p.reservoir_w, t, H-t))

    # Open version: short, full-width ledge from the valve 1 wall,
    # with its top flush with the lid underside.
    if open_top:
        d=p.lid_support_depth; h=p.lid_support_h
        if not p.lid_clearance<d<=min(p.reservoir_w, p.lid_rim_front_gap):
            raise ValueError('Lid support must reach under the lid but clear its rim')
        if not 0<h<=H-t-(H/2+p.valve1_diameter/2):
            raise ValueError('Lid support would block valve 1')
        chip=chip.fuse(box(t, W-t, ry-t/2, ry+d, H-t-h, H-t))

    # Valve 1: horizontal bore centered vertically in the reservoir wall.
    r1=p.valve1_diameter/2
    if H/2-r1<t or H/2+r1>H-t:
        raise ValueError('Valve 1 bore does not fit the reservoir height')
    chip=chip.cut(cylinder_y(m['xl'], m['ybot'], ry+0.01, H/2, p.valve1_diameter))

    # Outlet: tube on the front wall, hole through it into the first run.
    ro=p.valve2_diameter/2+t
    chip=chip.fuse(cq.Solid.makeCylinder(ro, t, cq.Vector(m['xc'], -t, H/2),
                                         cq.Vector(0, 1, 0)))
    chip=chip.cut(cylinder_y(m['xc'], -t-0.02, m['ytop']+0.01, H/2, p.valve2_diameter))

    # Electrodes: horizontal bores along y through the back wall, on its
    # middle line (half the chip height; with the lid on, the open version's
    # back face is full height too).
    zb=H/2
    re=p.electrode_diameter/2
    if zb-re<t or zb+re>H-t:
        raise ValueError('Electrode bore does not fit the reservoir height')
    for x in electrode_x(p):
        if x-re<t or x+re>W-t:
            raise ValueError('Electrode bore misses the reservoir')
        chip=chip.cut(cylinder_y(x, L-t-p.electrode_reach, L+0.5, zb,
                                 p.electrode_diameter))
    chip=chip.clean()
    if not chip.isValid() or len(chip.Solids())!=1:
        raise RuntimeError('Chip is not one valid solid')
    return chip, m


def make_lid(p, m):
    """Lid in its assembled position: plate over the lowered back section plus
    a U-shaped locating rim that drops inside the reservoir walls."""
    t=p.wall_th; H=p.nail_h; W=p.nail_w; c=p.lid_clearance
    ry=m['res_y']; L=m['length']; rw=p.lid_rim_w; zr=H-t-p.lid_rim_h
    if p.lid_rim_h>=p.nail_h-2*t:
        raise ValueError('lid_rim_h is deeper than the reservoir')
    lid=box(0, W, ry+c, L, H-t, H)
    xi0=t+c; xi1=W-t-c; yi1=L-t-c; yi0=ry+p.lid_rim_front_gap
    # Valve 1 sits at mid-height on the reservoir front left wall.
    if yi0<ry+p.valve1_diameter+c:
        raise ValueError('Lid rim would block valve 1; raise lid_rim_front_gap')
    for q in (box(xi0, xi0+rw, yi0, yi1, zr, H-t),       # left
              box(xi1-rw, xi1, yi0, yi1, zr, H-t),       # right
              box(xi0, xi1, yi1-rw, yi1, zr, H-t)):      # back
        lid=lid.fuse(q)
    lid=lid.clean()
    if not lid.isValid() or len(lid.Solids())!=1:
        raise RuntimeError('Lid is not one valid solid')
    return lid


def check_cavities(chip, p, m, open_top):
    """Sample points along the channel and inside the reservoir must be empty."""
    zc=p.nail_h/2; pts=[]
    for i in range(m['runs']):
        yc=m['ytop']+i*m['pitch']
        x0=m['xc'] if i==0 else m['xl']
        pts+=[(x0+(m['xr']-x0)*k/4, yc, zc) for k in range(5)]
    ry=m['res_y']
    pts+=[(p.nail_w/2, ry+p.reservoir_w/2, zc), (m['xl'], (m['ybot']+ry)/2, zc)]
    blocked=[q for q in pts if chip.isInside(cq.Vector(*q), 1e-4)]
    if blocked:
        raise RuntimeError(f'Cavity blocked at {blocked}')
    return len(pts)


def export(shape, name):
    out=Path(__file__).resolve().parent.parent/'output'
    out.mkdir(parents=True, exist_ok=True)
    f=out/f'{name}.step'
    cq.exporters.export(shape, str(f))
    back=cq.importers.importStep(str(f)).val()
    if not back.isValid() or len(back.Solids())!=1:
        raise RuntimeError(f'{f.name}: reimported STEP is not one valid solid')
    return f


if __name__=='__main__':
    p=Params()
    closed, m=make_chip(p, open_top=False)
    n=check_cavities(closed, p, m, False)
    print('STEP VERIFIED:', export(closed, 'serpentine_flat_closed'), f'({n} cavity samples)')

    opened, m=make_chip(p, open_top=True)
    lid=make_lid(p, m)
    overlap=opened.intersect(lid).Volume() if opened.intersect(lid).Solids() else 0.0
    # The ledge must contact the lid underside without volumetric overlap.
    if overlap>1e-6:
        raise RuntimeError(f'Lid overlaps the chip by {overlap:.4f} mm3')
    n=check_cavities(opened.fuse(lid), p, m, True)
    print('STEP VERIFIED:', export(opened, 'serpentine_flat_open'), f'({n} cavity samples, lid fitted)')
    print('STEP VERIFIED:', export(lid, 'serpentine_flat_lid'), '(assembled position)')

    hc=p.nail_h-2*p.wall_th
    L=m['length']
    chan_len=m['runs']*(m['xr']-m['xl'])-(m['xc']-m['xl'])+(m['runs']-1)*m['pitch']
    print(f"Chip: {p.nail_w:.1f} x {L:.2f} x {p.nail_h:.1f} mm (+{p.wall_th:.1f} outlet tube)")
    print(f"Serpentine: ~{chan_len:.1f} mm, ~{chan_len*p.channel_w*hc:.0f} uL")
    print(f"Reservoir: {p.nail_w-2*p.wall_th:.1f} x {p.reservoir_w:.1f} x {hc:.1f} mm, "
          f"~{(p.nail_w-2*p.wall_th)*p.reservoir_w*hc:.0f} uL (closed)")
