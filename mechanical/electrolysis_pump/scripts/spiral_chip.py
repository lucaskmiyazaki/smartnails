"""V2 microfluidic nail, verified STEP geometry (CadQuery).
Runs in Jupyter / Colab with cadquery installed.
All sizes in millimeters. Curvature preserves vertical Z distances.
"""
from dataclasses import dataclass
from pathlib import Path
import math
import cadquery as cq

@dataclass
class Params:
    nail_w: float = 15.0
    nail_l: float = 21.0
    nail_h: float = 4.0
    wall_th: float = 0.60
    channel_w: float = 1.25
    reservoir_w: float = 6.0
    valve1_diameter: float = 0.65
    valve2_diameter: float = 0.8
    hole_diameter: float = 0.7   # top inlet hole on the front channel
    electrode_diameter: float = 0.85
    electrode_distance: float = 9.0
    nail_curvature_height: float = 1.75
    nail_curvature_width: float = 15.0
    curvature_sections: int = 24
    front_connect_right: bool = True  # front channel joins spiral on +X side
    front_fillet: float = 1.5    # round on the top front edge (0 = off)


def curvature(x, p):
    u = 2 * (x-p.nail_w/2) / p.nail_curvature_width
    if abs(u) > 1 + 1e-9:
        raise ValueError('Curvature width must cover the entire chip')
    return p.nail_curvature_height * math.sqrt(max(0., 1-u*u))


def make_spiral_path(p):
    """Orthogonal inward spiral, ending at center without violating clearance."""
    pitch = p.wall_th + p.channel_w
    reservoir_y = p.nail_l - p.wall_th - p.reservoir_w
    xl = p.wall_th+p.channel_w/2
    xr = p.nail_w-xl
    yt = xl
    yb = reservoir_y-p.wall_th-p.channel_w/2
    xc,yc = p.nail_w/2, (yt+yb)/2
    if min(xr-xl, yb-yt) < pitch:
        raise ValueError('Chip too small for one spiral')

    def valid(path, dest):
        a = path[-1]
        if math.dist(a,dest)<1e-8: return False
        if abs(a[0]-dest[0])>1e-8 and abs(a[1]-dest[1])>1e-8: return False
        ax0,ax1 = sorted((a[0],dest[0]));ay0,ay1 = sorted((a[1],dest[1]))
        for b,c in zip(path[:-2],path[1:-1]):
            bx0,bx1=sorted((b[0],c[0]));by0,by1=sorted((b[1],c[1]))
            dx=max(ax0-bx1,bx0-ax1,0)
            dy=max(ay0-by1,by0-ay1,0)
            if math.hypot(dx,dy)<pitch-1e-7: return False
        return True

    path=[(xl,yb)]
    endings=[]
    for j in range(100):
        # Try reaching center after each orthogonal leg.
        for route in ([(xc,path[-1][1]),(xc,yc)],
                      [(path[-1][0],yc),(xc,yc)]):
            trial=path.copy()
            for dest in route:
                if math.dist(trial[-1],dest)<1e-8: continue
                if not valid(trial,dest): break
                trial.append(dest)
            else:
                if math.dist(trial[-1],(xc,yc))<1e-7:
                    endings.append(trial)
        k,d=divmod(j,4)
        targets=((xl+k*pitch,yt+k*pitch),
                 (xr-k*pitch,yt+k*pitch),
                 (xr-k*pitch,yb-k*pitch),
                 (xl+(k+1)*pitch,yb-k*pitch))
        target=targets[d]
        if not (xl-1e-7<=target[0]<=xr+1e-7 and
                yt-1e-7<=target[1]<=yb+1e-7): break
        if not valid(path,target): break
        path.append(target)
    if not endings: raise ValueError('Unable to route spiral to center')
    return endings[-1], reservoir_y


def front_extension(p):
    """Extra length added at the front (y<0): one channel plus its outer wall."""
    return p.channel_w+p.wall_th


def make_front_path(p):
    """Front channel centerline, parallel to the spiral's outer leg (y=yt).
    Returns (channel_path, connector_path, hole_xy)."""
    pitch=p.wall_th+p.channel_w
    xl=p.wall_th+p.channel_w/2
    xr=p.nail_w-xl
    yt=xl                      # spiral outer leg centerline
    yf=yt-pitch                # front channel centerline
    xc,xh=(xr,xl) if p.front_connect_right else (xl,xr)
    return [(xh,yf),(xc,yf)], [(xc,yf),(xc,yt)], (xh,yf)


def make_flat_chip(p):
    """Construct all continuous cavities before any curvature operation."""
    path,ry=make_spiral_path(p)
    w=p.channel_w; r=w/2; t=p.wall_th
    if p.nail_h<=2*t or p.nail_curvature_width<p.nail_w:
        raise ValueError('Invalid thickness or curvature width')
    ext=front_extension(p)
    body=cq.Solid.makeBox(p.nail_w,p.nail_l+ext,p.nail_h,cq.Vector(0,-ext,0))

    # Round (fillet) on the top front edge (y=-ext, z=nail_h), axis along X.
    R=p.front_fillet
    fy,fz=-ext+R,p.nail_h-R            # fillet arc center in YZ
    if R>0:
        if R-t>w or R>p.nail_h-t:
            raise ValueError('front_fillet too large for the front channel')
        e=0.1
        corner=cq.Solid.makeBox(p.nail_w+2*e,R+e,R+e,cq.Vector(-e,-ext-e,fz))
        arc=cq.Solid.makeCylinder(R,p.nail_w+4*e,cq.Vector(-2*e,fy,fz),
                                  cq.Vector(1,0,0))
        body=body.cut(corner.cut(arc))

    # Union rectangular channels as planar B-Rep solids.
    front,connector,hole_xy=make_front_path(p)
    if p.hole_diameter>w:
        raise ValueError('hole_diameter must not exceed channel_w')
    channel=None
    for a,b in [*zip(path,path[1:]),tuple(front),tuple(connector)]:
        x0=min(a[0],b[0])-r;y0=min(a[1],b[1])-r
        dx=abs(a[0]-b[0])+w;dy=abs(a[1]-b[1])+w
        leg=cq.Solid.makeBox(dx,dy,p.nail_h-2*t,cq.Vector(x0,y0,t))
        channel=leg if channel is None else channel.fuse(leg)
    channel=channel.clean()
    if len(channel.Solids())!=1 or not channel.isValid():
        raise RuntimeError('Channel cavity itself is not one valid solid')
    body=body.cut(channel)

    # Keep the wall >= wall_th under the fillet: give the front channel's
    # top-front edge a concentric round of radius R - t (offset surface).
    if R>t:
        xa=min(front[0][0],front[1][0])-r; xb=max(front[0][0],front[1][0])+r
        ri=R-t
        fill=cq.Solid.makeBox(xb-xa,ri,ri,cq.Vector(xa,-ext+t,fz))
        inner=cq.Solid.makeCylinder(ri,xb-xa+0.2,cq.Vector(xa-0.1,fy,fz),
                                    cq.Vector(1,0,0))
        body=body.fuse(fill.cut(inner)).clean()

    # Reservoir (not merged with the channel until the valve cut).
    res=cq.Solid.makeBox(p.nail_w-2*t,p.reservoir_w,p.nail_h-2*t,
                         cq.Vector(t,ry,t))
    body=body.cut(res)

    # Valve 1 runs along +Y, from spiral start into reservoir.
    sx,sy=path[0]
    valve1=cq.Solid.makeCylinder(p.valve1_diameter/2,ry+0.2-sy,
        cq.Vector(sx,sy,p.nail_h-t-p.valve1_diameter/2),cq.Vector(0,1,0))
    body=body.cut(valve1)

    # Inlet hole through the top wall at the free end of the front channel.
    hx,hy=hole_xy
    # Drill from above the top down to channel mid-height; below the ceiling
    # the cylinder lies inside the channel, so it only clears the wall
    # (needed because the fillet lowers the ceiling near the front).
    hole=cq.Solid.makeCylinder(p.hole_diameter/2,p.nail_h/2+0.1,
        cq.Vector(hx,hy,p.nail_h/2),cq.Vector(0,0,1))
    body=body.cut(hole)

    # Vertical outlet through bottom wall only, at center of spiral.
    ex,ey=path[-1]
    valve2=cq.Solid.makeCylinder(p.valve2_diameter/2,t+0.2,
        cq.Vector(ex,ey,-0.1),cq.Vector(0,0,1))
    body=body.cut(valve2)

    # Two electrode blocks flush with the top surface.
    side=2*t+p.electrode_diameter
    height=3*t+p.electrode_diameter
    if height>=p.nail_h: raise ValueError('Electrode block too tall')
    centers=[p.nail_w/2-p.electrode_distance/2,
             p.nail_w/2+p.electrode_distance/2]
    if centers[0]-side/2<t or centers[-1]+side/2>p.nail_w-t:
        raise ValueError('Electrode blocks outside safe X range')
    for x in centers:
        body=body.fuse(cq.Solid.makeBox(side,side,height,
             cq.Vector(x-side/2,p.nail_l,p.nail_h-height)))

    # Electrode bores, 45 degrees in YZ. The bore stops just after breaking
    # through the reservoir's inner wall (y = nail_l - t) instead of running
    # to the reservoir center, so it never reaches the bottom wall.
    re=p.electrode_diameter/2
    for x in centers:
        y0=p.nail_l+side/2
        res_face=p.nail_l-t
        # End-cap disk spans +-re/sqrt(2) in Y; push it fully past the face.
        yend=res_face-re/math.sqrt(2)-p.electrode_diameter/2
        dy=y0-yend
        if p.nail_h-dy-re/math.sqrt(2) < t:
            raise ValueError('45-degree hole would penetrate the bottom wall')
        if p.nail_h-(y0-res_face)+re*math.sqrt(2) > p.nail_h-t:
            raise ValueError('Electrode bore enters above the reservoir ceiling')
        direction=cq.Vector(0,-1,-1).normalized()
        extra=3*p.electrode_diameter
        origin=cq.Vector(x,y0,p.nail_h)-direction.multiply(extra)
        drill=cq.Solid.makeCylinder(p.electrode_diameter/2,
             math.sqrt(2)*dy+extra,origin,direction)
        body=body.cut(drill)
    body=body.clean()
    if not body.isValid() or len(body.Solids())!=1:
        raise RuntimeError('Flat CAD solid invalid')
    return body,path


def bend_by_vertical_sections(flat,p):
    """CAD-only deformation, no mesh. Piecewise-linear approximation of ellipse.
    Each X stripe is intersected as a B-Rep solid, transformed by a Z shear,
    and fused. Both its top and bottom receive the same displacement.
    """
    n=p.curvature_sections
    if n<4: raise ValueError('curvature_sections must be >=4')
    strips=[]
    for i in range(n):
        x0=p.nail_w*i/n
        x1=p.nail_w*(i+1)/n
        ext=front_extension(p)
        slab=cq.Solid.makeBox(x1-x0,p.nail_l+ext+10,p.nail_h+10,
                              cq.Vector(x0,-ext-3,-3))
        part=flat.intersect(slab)
        if not part.Solids(): continue
        z0=curvature(x0,p);z1=curvature(x1,p)
        slope=(z1-z0)/(x1-x0)
        offset=z0-slope*x0
        matrix=cq.Matrix([[1,0,0,0],
                          [0,1,0,0],
                          [slope,0,1,offset],
                          [0,0,0,1]])
        strips.append(part.transformGeometry(matrix))
    if not strips: raise RuntimeError('No transformed strips')
    result=strips[0]
    for i,part in enumerate(strips[1:],1):
        result=result.fuse(part)
        if not result.isValid() or len(result.Solids())!=1:
            raise RuntimeError(f'Bad stripe fusion at section {i}')
    return result.clean()


def check_real_step(filepath,p,path):
    """Reopen exported STEP and inspect actual channel centerline cavities."""
    imported=cq.importers.importStep(str(filepath)).val()
    if not imported.isValid() or len(imported.Solids())!=1:
        raise RuntimeError('Reimported STEP not a single valid solid')
    blocked=[]
    front,connector,_=make_front_path(p)
    segments=[*zip(path,path[1:]),tuple(front),tuple(connector)]
    # Test several interior samples of each segment, not just geometry metadata.
    for i,(a,b) in enumerate(segments):
        for fraction in (0.25,0.50,0.75):
            x=a[0]+(b[0]-a[0])*fraction
            y=a[1]+(b[1]-a[1])*fraction
            z=p.nail_h/2+curvature(x,p)
            if imported.isInside(cq.Vector(x,y,z),1e-4):
                blocked.append((i+1,round(x,3),round(y,3)))
    if blocked:
        raise RuntimeError(f'STEP has blocked spiral samples: {blocked}')
    return imported


p=Params()
flat,path=make_flat_chip(p)
curved=bend_by_vertical_sections(flat,p)
OUTPUT_DIR = Path(__file__).resolve().parent.parent / 'output'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
output = OUTPUT_DIR / 'microfluidic_spiral_v2_VERIFICADO.step'
cq.exporters.export(curved,str(output))
reimported=check_real_step(output,p,path)
print('STEP VERIFIED:',output)
print('Solid valid:',reimported.isValid(), 'solid count:',len(reimported.Solids()))
print('Spiral path segments:',len(path)-1,'+ front channel + connector')
print('Checked cavity samples:',3*(len(path)+1))
