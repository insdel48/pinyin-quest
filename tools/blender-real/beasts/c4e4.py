"""Lu Wu: a massive sandstone tiger with a nine-part bronze tail fan."""
import math

import numpy as np
from mathutils import Vector

from common import bone_parent, merge, sphere
from form import spiral_relief
from kit import DOME, SHOULDER, armor
from materials import guardian_palette
from beasts import forms_ch4 as form

SCALE = 1.33
# Move the casting back and left within the fixed battle camera.
CAST_ORIGIN = Vector((-.21,.47,0))
STUDIO_SIZE = 4.03
LEGS = {
    "Front.L": ((-.62,.425,1.29),(-.59,.492,.70),(-.78,.526,.174),(-.89,.53,.067)),
    "Front.R": ((-.70,-.428,1.29),(-.66,-.50,.69),(-.89,-.56,.172),(-1.015,-.56,.067)),
    "Hind.L": ((.72,.397,1.25),(.50,.46,.72),(.863,.515,.187),(.75,.52,.067)),
    "Hind.R": ((.78,-.399,1.25),(.59,-.48,.71),(1.145,-.52,.182),(1.03,-.53,.067)),
}
TRUNK = (
    [(-1.02,0,1.32),(-.81,0,1.37),(-.55,0,1.40),(-.20,0,1.40),(.11,0,1.41),
     (.39,0,1.41),(.68,0,1.36),(.91,0,1.33),(1.07,0,1.33)],
    [(.258,.319),(.528,.564),(.613,.557),(.561,.492),(.467,.415),
     (.428,.380),(.507,.402),(.436,.349),(.089,.105)],
)
NECK = (
    [(-.73,0,1.21),(-.88,0,1.48),(-.99,0,1.727),(-1.102,0,1.924)],
    [(.315,.319),(.410,.352),(.315,.282),(.169,.174)],
)
FINISH = ("Amber jade","Carved bronze shadow","Gilt border","Amber relief")
CAMERAS = [
    ("concept",(.26,1.00,2.14),-.69,.062,5.42),
    ("head",(-1.72,.62,2.45),-.75,.066,2.45),
    ("side",(.21,.92,2.03),-.13,.058,5.82),
]
HAZE = (
    ("Chest",(-.77,.42,1.37),(-.56,.57,1.47),(-.37,.62,1.61),.089),
    ("Head",(-1.21,.27,1.96),(-1.09,.36,2.04),(-.94,.40,2.15),.064),
    ("Spine",(.59,.33,1.53),(.78,.47,1.64),(.98,.51,1.74),.066),
)


def fan_paths():
    paths = []
    for i in range(9):
        t = i/8
        root = (.75+.14*t,-.31+.68*t,1.56-.08*t)
        if i == 0:
            paths.append([root,(1.04,-.34,1.50),(1.42,-.39,1.52),(1.71,-.38,1.56),
                          (1.98,-.35,1.74),(2.13,-.36,1.77)])
            continue
        end = Vector((1.10+1.53*t,.17+1.46*t,1.97+1.06*t))
        bend = Vector((.97+1.34*t,-.25+.50*t,1.49-.20*t))
        rise = Vector((1.68+1.95*t,-.07+1.55*t,1.65+1.40*t))
        start = Vector(root)
        path = []
        for j in range(6):
            u = j/5
            v = 1-u
            path.append(tuple(start*v**3 + bend*(3*v*v*u) + rise*(3*v*u*u) + end*u**3))
        paths.append(path)
    return paths


TAILS = fan_paths()


def skeleton(root):
    return form.skeleton(root,"Lu Wu",LEGS,(-.84,0,1.49),(-1.07,0,1.86),(-1.16,0,1.76),
                         form.tail_bones(TAILS))


def bronze_fan(rig,a):
    tail_meshes = []
    for i,path in enumerate(TAILS):
        growth = .78 + .24*i/8
        sizes = [(w*growth,d*growth) for w,d in
                 ((.089,.101),(.095,.109),(.094,.102),(.076,.084),(.045,.049),(.002,.003))]
        tail_meshes.append(form.tail_skin(rig,i,path,sizes,a["Tail bronze"],facets=.19,
                                         normal=(0,1,-.23),sides=12,steps=4))
        stations = form.smooth_path(form.profile(path,sizes),4)
        rings = [(p,w*1.065,d*1.065) for p,w,d in stations[-5:]]
        cap = form.sweep("Integrated gilt tail point",rings,a["Gilt border"],12,normal=(0,1,-.23))
        bone_parent(cap,rig,f"Tail.{i+1:02d}.5")
    for sign,_ in form.SIDES:
        xx,yy,zz = .76,sign*.361,1.58
        volute = spiral_relief("Saddle hinge in amber stone",(xx,yy,zz),
            ((sign,0,.05),(0,0,1)),.123,.014,1.26,.017,a["Amber relief"])
        bone_parent(volute,rig,"Spine")

    # Join the UV bake island set while preserving each shaft's independent weights.
    for tail in tail_meshes:
        tail.modifiers.remove(tail.modifiers[0])
    engraved = merge("Nine individually skinned engraved castings",tail_meshes)
    engraved.modifiers.new("Tail armature","ARMATURE").object = rig
    return engraved


def tail_engraving(x,y,z,nx,ny,nz):
    u = (z-.49*x+.24*y)/.24
    v = (x+.35*z+.78*y)/.18
    curls,rim = form.scales(u,v)
    ring = abs((u+.085*np.sin(v*math.tau))%1-.5)
    return np.maximum(curls*.91,np.clip((.11-ring)*16,0,1)),np.maximum(
        rim*.90,np.clip((.14-abs(ring-.19))*11,0,1))


def crown(rig,a):
    branches = []
    for sign,_ in form.SIDES:
        for i in range(2):
            x,y,z = -1.335+.115*i,sign*(.117+.072*i),2.073+.032*i
            branches.append(form.shape("Raised prong of the tiger crown",
                [(x,y,z),(x-.010,y+sign*.04,z+.108),(x+.038,y+sign*.085,z+.174),
                 (x+.10,y+sign*.12,z+.241-.024*i)],
                [(.031,.052),(.044,.051),(.027,.037),(.001,.003)],a["Gilt border"],
                normal=(0,sign,.2),sides=11,flutes=.14))
    branches.append(sphere("Raised amber cabochon",(-1.443,0,2.058),(.058,.070,.057),
                           a["Amber relief"],20,12))
    form.center_plate(rig,a,1,(-1.407,0,2.117),.243,.166,FINISH,bone="Head",bulge=.115,
                      pattern="mask",outline=DOME,additions=branches)


def saddle_plate(rig,a):
    # The detachable saddle closes around the rump under the tails.
    rings = []
    for x,width,fall in ((.574,.520,0),(.662,.539,.017),(.851,.549,.027),
                         (1.004,.514,.056),(1.092,.435,.091)):
        rings.append([(x,width*math.sin(t),1.833-fall-.243*(1-math.cos(t)))
                      for t in (-1.32+2.64*j/24 for j in range(25))])
    return_wrap = form.surface("Elliptic bronze saddle return",rings,a["Amber jade"],
                               closed=False,cap=False)
    edges = [form.cord("Saddle return rolled gilt edge",ring,.023,a["Gilt border"],7)
             for ring in (rings[0],rings[-1])]
    armor(rig,a,5,"Spine",(.829,0,1.724),(.299,0,-.070),(0,.515,0),SHOULDER,.157,
          form.THUNDER,[return_wrap,*edges],finish=FINISH,detail=.72,depth_scale=.86)


def sculpt(rig):
    a = guardian_palette("Lu Wu","sandstone",details=(
        ("Mane recess",(.345,.226,.119),.73,.05,"sandstone",0),
        ("Mane base",(.536,.372,.230),.66,.07,"sandstone",0),
        ("Mane crest",(.651,.481,.310),.57,.09,"sandstone",0),
        ("Mouth interior",(.096,.047,.034),.78,.04,"leather",0),
        ("Carved sand crests",(.65,.47,.27),.66,.08,"sandstone",0),
        ("Pale tiger cheeks",(.70,.542,.344),.78,.05,"sandstone",0),
        ("Burnt stone",(.196,.123,.076),.73,.07,"sandstone",0),
        ("Tiger ivory",(.82,.69,.49),.62,.10,"sandstone",0),
        ("Amber jade",(.53,.305,.125),.46,.37,"jade",0),
        ("Amber relief",(.77,.484,.169),.36,.39,"jade",0),
        ("Gilt border",(.66,.439,.220),.51,.77,"bronze",0),
        ("Carved bronze shadow",(.204,.129,.066),.68,.53,"bronze",0),
        ("Tail bronze",(.452,.348,.219),.51,.72,"metal",0),
    ),customize=form.flame_finish)
    body = form.quadruped(rig,LEGS,TRUNK,NECK,a["Body"],a["Gilt border"],strong=1.72)
    face = form.feline(rig,a,(-1.205,0,1.919),(1.20,1.31,1.06),"Body","Pale tiger cheeks",
                       "Burnt stone","Tiger ivory",ear_height=.08,gape=.075)
    form.ruff(rig,a,-1.22,2.100,("Mane recess","Mane base","Mane crest"),reach=.77,spread=.61)
    form.raised_scrolls(rig,body,a["Carved sand crests"],[
        (.59,1.38,.153),(.83,1.19,.131),(-.61,.99,.123),(-.71,.53,.103)],
        depth=.012)
    tails = bronze_fan(rig,a)
    crown(rig,a)
    form.center_plate(rig,a,2,(-1.128,0,1.371),.449,.407,FINISH,pattern="mask",bulge=.191)
    for i,(sign,side) in enumerate(form.SIDES,3):
        form.side_plate(rig,a,i,"Front."+side,-.655,sign*.637,1.497,sign,.329,.333,FINISH,bulge=.160)
    saddle_plate(rig,a)
    return a,[body,face,tails],lambda: form.bake_cast(a,"Lu Wu",
        [(body,form.volutes),(face,form.tiger_face),(tails,tail_engraving,"gilt bronze")],"gold sandstone")


def animate(rig):
    form.animate_guardian(rig,LEGS,[len(p)-1 for p in TAILS],drop=.64,rise_limit=.009)
    rig.location = CAST_ORIGIN
