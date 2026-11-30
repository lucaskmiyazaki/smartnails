import cadquery as cq
import math
from pathlib import Path
# Always write to mechanical/cr1220_battery_holder/output
out=Path(__file__).resolve().parent.parent/'output'
out.mkdir(parents=True,exist_ok=True)
# mm; cap modeled in assembled coordinates
bore=6.30; body_r=7.05; cap_inner=7.25; cap_outer=8.05
base=.65; body_top=4.85; bottom=1.65; roof=5.25; top=6.05

def sector(r0,r1,a0,a1,z,h):
    def pt(r,a): return (r*math.cos(math.radians(a)),r*math.sin(math.radians(a)))
    return cq.Workplane('XY').workplane(offset=z).moveTo(*pt(r0,a0)).lineTo(*pt(r1,a0)).threePointArc(pt(r1,(a0+a1)/2),pt(r1,a1)).lineTo(*pt(r0,a1)).threePointArc(pt(r0,(a0+a1)/2),pt(r0,a0)).close().extrude(h)
body=cq.Workplane('XY').circle(body_r).extrude(body_top).cut(cq.Workplane('XY').workplane(offset=base).circle(bore).extrude(body_top))
for a in (0,180):
    body=body.union(sector(6.8,7.65,a-10,a+10,3.0,.9))
cap=cq.Workplane('XY').workplane(offset=bottom).circle(cap_outer).extrude(top-bottom).cut(cq.Workplane('XY').workplane(offset=bottom).circle(cap_inner).extrude(roof-bottom))
# Constant-height track, open entry; avoids fragile ramp and provides axial clearance.
for a in (0,180):
    cap=cap.cut(sector(7.1,8.3,a-13,a+58,2.8,1.3))
    cap=cap.cut(sector(7.1,8.3,a+32,a+58,bottom-.1,2.6))
cap=cap.union(cq.Workplane('XY').workplane(offset=4.95).circle(2).extrude(.35))
for x in (-1.,1.):
    body=body.cut(cq.Workplane('XY').center(x,0).circle(.45).extrude(base+.1))
    cap=cap.cut(cq.Workplane('XY').workplane(offset=4.85).center(x,0).circle(.45).extrude(1.4))
for a in range(0,46,5):
    overlap=body.intersect(cap.rotate((0,0,0),(0,0,1),-a)).val().Volume()
    print('rotation',a,'overlap',overlap)
    assert overlap<1e-6
cap=cap.rotate((0,0,0),(1,0,0),180).translate((0,0,top))
for name,obj in [('body',body),('cap',cap)]:
    assert obj.val().isValid() and len(obj.solids().vals())==1
    for ext in ('stl','step'):
        cq.exporters.export(obj,str(out/f'cr1220_reinforced_{name}.{ext}'),tolerance=.01,angularTolerance=.08)
