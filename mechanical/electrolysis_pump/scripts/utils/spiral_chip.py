"""V2 microfluidic nail, verified STEP geometry (CadQuery).
Runs in Jupyter / Colab with cadquery and shapely installed.
All sizes in millimeters. The chip is built already curved: the flat
design lifted by an elliptic arch across the width, preserving vertical
Z distances.

Top view is nail shaped: narrow at the back (electrode / cuticle end, +Y),
widest part way along, narrowing again to a flat tip at the front (-Y).
The back wall is an outward arc. The spiral follows the outline as
concentric rings with a constant channel width.
"""
from dataclasses import dataclass
from pathlib import Path
import math
import numpy as np
import cadquery as cq
from shapely.ops import polylabel
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

# Keep the roof cutter just above the untouched top to avoid coincident faces.
ROOF_CUT_CLEARANCE = 0.001

@dataclass
class Params:
    nail_w: float = 15.0         # maximum width
    nail_l: float = 21.0         # back apex (center of back arc) at y = nail_l
    nail_h: float = 3.6
    back_w: float = 12         # width at the back corners
    tip_w: float = 10.5          # width of the flat tip
    widest_from_tip: float = 11.0 # distance from tip end to widest point
    tip_l: float = 4.0           # tip length from the spiral front (y=0), refill channel included
    tip_h: float = 1.7           # thickness at the tip end
    taper_l: float = 6.5         # bottom starts rising this far back from the tip end
    back_curvature: float = 1.5  # sagitta of the back (electrode) wall arc, 0 = straight
    back_corner_r: float = 2   # 2D round on the back corners (0 = off)
    wall_th: float = 0.5
    channel_w: float = 1.3
    reservoir_w: float = 6.0     # reservoir depth (Y) at the center
    valve1_diameter: float = 0.65
    valve2_diameter: float = 0.8
    hole_diameter: float = 0.7   # top inlet hole on the front channel
    electrode_diameter: float = 0.85
    electrode_distance: float = 5.9
    electrode_block_drop: float = 0.05  # block tops sit this far below the nail top (> 0, see make_chip)
    electrode_block_bottom_fillet: float = 0.0
    back_edge_h: float = 0.0    # cuticle edge thickness
    back_taper_l: float = 0.0  # 0 disables the top taper
    tip_top_taper_l: float = 0.0  # 0 keeps the original trimmed tip
    side_taper_w: float = 0.0   # width of each rounded top shoulder
    side_edge_h: float = 1.25
    cavity_side_inset: float = 0.0
    channel_layout_inset: float = 0.0  # extra lateral setback for the storage path
    nail_curvature_height: float = 1.75
    nail_curvature_width: float = 15.0
    curvature_sections: int = 24 # ellipse sample points across the width for the lift spline
    front_connect_right: bool = True  # front channel joins spiral on +X side
    top_fillet: float = 1.6      # round on the top outline edges (0 = off); the tip end is a plain cut


def curvature(x, p):
    u = 2 * (x-p.nail_w/2) / p.nail_curvature_width
    if abs(u) > 1 + 1e-9:
        raise ValueError('Curvature width must cover the entire chip')
    return p.nail_curvature_height * math.sqrt(max(0., 1-u*u))


def front_extension(p):
    """Length the refill channel needs in front of y=0: channel plus outer wall."""
    return p.channel_w+p.wall_th


def tip_y(p):
    """Y of the tip end. The tip (refill channel included) spans -tip_l..0."""
    if p.tip_l<front_extension(p)-1e-9:
        raise ValueError('tip_l must fit the refill channel and its wall')
    return -p.tip_l


def bottom_curve(p, n=40):
    """Bottom surface (y, z) of the thinning tip, from the taper start to the
    tip end. Cosine ease: zero slope at both ends. Top stays flat."""
    y1=tip_y(p); y0=y1+p.taper_l
    if p.taper_l<=0 or not (0<p.tip_h<=p.nail_h):
        raise ValueError('Invalid taper_l / tip_h')
    rise=p.nail_h-p.tip_h
    return [(float(y),rise*(1-math.cos(math.pi*(y0-y)/(y0-y1)))/2)
            for y in np.linspace(y0,y1,n)]


def offset_curve(pts, d):
    """Offset a bottom curve (y descending, z) upward by d along its normal."""
    a=np.array(pts)
    tg=np.gradient(a,axis=0)
    tg/=np.linalg.norm(tg,axis=1)[:,None]
    nrm=np.stack([-tg[:,1],tg[:,0]],axis=1)
    nrm*=np.where(nrm[:,1]>0,1,-1)[:,None]
    return [tuple(q) for q in a+d*nrm]


def cuticle_curve(p):
    """Rear roof profile from the cuticle edge toward the full-height body."""
    if p.back_taper_l == 0:
        return None
    if not 0 <= p.back_edge_h <= p.nail_h - p.top_fillet:
        raise ValueError('back_edge_h must fit below the rear top round')
    start = p.nail_l - p.back_taper_l
    if p.back_taper_l <= 0 or start <= tip_y(p) + p.taper_l:
        raise ValueError('back_taper_l must leave room between the two tapers')
    # Extend a nominal zero edge slightly through the bottom so the boolean
    # closes at a real intersection instead of two coincident rim edges.
    edge = p.back_edge_h if p.back_edge_h else -0.02
    top = p.nail_h + ROOF_CUT_CLEARANCE
    return [(start + p.back_taper_l * math.sin(theta),
             edge + (top - edge) * math.cos(theta))
            for theta in np.linspace(math.pi / 2, 0, 32)]


def floor_z(y, p):
    """Channel floor height at y: wall_th above the (rising) bottom."""
    fl=offset_curve(bottom_curve(p),p.wall_th)[::-1]   # ascending y
    if y >= fl[-1][0]:
        return p.wall_th
    return float(np.interp(y,[q[0] for q in fl],[q[1] for q in fl]))


# ---------------------------------------------------------------- outline

def half_width(y, p):
    """Half width of the nail sides at y (zero slope at the widest point)."""
    y_tip=tip_y(p)
    y_bc=p.nail_l-p.back_curvature
    y_m=y_tip+p.widest_from_tip
    hm,ht,hb=p.nail_w/2,p.tip_w/2,p.back_w/2
    if y<y_tip:
        # Tangent continuation past the tip; this part is trimmed off.
        return ht-(hm-ht)*math.pi/2/(y_m-y_tip)*(y_tip-y)
    if y<=y_m:
        u=(y_m-y)/(y_m-y_tip)
        return hm-(hm-ht)*(1-math.cos(math.pi/2*u))
    u=(y-y_m)/(y_bc-y_m)
    return hm-(hm-hb)*(1-math.cos(math.pi/2*u))


def back_y(x, p, inset=0.0):
    """Y of the back arc at x, or of the arc offset inward by `inset`."""
    s=p.back_curvature
    if s<=1e-9: return p.nail_l-inset
    hb=p.back_w/2
    R=(hb*hb+s*s)/(2*s)
    yc=p.nail_l-R
    dx=x-p.nail_w/2
    return yc+math.sqrt((R-inset)**2-dx*dx)


def trim_extra(p):
    """Length added past the tip before the trimming plane cut, so the top
    round and corner rounds there are cut away completely."""
    return max(p.top_fillet,0.0)+1.0


def make_outline(p):
    """Nail outline: CadQuery face (CCW) extended trim_extra(p) past the tip
    (the plane cut at tip_y trims it), and the final shapely polygon."""
    cx=p.nail_w/2
    y_tip=tip_y(p)
    y_bc=p.nail_l-p.back_curvature
    if not (y_tip<y_tip+p.widest_from_tip<y_bc):
        raise ValueError('widest_from_tip must lie inside the nail length')
    if not (p.back_w<=p.nail_w and p.tip_w<=p.nail_w):
        raise ValueError('back_w and tip_w must not exceed nail_w')
    E=trim_extra(p)
    if half_width(y_tip-E,p)<max(p.top_fillet,0.0)+0.5:
        raise ValueError('Tip too narrow for the trimming extension')
    ys=np.linspace(y_tip-E,y_bc,30)
    right=[cq.Vector(cx+half_width(y,p),y,0) for y in ys]
    left=[cq.Vector(cx-half_width(y,p),y,0) for y in ys[::-1]]
    V=cq.Vector
    edges=[cq.Edge.makeLine(left[-1],right[0]),
           cq.Edge.makeSpline(right)]
    if p.back_curvature>1e-9:
        edges.append(cq.Edge.makeThreePointArc(right[-1],V(cx,p.nail_l,0),left[0]))
    else:
        edges.append(cq.Edge.makeLine(right[-1],left[0]))
    edges.append(cq.Edge.makeSpline(left))
    face=cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))

    # Round the corners on the vertical edges of a prism (fillet2D fails on
    # the spline face), then take its bottom face back as the outline.
    solid=cq.Solid.extrudeLinear(face,cq.Vector(0,0,1))
    def vertical_edges(s,pts):
        out=[]
        for q in pts:
            out.append(min((e for e in s.Edges() if e.geomType()=='LINE'
                            and abs(e.startPoint().z-e.endPoint().z)>0.5),
                           key=lambda e:(e.Center()-q).Length))
        return out
    # Corners of the trimmed-off extension: just larger than the top round.
    for rad,corners in ((max(p.top_fillet,0.0)+0.3,[right[0],left[-1]]),
                        (p.back_corner_r,[right[-1],left[0]])):
        if rad>0:
            for q in corners:
                solid=solid.fillet(rad,vertical_edges(solid,[q]))
    face=min(solid.Faces(),key=lambda f:f.Center().z)
    pts=face.outerWire().positions(np.linspace(0,1,1200,endpoint=False))
    poly=Polygon([(q.x,q.y) for q in pts]).buffer(0)
    poly=orient(poly.intersection(box(-1,y_tip,p.nail_w+1,p.nail_l+1)),1.0)
    return face,poly


def x_limits(poly, y):
    """(xmin, xmax) of poly along the horizontal line at y."""
    inter=poly.intersection(LineString([(-100,y),(100,y)]))
    if inter.is_empty: raise ValueError(f'Nothing at y={y:.3f}')
    b=inter.bounds
    return b[0],b[2]


# ---------------------------------------------------------------- path checks

def sample_polyline(pts, ds=0.1, s0=0.0):
    """Points every ~ds along a polyline, with their arc-length coordinate."""
    out=[];arc=[];s=s0
    for a,b in zip(pts,pts[1:]):
        a=np.asarray(a,float);b=np.asarray(b,float)
        L=float(np.hypot(*(b-a)))
        n=max(1,int(math.ceil(L/ds)))
        for i in range(n):
            out.append(a+(b-a)*i/n);arc.append(s+L*i/n)
        s+=L
    out.append(np.asarray(pts[-1],float));arc.append(s)
    return np.array(out),np.array(arc)


def clearance_ok(pa, sa, pb, sb, pitch, slack=0.0):
    """Points >= 2*pitch apart along the path must be >= pitch apart in space.
    `slack` also checks pairs slightly closer along the path, so a search
    sampled differently still passes the final check."""
    d=np.hypot(pa[:,None,0]-pb[None,:,0],pa[:,None,1]-pb[None,:,1])
    far=np.abs(sa[:,None]-sb[None,:])>=2*pitch-slack-1e-9
    return bool((d[far]>=pitch-1e-6).all())


# ---------------------------------------------------------------- spiral

def spiral_frame(p, outline):
    pitch=p.wall_th+p.channel_w
    t=p.wall_th; r=p.channel_w/2
    ry=p.nail_l-t-p.reservoir_w
    yt=t+r
    yb=ry-t-r
    Rc=outline.buffer(-(t+r))
    R0=Rc.intersection(box(-1,yt,p.nail_w+1,yb))
    res=outline.buffer(-t).intersection(box(-1,ry,p.nail_w+1,p.nail_l+1))
    return pitch,ry,yt,yb,Rc,R0,res


def ring_info(P, yb_k):
    """Back-edge corners and CCW chain (left corner -> right corner) of a ring."""
    P=orient(P,1.0)
    c=list(P.exterior.coords)[:-1]
    back=[i for i,q in enumerate(c) if abs(q[1]-yb_k)<1e-6]
    if len(back)<2: return None
    il=min(back,key=lambda i:c[i][0]); ir=max(back,key=lambda i:c[i][0])
    n=len(c); chain=[]; i=il
    while True:
        chain.append(c[i])
        if i==ir: break
        i=(i+1)%n
    return dict(poly=P,yb=yb_k,lc=c[il][0],rc=c[ir][0],chain=chain)


def make_spiral_path(p, outline):
    """Spiral of concentric rings following the outline, stepping inward on
    the flat back edge, ending at the center (exit hole)."""
    pitch,ry,yt,yb,Rc,R0,res=spiral_frame(p,outline)
    if R0.is_empty or R0.geom_type!='Polygon':
        raise ValueError('Chip too small for one spiral')
    rings=[]
    for k in range(100):
        # Inset of the convex region = inset sides with exact flat cuts.
        P=Rc.buffer(-k*pitch).intersection(
            box(-1,yt+k*pitch,p.nail_w+1,yb-k*pitch))
        if P.is_empty or P.geom_type!='Polygon' or P.area<1e-6: break
        info=ring_info(P,yb-k*pitch)
        if info is None: break
        rings.append(info)
    if not rings: raise ValueError('No spiral ring fits')

    # Start: back-left corner of ring 0, moved right so valve 1 hits the reservoir.
    vr=p.valve1_diameter/2
    rx0,rx1=x_limits(res,ry+0.25)
    q=max(rings[0]['lc'],rx0+vr+0.05)
    if q+vr>rx1-0.05 or q>=rings[0]['rc']-pitch:
        raise ValueError('Valve 1 cannot reach the reservoir')
    path=[(q,yb)]
    used=0
    for k,ring in enumerate(rings):
        for pt in ring['chain']:
            if math.dist(pt,path[-1])>1e-7: path.append(pt)
        used=k
        if k+1>=len(rings): break
        nxt=rings[k+1]
        s=max(nxt['lc'],q+pitch)
        if s>ring['rc']-1e-6 or s>nxt['rc']-1e-6: break
        path.append((s,ring['yb']))
        path.append((s,nxt['yb']))
        q=s

    # Ending: longest prefix that can be routed to a center point.
    centers=[polylabel(rings[j]['poly'],1e-3) for j in {used,min(used+1,len(rings)-1)}]
    pa,sa=sample_polyline(path,0.05)
    cum=[0.0]
    for a,b in zip(path,path[1:]): cum.append(cum[-1]+math.dist(a,b))
    Rck=Rc.buffer(1e-6)
    best=None
    for i in range(len(path)-1,0,-1):
        if best and cum[i]<best[0]: break
        keep=sa<=cum[i]+1e-9
        for c in centers:
            c=(c.x,c.y); a=path[i]
            for route in ([c],[(c[0],a[1]),c],[(a[0],c[1]),c]):
                full=[a]+[pt for pt in route]
                full=[pt for j,pt in enumerate(full) if j==0 or math.dist(pt,full[j-1])>1e-7]
                if len(full)<2: continue
                if not LineString(full).within(Rck): continue
                rb,sbb=sample_polyline(full,0.05,cum[i])
                if not clearance_ok(rb,sbb,pa[keep],sa[keep],pitch,0.15): continue
                if not clearance_ok(rb,sbb,rb,sbb,pitch,0.15): continue
                L=sbb[-1]
                if best is None or L>best[0]:
                    best=(L,path[:i+1]+full[1:])
    if best is None: raise ValueError('Unable to route spiral to center')
    return best[1],ry


def make_front_path(p, outline):
    """Front channel along the flat tip, plus the connector to the spiral's
    outer ring. Returns (channel_path, connector_path, hole_xy)."""
    pitch,ry,yt,yb,Rc,R0,res=spiral_frame(p,outline)
    yf=yt-pitch
    fx0,fx1=x_limits(Rc,yf)
    front=[q for q in orient(R0,1.0).exterior.coords if abs(q[1]-yt)<1e-6]
    if p.front_connect_right:
        xc=min(max(q[0] for q in front),fx1); xh=fx0
    else:
        xc=max(min(q[0] for q in front),fx0); xh=fx1
    conn=[(xc,yf),(xc,yt)]
    if not LineString(conn).within(Rc.buffer(1e-6)):
        raise ValueError('Connector does not fit inside the outline')
    return [(xh,yf),(xc,yf)],conn,(xh,yf)


def make_channel_polygon(p, outline, path):
    r=p.channel_w/2; t=p.wall_th
    pitch,ry,yt,yb,Rc,R0,res=spiral_frame(p,outline)
    front,conn,_=make_front_path(p,outline)
    Rck=Rc.buffer(1e-6)
    for name,line in (('spiral',path),('front',front),('connector',conn)):
        if not LineString(line).within(Rck):
            raise ValueError(f'{name} centerline leaves the safe region')
    pa,sa=sample_polyline(path,0.05)
    if not clearance_ok(pa,sa,pa,sa,pitch):
        raise ValueError('Spiral loops closer than one pitch')
    fa,_=sample_polyline(front,0.05)
    d=np.hypot(fa[:,None,0]-pa[None,:,0],fa[:,None,1]-pa[None,:,1])
    if d.min()<pitch-1e-6:
        raise ValueError('Front channel too close to the spiral')
    poly=unary_union([LineString(l).buffer(r,quad_segs=8)
                      for l in (path,front,conn)]).simplify(0.005)
    if poly.geom_type!='Polygon' or len(poly.interiors):
        raise ValueError('Channel cavity is not one simple polygon')
    if poly.distance(res)<t-1e-6:
        raise ValueError('Channel too close to the reservoir')
    return poly


# ---------------------------------------------------------------- curvature
# The chip is built already curved: every point of the flat design is lifted
# straight up by lift(x). The lift curve is a smooth spline through the
# ellipse at curvature_sections+1 points across the width (the ellipse itself
# turns vertical at the edges when nail_curvature_width == nail_w), extended
# 1 mm past each side along the end chords. Vertical distances are preserved.

def lift_nodes(p):
    n=p.curvature_sections
    if n<4: raise ValueError('curvature_sections must be >=4')
    W=p.nail_w
    xs=[W*i/n for i in range(n+1)]
    zs=[curvature(x,p) for x in xs]
    s0=(zs[1]-zs[0])/(xs[1]-xs[0]); s1=(zs[-1]-zs[-2])/(xs[-1]-xs[-2])
    return [-1.0]+xs+[W+1.0],[zs[0]-s0]+zs+[zs[-1]+s1]


def lift_edge(p):
    """The lift curve as a CadQuery edge in the XZ plane (y = 0)."""
    xs,zs=lift_nodes(p)
    return cq.Edge.makeSpline([cq.Vector(x,0,z) for x,z in zip(xs,zs)])


_LIFT={}
def lift(x, p):
    """Height of the lift curve at x (dense samples of lift_edge)."""
    key=(p.nail_w,p.nail_curvature_width,p.nail_curvature_height,p.curvature_sections)
    if key not in _LIFT:
        q=lift_edge(p).positions(np.linspace(0,1,4001))
        xs=np.array([v.x for v in q]); zs=np.array([v.z for v in q])
        if not np.all(np.diff(xs)>0):
            raise ValueError('Lift curve is not a function of x')
        _LIFT[key]=(xs,zs)
    xs,zs=_LIFT[key]
    return float(np.interp(x,xs,zs))


def lifted_slab(p, z_bot, z_top, floor=None, *, rear_roof=None, follow_cuticle=True):
    """Solid between z_bot and z_top (flat-design heights), lifted by lift(x),
    spanning every x and y of the chip. `floor`: optional (y, z) points with
    y descending, from y where z == z_bot towards the tip; the bottom follows
    them and stays at their last height past the end. `rear_roof` runs from
    the back edge toward the center. The YZ section translates along the lift."""
    spine=lift_edge(p)
    if rear_roof and follow_cuticle and p.back_curvature:
        # Preserve the original XZ arch exactly. Bend only the sweep's Y
        # coordinates so the feathered profile follows the cuticle outline.
        curve=BRepAdaptor_Curve(spine.wrapped).BSpline()
        center=p.nail_w/2
        lo,hi=center-p.back_w/2,center+p.back_w/2
        for i in range(1,curve.NbPoles()+1):
            pole=curve.Pole(i)
            y=back_y(min(hi,max(lo,pole.X())),p)-p.nail_l
            curve.SetPole(i,gp_Pnt(pole.X(),y,pole.Z()))
        spine=cq.Edge(BRepBuilderAPI_MakeEdge(curve).Edge())
    origin=spine.startPoint()
    y_back=p.nail_l+5; y_front=tip_y(p)-trim_extra(p)-2
    V=lambda y,z: cq.Vector(origin.x,y+origin.y,z+origin.z)
    edges=[]
    floor_start = V(y_back,z_bot)
    if floor:
        edges.append(cq.Edge.makeLine(floor_start,V(*floor[0])))
        edges.append(cq.Edge.makeSpline([V(*q) for q in floor]))
        z_end=floor[-1][1]
        edges.append(cq.Edge.makeLine(V(*floor[-1]),V(y_front,z_end)))
    else:
        z_end=z_bot
        edges.append(cq.Edge.makeLine(floor_start,V(y_front,z_bot)))
    edges.append(cq.Edge.makeLine(V(y_front,z_end),V(y_front,z_top)))
    if rear_roof:
        rear_z = rear_roof[0][1]
        edges.append(cq.Edge.makeLine(V(y_front,z_top),V(*rear_roof[-1])))
        edges.append(cq.Edge.makeSpline([V(*q) for q in reversed(rear_roof)]))
        edges.append(cq.Edge.makeLine(V(*rear_roof[0]),V(y_back,rear_z)))
    else:
        rear_z = z_top
        edges.append(cq.Edge.makeLine(V(y_front,z_top),V(y_back,z_top)))
    edges.append(cq.Edge.makeLine(V(y_back,rear_z),V(y_back,z_bot)))
    mk=BRepOffsetAPI_MakePipeShell(cq.Wire.assembleEdges([spine]).wrapped)
    mk.SetMode(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1),gp_Dir(1,0,0)))  # fixed frame
    mk.Add(cq.Wire.assembleEdges(edges).wrapped)
    mk.Build()
    if not mk.IsDone() or not mk.MakeSolid():
        raise RuntimeError('Lifted slab sweep failed')
    s=cq.Shape.cast(mk.Shape())
    if not s.isValid() or s.Volume()<=0:
        raise RuntimeError('Lifted slab invalid')
    return s


def tip_roof_clip(p, depth=0.0):
    """Round the tip roof down to the original underside at the trimmed tip."""
    length = p.tip_top_taper_l
    if length < 0 or tip_y(p) + length >= p.nail_l - p.back_taper_l:
        raise ValueError('tip_top_taper_l must leave room between the two roof tapers')
    top = p.nail_h + ROOF_CUT_CLEARANCE
    edge = p.nail_h - p.tip_h - 0.02
    roof = [(p.nail_l - length + length * math.sin(theta),
             edge + (top - edge) * math.cos(theta))
            for theta in np.linspace(math.pi / 2, 0, 32)]
    if depth:
        roof = offset_curve(roof, -depth)
    clip = lifted_slab(p, -4, top - depth, rear_roof=roof, follow_cuticle=False)
    return clip.mirror('XZ').translate(cq.Vector(0, p.nail_l + tip_y(p), 0))


def round_side_shoulders(shape, p, depth=0.0):
    """Round the top toward each side without changing the lifted underside."""
    width = p.side_taper_w
    if not width:
        return shape
    if not 0 < width < p.nail_w / 2 - depth or not 0 < p.side_edge_h < p.nail_h:
        raise ValueError('Invalid side shoulder width or edge thickness')
    y = tip_y(p) - trim_extra(p) - 2
    z_hi = p.nail_h + p.nail_curvature_height + 5
    z_top = p.nail_h + ROOF_CUT_CLEARANCE
    reach = cq.Vector(0, p.nail_l + 5 - y, 0)
    cutters = []
    for sign in (-1, 1):
        edge_x = p.nail_w / 2 + sign * (p.nail_w / 2 - depth)
        curve = []
        for theta in np.linspace(0, math.pi / 2, 48):
            x = edge_x - sign * width * (1 - math.sin(theta))
            z = p.side_edge_h + (z_top - p.side_edge_h) * math.cos(theta)
            curve.append(cq.Vector(x, y, lift(x, p) + z - depth))
        outside = cq.Vector(edge_x + sign * (depth + 1), y, curve[-1].z)
        top_outside = cq.Vector(outside.x, y, z_hi)
        top_inside = cq.Vector(curve[0].x, y, z_hi)
        edges = [cq.Edge.makeSpline(curve),
                 cq.Edge.makeLine(curve[-1], outside),
                 cq.Edge.makeLine(outside, top_outside),
                 cq.Edge.makeLine(top_outside, top_inside),
                 cq.Edge.makeLine(top_inside, curve[0])]
        face = cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))
        cutters.append(cq.Solid.extrudeLinear(face, reach))
    return shape.cut(*cutters).clean()


# ---------------------------------------------------------------- CAD

def prism(poly, z0, h):
    pts=list(orient(poly,1.0).exterior.coords)[:-1]
    return cq.Workplane('XY',origin=(0,0,z0)).polyline(pts).close().extrude(h).val()


def tall(face_or_poly, p):
    """Vertical prism through the whole lifted chip."""
    zmax=max(lift_nodes(p)[1])
    if isinstance(face_or_poly,Polygon):
        return prism(face_or_poly,-5,p.nail_h+zmax+10)
    return cq.Solid.extrudeLinear(face_or_poly,cq.Vector(0,0,p.nail_h+zmax+10)
                                  ).translate(cq.Vector(0,0,-5))


def inset_face(face, d, step=0.2):
    """Planar face inset by d: the shapely buffer of the outline, split where
    the outline's own edges meet and fitted with one spline per piece. (A
    single periodic spline, or joins at arbitrary places, make the top round
    fail; OCC's 2D offset fails on this wire.)"""
    w=face.outerWire()
    pts=w.positions(np.linspace(0,1,2400,endpoint=False))
    ring=Polygon([(q.x,q.y) for q in pts]).buffer(0).buffer(-d).exterior
    L=ring.length
    cuts=sorted({round(ring.project(Point(v.X,v.Y)),6) for v in w.Vertices()})
    cuts=[c for i,c in enumerate(cuts) if i==0 or c-cuts[i-1]>0.5]
    edges=[]
    for a,b in zip(cuts,cuts[1:]+[cuts[0]+L]):
        k=max(3,int(np.ceil((b-a)/step)))
        P=[ring.interpolate((a+(b-a)*i/k)%L) for i in range(k+1)]
        edges.append(cq.Edge.makeSpline([cq.Vector(q.x,q.y,0) for q in P]))
    return cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))


def round_top(shape, z_top, r, p, inset=0.0):
    """Fillet every edge of the lifted top surface (flat-design height z_top).
    `inset`: how much smaller r is than top_fillet (for the error message)."""
    if r<=0: return shape
    def on_top(f):
        if f.geomType()=='PLANE': return False
        c=f.positionAt(0.5,0.5)
        return abs(c.z-(z_top+lift(c.x,p)))<1e-3
    edges=[e for f in shape.Faces() if on_top(f) for e in f.Edges()]
    if not edges: raise RuntimeError('No top edges to round')

    def attempt(rr):
        try:
            out=shape.fillet(rr,edges)
            return out if out.isValid() else None
        except Exception:
            return None

    out=attempt(r)
    if out is not None: return out
    # The round fails where the arch drops steeply at the sides. Find the
    # largest top_fillet that still fits, in 0.1 mm steps, for the message.
    fit=None
    for k in range(1,int(r/0.1)):
        if attempt(r-0.1*k) is not None:
            fit=round(r-0.1*k+inset,2); break
    W=p.nail_w
    slope=math.degrees(math.atan(max(abs(lift(0.02,p)-lift(0,p)),
                                     abs(lift(W,p)-lift(W-0.02,p)))/0.02))
    which='top round' if inset==0 else 'inner top round (cavity clearance)'
    hint=(f'The nearest smaller top_fillet that works is {fit} mm.' if fit
          else 'No top_fillet down to 0.1 mm works.')
    raise ValueError(
        f'top_fillet={p.top_fillet} mm could not be built on this nail '
        f'curvature ({which} failed). The top drops at about {slope:.0f} deg '
        f'at the sides (nail_curvature_height={p.nail_curvature_height}, '
        f'nail_curvature_width={p.nail_curvature_width}); large rounds fail '
        f'there, and OpenCascade also fails at some sizes in between. {hint} '
        f'Change top_fillet (smaller, or try 0.1 mm either way) or lower '
        f'nail_curvature_height.')


def valve1_z(p, shape, sx, y0, y1):
    """Highest centre height for valve 1 (as close to the roof as possible)
    that keeps wall_th to the outer surface, including under the top round."""
    t=p.wall_th; vr=p.valve1_diameter/2
    ls=(lift(sx-vr,p),lift(sx+vr,p))
    shell=shape.Shells()[0].wrapped

    def ok(z):
        cyl=cq.Solid.makeCylinder(vr,y1-y0,cq.Vector(sx,y0,z),cq.Vector(0,1,0))
        d=BRepExtrema_DistShapeShape(cyl.wrapped,shell); d.Perform()
        return d.Value()>=t+0.005

    z_hi=p.nail_h-t-vr+min(ls)       # just under the ceiling
    z_lo=t+vr+max(ls)                # just above the floor
    if ok(z_hi): return z_hi
    if not ok(z_lo):
        raise ValueError('Valve 1 cannot keep wall_th from the outer surface')
    for _ in range(25):
        zm=(z_lo+z_hi)/2
        if ok(zm): z_lo=zm
        else: z_hi=zm
    return z_lo


def make_body_and_cavity_space(p, face):
    """Build the trimmed outer shell envelope and its inset cavity space."""
    t=p.wall_th; H=p.nail_h; R=p.top_fillet
    if H<=2*t or p.nail_curvature_width<p.nail_w:
        raise ValueError('Invalid thickness or curvature width')
    if R>0:
        if R>=p.tip_h:
            raise ValueError('top_fillet must be smaller than tip_h')
        # A fillet >= a plan-view corner radius degenerates around that corner.
        if p.back_corner_r>0 and R>p.back_corner_r-0.05:
            raise ValueError('top_fillet must be smaller than back_corner_r')
    yT=tip_y(p); E=trim_extra(p)
    curve=bottom_curve(p)
    rear=cuticle_curve(p)
    zmax=max(lift_nodes(p)[1])
    tip_cut=lambda dy: cq.Solid.makeBox(p.nail_w+4,E+3,H+zmax+20,
                                       cq.Vector(-2,yT+dy-E-3,-10))

    # Body: outline prism inside the lifted slab whose bottom thins towards
    # the tip (top stays at nail_h). Round the top outline edges, then trim
    # the tip with a vertical plane at y=tip_y: a flat, sharp-edged tip.
    slab=lifted_slab(p,0,H,curve)
    shape=tall(face,p).intersect(slab)
    shape=round_top(shape,H,R,p)
    shape=shape.cut(tip_cut(0))
    if rear:
        shape=shape.intersect(lifted_slab(p,-4,H+ROOF_CUT_CLEARANCE,rear_roof=rear)).clean()
    if p.tip_top_taper_l:
        shape=shape.intersect(tip_roof_clip(p)).clean()
    shape=round_side_shoulders(shape,p)
    if not shape.isValid() or len(shape.Solids())!=1:
        raise RuntimeError('Outer body invalid')
    body=shape

    # Cavity space: everything >= wall_th inside the outer surface, measured
    # like the flat design (sides inset, floor and roof shifted vertically).
    # Its top round has radius R - wall_th, concentric to the outer round.
    # Sides inset 0.01 more: the outer spiral loop sits exactly wall_th in,
    # and exactly coincident side faces make the channel cut come out empty.
    # Rounded before the floor is added: over the taper the space gets
    # thinner than the round.
    ti=t+0.01
    keep=tall(inset_face(face,ti),p).intersect(lifted_slab(p,-4,H-t))
    keep=round_top(keep,H-t,R-ti,p,ti) if R>ti else keep
    keep=keep.cut(tip_cut(t))
    keep=keep.intersect(lifted_slab(p,t,H+zmax+5,offset_curve(curve,t)))
    if rear:
        keep=keep.intersect(lifted_slab(p,-4,H-t+ROOF_CUT_CLEARANCE,
                                      rear_roof=offset_curve(rear,-t))).clean()
    if p.tip_top_taper_l:
        keep=keep.intersect(tip_roof_clip(p,t)).clean()
    keep=round_side_shoulders(keep,p,t)
    if not keep.isValid() or len(keep.Solids())!=1:
        raise RuntimeError('Cavity space invalid')

    return shape, keep


def back_electrodes(body, p, res_poly, *, flat=False, centers=None, block_angle=45):
    """Add the rear electrode blocks and return the blank and its electrode bores."""
    t=p.wall_th; H=p.nail_h; R=p.top_fillet
    # Two electrode blocks on the curved back wall, their tops
    # electrode_block_drop below the nail top. Exactly flush tops leave
    # hairline faces where the top round blends into the top, which break the
    # STEP file. Fused before the reservoir cut, which trims any overlap into it.
    side=2*t+p.electrode_diameter
    height=3*t+p.electrode_diameter
    if height>=H: raise ValueError('Electrode block too tall')
    cx=p.nail_w/2
    if centers is None:
        centers=[cx-p.electrode_distance/2,cx+p.electrode_distance/2]
    half_width=p.nail_w/2 if flat else p.back_w/2-p.back_corner_r
    if any(abs(x-cx)+side/2>half_width for x in centers):
        raise ValueError('Electrode blocks run past the back corners')
    # Inner face reaches past the top round so the block sits on the wall
    # over its full height (the reservoir cut trims anything inside it).
    reach=max(R,0.0)+0.3
    if not 0<p.electrode_block_drop<height:
        raise ValueError('electrode_block_drop must be > 0 and below the block height')
    mount_drop=0.45 if p.back_taper_l and not flat else 0.0
    blk=(cq.Solid.makeBox(p.nail_w, 2*side+reach, height-p.electrode_block_drop,
                          cq.Vector(0,p.nail_l-side-reach,H-height)) if flat else
         lifted_slab(p,H-height-mount_drop,H-p.electrode_block_drop-mount_drop))
    wall_y=lambda x, inset=0.0: p.nail_l-inset if flat else back_y(x,p,inset)
    bottom_round=p.electrode_block_bottom_fillet
    if not 0<=bottom_round<min(side,height-p.electrode_block_drop):
        raise ValueError('Electrode block bottom fillet is too large')
    for x in centers:
        yw=wall_y(x)
        yi=min(wall_y(x-side/2),wall_y(x+side/2))-reach
        rect=box(x-side/2,yi,x+side/2,yw+side)
        block=tall(rect,p).intersect(blk)
        if bottom_round:
            blend_edges=[]
            for edge in block.Edges():
                q=edge.positionAt(0.5)
                lift_z=0 if flat else lift(q.x,p)
                bottom=H-height-mount_drop+lift_z
                top=H-p.electrode_block_drop-mount_drop+lift_z
                if abs(q.y-yw-side)<1e-5 and abs(q.z-bottom)<1e-3:
                    blend_edges.append(edge)
                if mount_drop and abs(q.y-yi)<1e-5 and abs(q.z-top)<1e-3:
                    blend_edges.append(edge)
            if len(blend_edges)!=(2 if mount_drop else 1):
                raise RuntimeError('Could not locate the electrode block blend edges')
            block=block.fillet(bottom_round,blend_edges)
        body=body.fuse(block)

    if flat:
        start=p.nail_l+side+1
        end=p.nail_l-t-0.35
        bores=[cq.Solid.makeCylinder(
            p.electrode_diameter/2, start-end, cq.Vector(x,start,H/2), cq.Vector(0,-1,0),
        ) for x in centers]
        return body,bores

    # Electrode bores in YZ. The bore stops just after breaking
    # through the reservoir's curved inner wall instead of running to the
    # reservoir center, so it never reaches the bottom wall.
    bores=[]
    re=p.electrode_diameter/2
    angle=math.radians(block_angle)
    c,s=math.cos(angle),math.sin(angle)
    direction=cq.Vector(0,-c,-s)
    for x in centers:
        yb0=wall_y(x)+side/2
        faces=[wall_y(x+dx,t) for dx in (-re,0,re)]
        face_min,face_max=min(faces),max(faces)
        rx0,rx1=x_limits(res_poly,face_min-0.3)
        if x-re<rx0 or x+re>rx1:
            raise ValueError('Electrode bore misses the reservoir')
        # Push the entire tilted end cap past the inner face.
        yend=face_min-re*s-re
        dy=yb0-yend
        if H-mount_drop-dy*s/c-re*c < t:
            raise ValueError('Electrode bore would penetrate the bottom wall')
        if H-mount_drop-(yb0-face_max)*s/c+re/c > H-t:
            raise ValueError('Electrode bore enters above the reservoir ceiling')
        extra=3*p.electrode_diameter
        origin=cq.Vector(x,yb0,H-mount_drop+(0 if flat else lift(x,p)))-direction.multiply(extra)
        bores.append(cq.Solid.makeCylinder(re,dy/c+extra,
                                            origin,direction))
    return body, bores


def make_chip(p):
    """Build the curved chip and return (solid, spiral path, outline)."""
    face,outline=make_outline(p)
    path,ry=make_spiral_path(p,outline)
    w=p.channel_w; t=p.wall_th; H=p.nail_h
    y0=bottom_curve(p)[0][0]
    zmax=max(lift_nodes(p)[1])
    shape,keep=make_body_and_cavity_space(p,face)
    res_poly=spiral_frame(p,outline)[-1]
    body,electrodes=back_electrodes(shape,p,res_poly)

    # Channels: one prism from the offset centerline polygon, clipped to the
    # cavity space (roof, floor following the taper, top round).
    front,connector,hole_xy=make_front_path(p,outline)
    if p.hole_diameter>w:
        raise ValueError('hole_diameter must not exceed channel_w')
    chan_poly=make_channel_polygon(p,outline,path)
    ymin=min(q[1] for q in chan_poly.exterior.coords)
    open_h=H-t-floor_z(ymin,p)
    if open_h<0.5*(H-2*t):
        raise ValueError(f'Refill channel too shallow over the taper ({open_h:.2f} mm)')
    if path[-1][1]-p.valve2_diameter/2<y0:
        raise ValueError('Exit hole lies in the taper; shorten taper_l')
    channel=tall(chan_poly,p).intersect(keep)
    if not channel.isValid() or len(channel.Solids())!=1:
        raise RuntimeError('Channel cavity is not one valid solid')
    body=body.cut(channel)

    # Reservoir: the cavity space behind y=ry (follows the curved electrode wall).
    res=keep.intersect(cq.Solid.makeBox(p.nail_w+4,p.nail_l+5-ry,H+zmax+20,
                                        cq.Vector(-2,ry,-10)))
    body=body.cut(res)

    # Valve 1 runs along +Y, from spiral start into reservoir, as high as the
    # wall to the outer surface (and the top round) allows.
    sx,sy=path[0]
    vz=valve1_z(p,shape,sx,sy,ry+0.2)
    body=body.cut(cq.Solid.makeCylinder(p.valve1_diameter/2,ry+0.2-sy,
        cq.Vector(sx,sy,vz),cq.Vector(0,1,0)))

    # Inlet hole through the top wall at the free end of the front channel,
    # drilled from above the top down to channel mid-height.
    hx,hy=hole_xy
    zm=(floor_z(hy,p)+H-t)/2+lift(hx,p)
    body=body.cut(cq.Solid.makeCylinder(p.hole_diameter/2,H+zmax+1-zm,
        cq.Vector(hx,hy,zm),cq.Vector(0,0,1)))

    # Vertical outlet through the bottom wall only, at the spiral center.
    ex,ey=path[-1]; vr2=p.valve2_diameter/2
    ls=[lift(ex+d,p) for d in (-vr2,0,vr2)]
    body=body.cut(cq.Solid.makeCylinder(vr2,max(ls)-min(ls)+t+0.2,
        cq.Vector(ex,ey,min(ls)-0.1),cq.Vector(0,0,1)))

    body=body.cut(*electrodes)
    body=body.clean()
    if not body.isValid() or len(body.Solids())!=1:
        raise RuntimeError('CAD solid invalid')
    return body,path,outline


def check_real_step(filepath,p,path,outline):
    """Reopen exported STEP and inspect actual channel centerline cavities."""
    imported=cq.importers.importStep(str(filepath)).val()
    if not imported.isValid() or len(imported.Solids())!=1:
        raise RuntimeError('Reimported STEP not a single valid solid')
    front,connector,_=make_front_path(p,outline)
    samples=[]
    for line in (path,front,connector):
        ls=LineString(line)
        n=max(3,int(ls.length))
        samples+=[ls.interpolate((j+0.5)/n,normalized=True) for j in range(n)]
    blocked=[]
    for q in samples:
        # Mid-height between the local floor and the ceiling.
        z=(floor_z(q.y,p)+p.nail_h-p.wall_th)/2+lift(q.x,p)
        if imported.isInside(cq.Vector(q.x,q.y,z),1e-4):
            blocked.append((round(q.x,3),round(q.y,3)))
    if blocked:
        raise RuntimeError(f'STEP has blocked spiral samples: {blocked}')
    return imported,len(samples)


def build(p, name):
    """Build, export and verify the curved chip as output/<name>.step."""
    curved,path,outline=make_chip(p)
    OUTPUT_DIR = Path(__file__).resolve().parents[2] / 'output'
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUTPUT_DIR / f'{name}.step'
    cq.exporters.export(curved,str(output))
    reimported,n=check_real_step(output,p,path,outline)
    hc=p.nail_h-2*p.wall_th
    res_poly=spiral_frame(p,outline)[-1]
    front,conn,_=make_front_path(p,outline)
    L=LineString(path).length
    print('STEP VERIFIED:',output)
    print('Solid valid:',reimported.isValid(), 'solid count:',len(reimported.Solids()))
    print(f'Spiral length: {L:.1f} mm, ~{L*p.channel_w*hc:.0f} uL')
    print(f'Front channel: {LineString(front).length:.1f} mm, '
          f'~{LineString(front).length*p.channel_w*hc:.0f} uL')
    print(f'Reservoir: ~{res_poly.area*hc:.0f} uL')
    print('Checked cavity samples:',n)
    return curved


if __name__=='__main__':
    # Per-finger parameters live in spiral_index.py and spiral_thumb.py.
    from .spiral_index import params as index_params
    from .spiral_thumb import params as thumb_params
    build(index_params(),'spiral_index')
    build(thumb_params(),'spiral_thumb')
