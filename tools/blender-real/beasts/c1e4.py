"""Kui ox. A heavy low-drawn bronze body, crescent horns and thunder plates."""
import math

import numpy as np

from common import bone_parent, cord, sphere
from beasts.bronze_mane import flame_lock, mane_finish
from form import spiral_relief
from kit import SHOULDER, armor, cast_union
from materials import guardian_palette
from beasts.forms_ch2 import (KITE, SIDES, THUNDER, carved_lock, flowing_toolmarks, abraded_swatches, ears, eyes, fitted_plate, fixture, horn, legs_from, loft,
                             move, rig_for, sculpt_castings, swatch, tail_lofts,
                             torso, trace)

SCALE = (1, 1, .90)
STUDIO_SIZE = 3.05
CAMERAS = [("concept",(-.02,0,1.48),-.64,.076,4.56)]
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
    swatch("Hammered mane",(.345,.238,.152),.47,.67,"metal"),
    swatch("Deep mane bronze",(.269,.229,.166),.58,.55,"metal"),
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
    grain,raised=flowing_toolmarks(x,y,z,nx,ny,nz,scale=3.1)
    scroll=np.zeros_like(x)
    scroll_rim=np.zeros_like(x)
    for px,pz,radius in ((-.93,1.31,.29),(-.11,1.41,.36),(.61,1.48,.32),(.92,1.13,.25),
                         (-1.12,.72,.18),(1.25,.63,.16)):
        dx=x-px
        dz=(z-pz)*1.09
        distance=np.hypot(dx,dz)
        angle=np.arctan2(dz,dx)
        phase=19*distance-1.65*angle+.41*np.sin(5*angle)
        zone=np.clip((radius-distance)*13,0,1)*np.clip((distance-.035)*19,0,1)*side
        scroll=np.maximum(scroll,(.5+.5*np.cos(phase))**6*zone)
        scroll_rim=np.maximum(scroll_rim,(.5+.5*np.cos(phase-1.29))**5*zone)
    crest=np.maximum(.70*raised,scroll_rim)
    groove=np.maximum(.77*grain,scroll)
    return np.maximum(.80*gold,.36*crest), 1.54*crest-1.78*groove+lip*.31-gold*.80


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
    # The crown sweeps down into a saddle of bronze, with its lower curls
    # in front of the shoulder cuirass and the upper curls above its rim.
    crown=[]
    for i in range(9):
        lane=(i-4)/4
        y=.422*lane+.028*math.sin(i*2.7)
        x=-1.65+.105*abs(lane)+.040*math.sin(i*1.9)
        z=2.421+.106*(1-abs(lane))+.062*math.sin(i*2.02)
        tip=.43+.242*math.sin(i*1.47)**2
        swell=.072*math.sin(i*2.11+.41)
        crown.append(flame_lock("Interlocking curls above the bison poll",[
            (x,y,z), (x+.077,y*1.09,z+.168), (x+.200,y*1.16,z+.252+swell),
            (x+tip*.59,y*1.25,z+.289+swell), (x+tip*.86,y*1.30,z+.279+swell*.6),
            (x+tip,y*1.30,z+.327), (x+tip-.009,y*1.27,z+.404+swell*.5),
            (x+tip-.117,y*1.23,z+.431+swell*.58),
        ],.082+.018*(1-abs(lane)),a["Hammered mane"],(0,lane*.52,1)))
    fixture("Swept bronze crown with turned hooks",rig,"Head",crown,ratio=.67)

    for sign,label in SIDES:
        shoulder=[]
        for row,(root_z,root_y,span) in enumerate(((2.66,.36,.72),(2.43,.52,.74),(2.18,.47,.62))):
            for i in range(5):
                t=i/4
                x=-1.58+.125*i-.062*row
                y=root_y+.040*i+.033*math.cos(i*2.34+row)
                z=root_z-.097*t+.065*math.sin(i*2.6+row)
                length=span+.085*math.sin(i*2.0+row)
                fall=(.105,.218,.314)[row]+.030*math.cos(i*1.73)
                shoulder.append(flame_lock("Overlapping back-swept shoulder flame",[
                    (x,sign*y,z), (x+length*.13,sign*(y+.092),z+.115),
                    (x+length*.35,sign*(y+.205),z+.080),
                    (x+length*.59,sign*(y+.222),z-fall*.47),
                    (x+length*.83,sign*(y+.241),z-fall),
                    (x+length,sign*(y+.217),z-fall+.019),
                    (x+length+.040,sign*(y+.180),z-fall+.108),
                    (x+length-.056,sign*(y+.152),z-fall+.190+.048*math.sin(i*1.74+row)),
                ],.099-.016*row,a["Hammered mane" if (i+row)%4 else "Deep mane bronze"],(0,sign,.44)))
        fixture(f"Layered bronze mantle on {label} shoulder",rig,"Neck",shoulder,ratio=.60)

        beard=[]
        for i in range(6):
            x=-2.064+.105*i
            y=.185+.058*i
            z=1.77+.068*i
            drop=.206+.143*math.sin(i*1.6)**2
            beard.append(flame_lock("Dropped and recurved beard lock",[
                (x,sign*y,z),(x+.013,sign*(y+.041),z-.093),
                (x+.070,sign*(y+.093),z-drop*.84),
                (x+.157,sign*(y+.121),z-drop),
                (x+.242,sign*(y+.106),z-drop+.033),
                (x+.286,sign*(y+.073),z-drop+.089),
                (x+.264,sign*(y+.050),z-drop+.147),
                (x+.208,sign*(y+.037),z-drop+.156),
            ],.073+.009*(i%2),a["Hammered mane"],(-.26,sign,.27)))
        fixture(f"Curled beard and lower neck {label}",rig,"Jaw",beard,ratio=.64)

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
                       customize=mane_finish(abraded_swatches("Metal","Claw","Rim","Inlay","Highlight"),
                                             {"Hammered mane","Deep mane bronze"}))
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
        [(body,body_colors,marks),(head,body_colors,forehead_marks)],tile=1024,relief_tint=.21)


def animate(rig):
    move(rig,LEGS,attack=-.16,drop=.51,chest=11,neck=17,jaw=22,tail=10,step=("Front.L",))
