"""Kui ox. A heavy low-drawn bronze body, crescent horns and thunder plates."""
import math

import numpy as np

from common import bone_parent, cord, sphere
from form import spiral_relief
from kit import SHOULDER, armor, cast_union
from materials import guardian_palette
from beasts.forms_ch2 import (KITE, SIDES, THUNDER, carved_lock, flowing_toolmarks, abraded_swatches, ears, eyes, fitted_plate, fixture, horn, legs_from, loft,
                             move, rig_for, sculpt_castings, swatch, tail_lofts,
                             torso, trace)

SCALE = (1, 1, .90)
STUDIO_SIZE = 3.05
CAMERAS = [("concept",(-.02,0,1.48),-.70,.038,4.64)]
HAZE = (("Front.L",(-.91,.77,2.29),(-.69,.84,2.48),(-.46,.80,2.60),.10),
        ("Spine",(.60,.57,2.30),(.83,.68,2.44),(1.02,.65,2.58),.10))
LEGS = legs_from(
    ((-.95,.578,1.67),(-1.18,.605,.76),(-1.07,.65,.253),(-1.32,.657,.082)),
    ((1.03,.531,1.51),(.80,.548,.80),(1.21,.599,.260),(1.03,.61,.076)),stagger=.19)
TAIL = [(1.46,0,1.85),(1.86,.018,1.51),(2.085,.14,1.55),(2.10,.20,2.00)]
JOINTS = [(1.08,0,1.73),(-.68,0,1.87),(-1.18,0,2.02),(-1.62,0,2.10),
          (-1.65,0,1.97),(-2.03,0,1.81)]
DETAILS = (
    swatch("Stone",(.206,.185,.166),.52,.62,"metal"),
    swatch("Hammered mane",(.268,.213,.158),.54,.65,"metal"),
    swatch("Highlight",(.37,.295,.192),.51,.72,"metal"),
    swatch("Recess",(.077,.055,.052),.75,.32),
    swatch("Metal",(.461,.294,.205),.50,.68,"metal"),
    swatch("Rim",(.65,.438,.255),.38,.76,"metal"),
    swatch("Claw",(.33,.246,.177),.42,.72,"metal"),
    swatch("Scale",(.221,.266,.233),.60,.60,"bronze"),
    swatch("Inlay",(.53,.377,.218),.44,.67,"metal"),
)
FINISH=("Scale","Recess","Rim","Inlay")


def skeleton(root):
    return rig_for(root,"Kui thunder ox skeleton",JOINTS,TAIL,LEGS)


def marks(x,y,z,nx,ny,nz):
    paths=[
        [(-1.39,1.92),(-1.14,1.59),(-1.02,1.58),(-1.17,1.38),(-.97,1.25),(-1.07,1.06)],
        [(-.90,1.10),(-.94,.87),(-.85,.78),(-.98,.63),(-.87,.53),(-.95,.32)],
        [(-.71,1.91),(-.45,1.77),(-.28,1.51),(-.43,1.51),(-.24,1.31),(-.39,1.17)],
        [(-.21,2.05),(.10,1.89),(.36,1.68),(.18,1.67),(.53,1.47),(.42,1.36)],
        [(.44,2.16),(.78,1.99),(1.11,1.74),(.93,1.70),(1.18,1.49),(1.14,1.37)],
        [(.82,1.42),(.89,1.24),(1.05,1.11),(.98,1.02),(1.20,.85),(1.26,.58),(1.37,.48)],
    ]
    side=np.clip((abs(ny)-.16)*2.3,0,1)
    gold=trace(x,z,paths,.013)*side
    lip=trace(x,z,paths,.030)*side
    grain,raised=flowing_toolmarks(x,y,z,nx,ny,nz,scale=2.85)
    return np.maximum(.80*gold,.27*raised), 1.23*raised-1.30*grain+lip*.35-gold*.87


def forehead_marks(x,y,z,nx,ny,nz):
    incised,raised=flowing_toolmarks(x,y,z,nx,ny,nz,scale=3.8)
    return .15*raised, .83*raised-.86*incised


def face(rig,a):
    stone=a["Stone"]
    pieces=[
        loft("Broad poll and lowered wedge of the bovine cheek",
             [(-1.24,0,2.10),(-1.49,0,2.17),(-1.72,0,2.08),(-1.97,0,1.91),(-2.18,0,1.81)],
             [(.27,.33),(.455,.377),(.378,.302),(.277,.192),(.253,.143)],stone,sides=33),
        sphere("Masseter of the ox",(-1.59,.25,1.96),(.35,.212,.276),stone,23,14,rotation=(0,.31,.09)),
        sphere("Masseter of the ox",(-1.59,-.25,1.96),(.35,.212,.276),stone,23,14,rotation=(0,.31,-.09)),
    ]
    cast=cast_union("Great bison poll and broad muzzle",pieces,stone,.010,5300)
    bone_parent(cast,rig,"Head")
    eyes(rig,a,(-1.864,.414,2.173),size=1.08)
    muzzle=[sphere("Dark coriaceous muzzle",(-2.213,0,1.820),(.091,.258,.129),a["Claw"],28,14)]
    jaw=[loft("Heavy bowed mandible",[(-1.49,0,1.83),(-1.72,0,1.68),(-2.00,0,1.66),(-2.19,0,1.713)],
              [(.22,.154),(.29,.130),(.235,.104),(.17,.063)],stone)]
    for sign,_ in SIDES:
        muzzle.extend([
            sphere("Oval flaring nostril",(-2.269,sign*.125,1.850),(.014,.054,.035),a["Recess"],16,9,
                   rotation=(.34*sign,0,0)),
            cord("Rolled nostril wing",[(-2.263,sign*.071,1.848),(-2.268,sign*.119,1.889),
                 (-2.247,sign*.169,1.878),(-2.227,sign*.202,1.831)],.017,a["Highlight"],8,3),
            cord("Long bovine lip", [(-2.255,sign*.163,1.749),(-2.137,sign*.226,1.728),
                 (-1.972,sign*.265,1.744),(-1.784,sign*.339,1.807)],.018,a["Recess"],8,3),
        ])
    ring=[(-2.275-.061*math.sin(t), .092*math.cos(t),1.746-.125*math.sin(t))
          for t in (math.tau*i/28 for i in range(29))]
    muzzle.append(cord("Cast nose ring",ring,.025,a["Rim"],10,2))
    for sign,_ in SIDES:
        muzzle.append(cord("Forged supraorbital ridge",[(-1.988,sign*.267,2.066),
            (-1.924,sign*.331,2.159),(-1.83,sign*.399,2.218),
            (-1.696,sign*.427,2.270)],.038,a["Stone"],10,3))
    fixture("Nose leather and cast ring",rig,"Head",muzzle)
    fixture("Hinged bovine mandible",rig,"Jaw",jaw)
    ears(rig,a,(-1.48,.304,2.22),(-1.25,.747,2.25),width=.140)
    for sign,_ in SIDES:
        horn(rig,a,"Sweeping copper crescent",
             [(-1.53,sign*y,z) for y,z in ((.277,2.35),(.565,2.33),(.863,2.51),
                    (1.005,2.792),(.955,3.075),(.790,3.259),(.630,3.341))],
             [(.235,.225),(.239,.221),(.206,.188),(.161,.135),(.116,.090),(.052,.041),(.002,.003)],
             normal=(1,0,0),groove=.027)
    return cast


def mane(rig,a):
    for sign,label in SIDES:
        mane=[]
        for i in range(13):
            t=i/12
            x=-1.55+.24*t
            y=.37+.333*math.sin(math.pi*t*.81)
            z=2.66-1.10*t+.052*math.cos(i*2.2)
            span=.52+.43*math.sin(t*math.pi)+.063*math.sin(i*3)
            lift=.13+.115*math.cos(i*1.73)**2
            path=[(x,sign*y*.80,z+.065),(x+.17,sign*(y+.022),z+.063),
                  (x+span*.50,sign*(y+.072),z-.046),
                  (x+span*.79,sign*(y+.093),z-.023),
                  (x+span,sign*(y+.054),z+lift*.55),
                  (x+span-.089,sign*(y+.017),z+lift)]
            mane+=carved_lock("Swept bronze lock of the ox shoulder",path,.104+.022*math.sin(t*math.pi),
                              a["Hammered mane"],(0,sign,.24),edge=a["Highlight"])
        fixture(f"Thick sculpted mane over {label} shoulder",rig,"Neck",mane,ratio=.45)

        dewlap=[]
        for i in range(5):
            x=-1.99+i*.092
            y=sign*(.197+i*.044)
            z=1.769+.050*i
            path=[(x,y,z),(x+.036,y+sign*.064,z-.115),(x+.123,y+sign*.096,z-.195),
                  (x+.232,y+sign*.096,z-.213),(x+.317,y+sign*.074,z-.137),
                  (x+.301,y+sign*.053,z-.072)]
            dewlap+=carved_lock("Folded bronze beard flame",path,.079,a["Hammered mane"],
                               (-.28,sign,.1),edge=a["Highlight"])
        fixture(f"Hanging beard {label}",rig,"Jaw",dewlap,ratio=.48)
    crest=[]
    for i in range(7):
        y=(i-3)*.096
        x=-1.60+.09*abs(i-3)/3
        z=2.437+.052*math.cos(i*.81)
        crest+=carved_lock("Broad flame of the bronze crest",
            [(x,y,z),(x+.068,y,z+.16),(x+.182,y,z+.274),(x+.31,y+.029,z+.299),
             (x+.44,y+.034,z+.346),(x+.41,y+.047,z+.426+.043*math.sin(i*2.13))],
            .087+.012*(i%2),a["Hammered mane"],(0,0,1),edge=a["Highlight"])
    fixture("Full swept bronze crest",rig,"Head",crest,ratio=.52)
    tassel=[]
    for i in range(5):
        y=.21+.087*math.cos(i*2.4)
        x=2.069+.048*math.sin(i*2.1)
        z=1.78+.053*i
        tassel+=carved_lock("Broad tail flame",
            [(x-.08,y,z-.15),(x+.081,y,z-.10),(x+.166,y,z+.055),
             (x+.103,y,z+.186),(x-.047,y,z+.214),(x-.116,y,z+.126)],
            .093,a["Hammered mane"],(0,1,.1),edge=a["Highlight"])
    fixture("Sculpted bronze tail plume",rig,"Tail.03",tassel,ratio=.58)


def plates(rig,a,body):
    armor(rig,a,1,"Head",(-1.847,0,2.399),(0,-.385,0),(.263,0,.194),KITE,.082,
          THUNDER,finish=FINISH,detail=.91,fissure=True)
    armor(rig,a,2,"Chest",(-1.48,0,1.61),(0,-.634,0),(-.20,0,.567),KITE,.14,
          THUNDER,finish=FINISH,detail=1.19,fissure=True)
    for i,(sign,side) in enumerate(SIDES,3):
        x=LEGS["Front."+side][0][0]
        armor(rig,a,i,"Front."+side,(x-.029,sign*.762,1.950),(-sign*.481,-.090,0),
              (.076,-sign*.245,.488),SHOULDER,.146,THUNDER,finish=FINISH,detail=1.09,fissure=True)
    bars=[spiral_relief("Cast spine scroll",(.19+i*.285,0,2.595),((1,0,0),(0,0,1)),
                       .135,.040,1.04,.033,a["Inlay"]) for i in range(4)]
    fitted_plate(rig,a,5,"Spine",body,(.655,0,2.344),(.684,0,-.049),(0,.591,0),SHOULDER,.160,
          THUNDER,bars,finish=FINISH,detail=1.1,fissure=True)


def sculpt(rig):
    a=guardian_palette("Kui bronze","bronze",details=DETAILS,
                       customize=abraded_swatches("Metal","Claw","Rim","Inlay","Highlight","Hammered mane"))
    body=torso(rig,a,LEGS,
        ([(-1.46,0,1.68),(-1.20,0,1.76),(-.81,0,1.78),(-.41,0,1.74),
          (.02,0,1.69),(.48,0,1.64),(.89,0,1.61),(1.27,0,1.66),(1.55,0,1.74)],
         [(.42,.47),(.776,.710),(.855,.810),(.817,.786),(.660,.733),(.654,.695),
          (.685,.688),(.532,.510),(.162,.174)]),
        ([(-.91,0,1.44),(-1.10,0,1.79),(-1.34,0,2.07),(-1.57,0,2.21)],
         [(.392,.415),(.581,.557),(.466,.376),(.288,.23)]),
        ((.399,.441,.198),(.402,.457,.190)),foot="Claw",foot_size=(.484,.492,.249),hoof=True,resolution=.019,tris=12300)
    head=face(rig,a)
    tail_lofts(rig,a,TAIL,[(.129,.129),(.096,.112),(.078,.088),(.042,.052)])
    mane(rig,a)
    plates(rig,a,body)
    body_colors=((.164,.158,.145),(.330,.258,.156),.54,.58,.71)
    return a,[body,head],lambda:sculpt_castings(a,"Kui bronze",
        [(body,body_colors,marks),(head,body_colors,forehead_marks)],tile=1024)


def animate(rig):
    move(rig,LEGS,attack=-.16,drop=.51,chest=11,neck=17,jaw=22,tail=10,step=("Front.L",))
