"""Kui ox. A heavy low-drawn bronze body, crescent horns and thunder plates."""
import math

import numpy as np

from common import bone_parent, cord, sphere
from beasts.bronze_mane import flame_lock, mane_finish
from beasts.relief_bake import Finish, bake_relief, emboss
from form import spiral_relief
from kit import SHOULDER, armor, cast_union
from materials import guardian_palette
from beasts.forms_ch2 import (KITE, SIDES, THUNDER, abraded_swatches, ears, eyes, fitted_plate, fixture, horn, legs_from, loft,
                             move, rig_for, swatch, tail_lofts,
                             torso)

SCALE = (1, 1, .90)
STUDIO_SIZE = 3.05
CAMERAS = [("concept",(-.02,0,1.48),-.64,.076,4.56)]
HAZE = (("Front.L",(-.91,.77,2.29),(-.69,.84,2.48),(-.46,.80,2.60),.10),
        ("Spine",(.60,.57,2.30),(.83,.68,2.44),(1.02,.65,2.58),.10))
LEGS = legs_from(
    ((-.95,.578,1.67),(-1.18,.605,.76),(-1.07,.65,.253),(-1.32,.657,.082)),
    ((1.03,.531,1.51),(.80,.548,.80),(1.21,.599,.260),(1.03,.61,.076)),stagger=.19)
TAIL = [(1.46,0,1.85),(1.82,.19,1.55),(2.12,.42,1.66),(2.14,.54,2.07)]
JOINTS = [(1.08,0,1.73),(-.68,0,1.87),(-1.18,0,2.02),(-1.62,0,2.10),
          (-1.65,0,1.97),(-2.03,0,1.81)]
DETAILS = (
    swatch("Stone",(.206,.185,.166),.52,.62,"metal"),
    swatch("Hammered mane",(.299,.213,.145),.51,.67,"metal"),
    swatch("Deep mane bronze",(.222,.190,.140),.58,.55,"metal"),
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
    # Broad locks sweep along the ribs and wind inward on the shoulder and haunch.
    side=np.clip((abs(ny)-.045)*3.6+.51*np.maximum(0,nz),0,1)
    phase=35*(z-.24*x+.11*np.sin(4.1*x+2.6*z)+.050*np.sin(9*x-3.2*z)+.044*y*y)
    relief=.010*(.5+.5*np.cos(phase-1.28))**5-.015*(.5+.5*np.cos(phase))**10
    for px,pz,radius,turn in ((-1.24,1.69,.34,-1),(-.91,1.19,.29,1),(-.25,1.53,.40,-1),
                              (.48,1.57,.39,1),(1.04,1.38,.35,-1),
                              (-1.11,.72,.26,1),(1.15,.78,.26,-1)):
        dx=x-px
        dz=(z-pz)*1.17
        radius_at=np.hypot(dx,dz)
        phase=31*radius_at-2*turn*np.arctan2(dz,dx)
        whorl=.013*(.5+.5*np.cos(phase-1.28))**5-.018*(.5+.5*np.cos(phase))**10
        fade=np.clip((radius-radius_at)*11,0,1)*np.clip(radius_at*33,0,1)
        relief+=fade*(whorl-relief)
    score=63*(z-.25*x+.11*np.sin(4.1*x+2.6*z)+.049*np.sin(9*x-3.2*z))
    hairline=(.5+.5*np.cos(score))**12
    grain=.50+.50*np.sin(5*x+3*z)
    return side*(relief-.0027*hairline*grain),np.zeros_like(x)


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


def bronze_finish():
    labels={"Hammered mane","Deep mane bronze"}
    finish=mane_finish(abraded_swatches("Metal","Claw","Rim","Inlay","Highlight"),labels)

    def polish(name,base,orm,normal):
        finish(name,base,orm,normal)
        if name not in labels:
            return
        v,u=np.mgrid[0:1:complex(0,len(base)),0:1:complex(0,len(base))]
        rib=(.5+.5*np.cos(8*math.pi*u))**3
        wear=np.clip((v-.57)/.43,0,1)**1.3*(.20+.80*rib)
        edge=np.array((.543,.365,.206),dtype=np.float32)
        base[:]+=wear[...,None]*(edge-base)*.57
        orm[:,:,1]=np.clip(orm[:,:,1]-.25*wear,.22,1)
        orm[:,:,2]=np.clip(orm[:,:,2]+.19*wear,0,1)
    return polish


def mane(rig,a):
    crown=[]
    for i in range(11):
        t=(i-5)/5
        x=-1.60+.129*abs(t)+.048*math.sin(i*2.1)
        y=.467*t
        z=2.415+.112*(1-abs(t))+.047*math.sin(i*1.91)
        span=.54+.24*math.sin(i*1.87)**2
        lift=.088*math.sin(i*2.51+.7)
        crown.append(flame_lock("Volume of the rear crown",[
            (x,y,z),(x+.093,y*1.09,z+.189),(x+.224,y*1.18,z+.319+lift*.69),
            (x+span*.53,y*1.23,z+.371+lift),(x+span*.77,y*1.29,z+.355+lift),
            (x+span,y*1.28,z+.359+lift*.68),(x+span+.010,y*1.24,z+.456+lift*.86),
            (x+span-.103,y*1.20,z+.501+lift),
        ],.086+.018*(1-abs(t)),a["Hammered mane"],(0,t*.65,1),fullness=.80))
    fixture("Raised swept crown of the bronze mane",rig,"Head",crown,ratio=.56)

    for sign,label in SIDES:
        mantle=[]
        # Overlapping rows follow the outward crest, the neck and then the chest.
        # Upper tips pass above the shoulder plate while lower folds lead its front edge.
        for row,(z0,y0,span,fall) in enumerate(((2.75,.37,.78,.11),(2.54,.52,.83,.18),
                                                 (2.30,.59,.70,.30))):
            for i in range(5):
                x=-1.57+.135*i-.066*row+.043*math.cos(1.6*i+row)
                z=z0-.115*i/4+.052*math.sin(i*2.52+row)
                y=y0+.043*i+.044*math.sin(i*1.7+row)
                length=span+.081*math.sin(i*2.1+row)
                curl=.224+.077*math.cos(i*1.63+row)
                return_x=.079+.048*math.sin(i*1.89+row)
                mantle.append(flame_lock("Back-swept shoulder mane hook",[
                    (x,sign*y,z),(x+length*.11,sign*(y+.084),z+.139),
                    (x+length*.29,sign*(y+.181),z+.113),
                    (x+length*.57,sign*(y+.234),z-fall*.34),
                    (x+length*.80,sign*(y+.234),z-fall),
                    (x+length,sign*(y+.216),z-fall+.024),
                    (x+length+.023,sign*(y+.190),z-fall+curl*.57),
                    (x+length-return_x,sign*(y+.155),z-fall+curl),
                ],.129-.017*row,a["Hammered mane" if (i+row)%3 else "Deep mane bronze"],
                    (0,sign,.50),fullness=.78))

        # A separate low course closes the gap between the jaw and the chest armor.
        for i in range(5):
            t=i/4
            x=-1.605+.25*t
            y=.391+.246*t
            z=2.004-.190*t
            length=.46+.119*t
            drop=.27+.10*math.sin(i*1.68+.21)**2
            mantle.append(flame_lock("Descending bronze curl over the neck root",[
                (x,sign*y,z),(x+.045,sign*(y+.096),z-.035),
                (x+.116,sign*(y+.177),z-drop*.53),
                (x+.236,sign*(y+.210),z-drop),
                (x+length*.81,sign*(y+.192),z-drop-.003),
                (x+length,sign*(y+.157),z-drop+.042),
                (x+length+.023,sign*(y+.119),z-drop+.123),
                (x+length-.054,sign*(y+.084),z-drop+.173),
            ],.101-.012*t,a["Deep mane bronze" if i%2 else "Hammered mane"],(-.39,sign,.21)))
        fixture(f"Full shoulder and chest mane {label}",rig,"Neck",mantle,ratio=.51)

        beard=[]
        for i in range(5):
            x=-2.051+.115*i
            y=.182+.046*i
            z=1.747+.068*i
            drop=.244+.165*math.sin(i*1.6+.41)**2
            sweep=.279+.081*math.sin(i*1.23)**2
            beard.append(flame_lock("Returning jaw and chin hook",[
                (x,sign*y,z),(x+.006,sign*(y+.038),z-.093),
                (x+.053,sign*(y+.086),z-drop*.72),
                (x+.142,sign*(y+.116),z-drop),
                (x+sweep*.79,sign*(y+.107),z-drop+.009),
                (x+sweep,sign*(y+.078),z-drop+.090),
                (x+sweep-.008,sign*(y+.061),z-drop+.166),
                (x+sweep-.084,sign*(y+.046),z-drop+.195),
            ],.080+.012*(i%2),a["Hammered mane"],(-.33,sign,.31)))
        fixture(f"Falling chin and cheek curls {label}",rig,"Jaw",beard,ratio=.55)


def tail_plume(rig,a):
    curls=[]
    for i in range(11):
        lane=(i-5)/5
        x=2.070+.045*math.cos(i*2.34)
        y=.527+lane*.158
        z=1.861+.037*(i%4)
        # Three staggered lengths fan outward from the same, narrow tail root.
        rise=(.46,.37,.29)[i%3]+.050*math.cos(i*1.37)
        reach=(.239,.209,.176)[i%3]+.031*math.cos(i*1.83)
        turn=(.215,.148,.094)[i%3]
        spread=.043*lane
        curls.append(flame_lock("Broad backward hook of the full bronze tail plume",[
            (x-.117,y*.45+.288,z-.177),(x+.040,y*.71+.151,z-.130),
            (x+reach*.78,y+.042,z-.012),(x+reach,y+.052+spread,z+rise*.35),
            (x+reach*.68,y+.044+spread,z+rise*.78),(x+.031,y+.011+spread,z+rise),
            (x-turn*.58,y-.026+spread,z+rise*.97),
            (x-turn,y-.044+spread,z+rise*1.14+.045*math.sin(i*1.71)),
        ],.101+.020*(1-abs(lane)),a["Hammered mane" if i%4 else "Deep mane bronze"],
            (0,1,.23),fullness=.79))
    fixture("Broad rising cluster of bronze tail curls",rig,"Tail.03",curls,ratio=.48)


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
                       customize=bronze_finish())
    body=torso(rig,a,LEGS,
        ([(-1.46,0,1.68),(-1.20,0,1.76),(-.81,0,1.78),(-.41,0,1.74),
          (.02,0,1.69),(.48,0,1.64),(.89,0,1.61),(1.27,0,1.66),(1.55,0,1.74)],
         [(.42,.47),(.776,.710),(.855,.810),(.817,.786),(.660,.733),(.654,.695),
          (.685,.688),(.532,.510),(.162,.174)]),
        ([(-.91,0,1.44),(-1.10,0,1.79),(-1.34,0,2.07),(-1.57,0,2.21)],
         [(.392,.415),(.581,.557),(.466,.376),(.288,.23)]),
        ((.399,.441,.198),(.402,.457,.190)),foot="Claw",foot_size=(.484,.492,.249),hoof=True,resolution=.019,tris=11650)
    head=face(rig,a)
    emboss(body,marks)
    tail_lofts(rig,a,TAIL,[(.129,.129),(.096,.112),(.078,.088),(.042,.052)])
    mane(rig,a)
    tail_plume(rig,a)
    plates(rig,a,body)
    bronze=Finish((.205,.183,.151),(.084,.117,.091),(.366,.258,.155),
                  (.46,.32,.19),.59,.62,.65,groove_depth=.015,edge_height=.015)
    def face_marks(x,y,z,nx,ny,nz):
        height,inlay=marks(x,y,z,nx,ny,nz)
        return height*.42,inlay
    return a,[body,head],lambda:bake_relief(a,"Kui bronze",
        [(body,bronze,marks),(head,bronze,face_marks)])


def animate(rig):
    move(rig,LEGS,attack=-.16,drop=.51,chest=11,neck=17,jaw=22,tail=10,step=("Front.L",))
