"""Zheng: iron-red ceramic leopard, with a bronze horn and five whip tails."""
import math

from materials import guardian_palette
from beasts import forms_ch4 as form

LEGS = {
    "Front.L": ((-.65,.36,1.33),(-.60,.38,.72),(-.80,.409,.157),(-.91,.41,.064)),
    "Front.R": ((-.78,-.36,1.34),(-.675,-.39,.71),(-.85,-.421,.157),(-.97,-.42,.064)),
    "Hind.L": ((.74,.32,1.29),(.53,.33,.77),(.88,.35,.195),(.79,.35,.064)),
    "Hind.R": ((.83,-.33,1.31),(.65,-.36,.76),(1.16,-.37,.19),(1.10,-.37,.064)),
}
TRUNK = (
    [(-1.04,0,1.31),(-.82,0,1.34),(-.59,0,1.38),(-.28,0,1.38),(.06,0,1.44),
     (.33,0,1.42),(.62,0,1.38),(.87,0,1.34),(1.04,0,1.30)],
    [(.17,.21),(.402,.452),(.471,.476),(.386,.40),(.264,.303),
     (.273,.28),(.376,.344),(.343,.307),(.063,.083)],
)
NECK = (
    [(-.73,0,1.24),(-.86,0,1.52),(-.99,0,1.78),(-1.098,0,1.975)],
    [(.21,.25),(.327,.291),(.282,.236),(.157,.164)],
)
FACE = (-1.195,0,1.955)
FINISH = ("Fire clay","Carved clay seam","Clay gilded rim","Red clay rim")
SCALE = .98
STUDIO_SIZE = 2.54
CAMERAS = [
    ("concept",(.27,0,1.405),-.88,.071,3.74),
    ("head",(-1.06,-.025,1.96),-.72,.07,1.64),
    ("side",(.44,0,1.30),-.14,.045,4.46),
]
HAZE = (("Chest",(-.82,.32,1.30),(-.66,.44,1.38),(-.44,.54,1.54),.077),)


def whip_paths():
    paths = []
    for i in range(5):
        t = i/4
        paths.append([
            (.89,-.15+.31*t,1.39-.046*t),(1.27,-.24+.51*t,1.49-.15*t),
            (1.34+.55*t,-.12+.26*t,1.88-.47*t),
            (1.42+.88*t,-.02+.27*t,2.39-.92*t),
            (1.75+.91*t,.035+.19*t,2.55-1.13*t),
            (2.04+.80*t,.065+.21*t,2.51-1.26*t),
        ])
    return paths


TAILS = whip_paths()


def skeleton(root):
    return form.skeleton(root,"Zheng",LEGS,(-.84,0,1.51),(-1.07,0,1.87),
                         (-1.13,0,1.78),form.tail_bones(TAILS))


def sculpt(rig):
    a = guardian_palette("Zheng","ceramic",details=(
        ("Mane recess",(.258,.110,.083),.73,.05,"ceramic",0),
        ("Mane base",(.414,.205,.137),.66,.07,"ceramic",0),
        ("Mane crest",(.534,.267,.177),.57,.09,"ceramic",0),
        ("Clay gilded rim",(.65,.404,.253),.51,.31,"bronze",0),
        ("Fired cheek",(.435,.223,.157),.70,.07,"ceramic",0),
        ("Clay fang",(.72,.58,.41),.61,.09,"ceramic",0),
    ),customize=form.flame_finish)
    body = form.quadruped(rig,LEGS,TRUNK,NECK,a["Fire clay"],a["Dark gold bronze"],strong=1.39)
    form.raised_scrolls(rig,body,a["Fired cheek"],[(.72,1.38,.116),(-.60,.79,.098),(.55,1.19,.09)],depth=.009)
    face = form.feline(rig,a,FACE,(1.02,1.08,1.02),"Fire clay","Fired cheek",
                       "Kiln black","Clay fang",ear_height=.15,gape=.039)
    form.ruff(rig,a,-1.24,2.26,("Mane recess","Mane base","Mane crest"),reach=.75,spread=.55)
    horn = form.shape("Single hooked bronze horn",
        [(-1.41,0,2.08),(-1.43,0,2.22),(-1.437,0,2.39),(-1.41,0,2.49),(-1.35,0,2.612)],
        [(.106,.092),(.094,.072),(.064,.050),(.033,.030),(.001,.001)],
        a["Dark gold bronze"],sides=26,flutes=.12)
    rings = [horn]
    for i in range(5):
        z = 2.107+.039*i
        r = .113-.010*i
        points = [(-1.416+.79*r*math.sin(t),r*math.cos(t),z+.018*math.cos(t))
                  for t in (math.tau*j/22 for j in range(23))]
        rings.append(form.cord("Horn ferrule bands",points,.011,a["Rubbed bronze"],7))
    form.attach(rig,"Head","Cast horn and ferrule",rings)
    for i,path in enumerate(TAILS):
        form.tail_skin(rig,i,path,[(.076,.080),(.069,.068),(.055,.054),(.040,.041),
                                  (.024,.024),(.001,.001)],a["Sooted vermilion"],facets=.062,sides=14,steps=5)
    form.center_plate(rig,a,1,(-1.064,0,1.389),.382,.361,FINISH,bulge=.165)
    for i,(sign,side) in enumerate(form.SIDES,2):
        form.side_plate(rig,a,i,"Front."+side,-.742,sign*.509,1.49,sign,.302,.286,FINISH,bulge=.141,forward=.147)
    return a,[body,face],lambda: form.bake_cast(a,"Zheng",
        [(body,form.flow_rosettes),(face,form.rosettes)],"red clay")


def animate(rig):
    form.animate_guardian(rig,LEGS,[len(p)-1 for p in TAILS])
