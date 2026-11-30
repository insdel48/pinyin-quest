"""Baihu. Marble temple tiger chased with silvered bronze and a royal forehead plate."""
import math

import numpy as np
from mathutils import Vector

from common import cord

from kit import SHOULDER, armor
from materials import guardian_palette
from beasts.relief_bake import Finish, bake_relief, emboss
from beasts.forms_ch2 import (CLOUDS, KITE, ROYAL, SIDES, carved_lock, flowing_toolmarks, abraded_swatches, ears, feline_face, fitted_plate, fixture, legs_from,
                             move, rig_for, swatch, tail_lofts, torso, trace)

STUDIO_SIZE=3.05
CAMERAS=[("concept",(.04,0,1.46),-.79,.061,4.65)]
HAZE=(("Front.L",(-.98,.59,2.12),(-.81,.69,2.25),(-.59,.77,2.42),.077),
      ("Spine",(.62,.42,2.04),(.90,.58,2.21),(1.14,.62,2.30),.078))
LEGS=legs_from(
    ((-.91,.581,1.74),(-1.04,.614,.92),(-.99,.632,.275),(-1.24,.638,.086)),
    ((1.02,.484,1.51),(.80,.536,.87),(1.301,.561,.274),(1.17,.575,.080)),stagger=.167)
JOINTS=[(.98,0,1.63),(-.58,0,1.79),(-1.07,0,1.98),(-1.55,0,2.30),
        (-1.60,0,2.15),(-2.02,0,2.02)]
TAIL=[(1.43,.02,1.65),(1.93,.10,1.67),(2.26,.19,1.93),(2.36,.26,2.46)]
DETAILS=(
    swatch("Stone",(.795,.774,.725),.46,.03),
    swatch("Highlight",(.893,.864,.801),.39,.05),
    swatch("Recess",(.262,.213,.211),.64,.11),
    swatch("Shade",(.648,.614,.539),.56,.06),
    swatch("Claw",(.370,.311,.255),.48,.69,"metal"),
    swatch("Rim",(.513,.432,.283),.43,.72,"metal"),
    swatch("Inlay",(.414,.353,.294),.45,.69,"metal"),
    swatch("Ivory slab",(.762,.774,.722),.41,.09,"jade"),
    swatch("Silver bronze",(.337,.352,.362),.43,.75,"metal"),
)
FINISH=("Ivory slab","Recess","Rim","Inlay")


def skeleton(root):
    return rig_for(root,"Baihu marble skeleton",JOINTS,TAIL,LEGS)


def tapered_bands(x,z,guides):
    mask=np.zeros_like(x)
    for z0,z1,x0,bend,wave,width in guides:
        t=np.clip((z-z0)/(z1-z0),0,1)
        center=x0 + bend*t + wave*np.sin(math.pi*t*1.21) + .037*np.sin(math.tau*t+x0*3)
        taper=np.maximum(.002,width*np.maximum(0,np.sin(math.pi*t))**.51*(.91+.15*np.sin(10*t+x0*4)))
        mask=np.maximum(mask,np.clip((taper+.007-abs(x-center))/(.47*taper+.014),0,1)
                        *np.clip(np.minimum(z-z0,z1-z)/.04,0,1))
    return mask


def stripes(x,y,z,nx,ny,nz):
    yabs=abs(y)
    guides=[
        (1.29,2.65,-1.24,-.05,-.24,.039),
        (1.00,2.48,-.94,-.09,-.32,.071),
        (.77,2.38,-.57,-.05,-.27,.074),
        (1.02,2.33,-.19,-.25,-.14,.063),
        (1.15,2.27,.11,-.14,-.28,.077),
        (1.20,2.34,.53,-.31,-.32,.069),
        (.94,2.32,.78,-.18,-.21,.075),
        (.65,2.27,1.12,-.27,-.30,.073),
        (.43,2.23,1.40,-.23,-.27,.079),
        (.33,1.21,1.39,-.22,-.24,.053),
    ]
    forks=[(.91,1.75,-.48,-.19,.15,.042),(1.12,2.19,.35,-.10,.125,.035),
           (.83,1.86,1.18,-.16,.12,.039),(.52,1.53,1.41,-.20,.09,.036)]
    side=tapered_bands(x+.15*(yabs-.39)+.024*np.sign(y),z,guides+forks)
    foreground=(1-np.clip((x+.30)*3.7,0,1))*np.clip((yabs-.22)*5.2,0,1)
    for i in range(4):
        curve=.22+i*.226+.45*(x+1.04)+.085*np.sin((x+1.14)*10+i)
        width=.060+.007*(i%2)
        band=np.clip((width+.008-abs(z-curve))/(width*.46+.013),0,1)
        side=np.maximum(side,band*foreground)
    side*=np.clip((yabs-.07)*6.4+np.maximum(nz,0)*.67,0,1)
    grain,ridge=flowing_toolmarks(x,y,z,nx,ny,nz,scale=3.5)
    bevel=np.exp(-((side-.27)/.20)**2)*np.clip(side*7,0,1)
    silver=side**1.48*(.88+.10*(1-grain))
    return .009*bevel-.021*side**1.36+.004*ridge-.0040*grain,silver


def cheek_stripes(x,y,z,nx,ny,nz):
    paths=[[(-1.96,2.351),(-1.81,2.413),(-1.69,2.471)],
           [(-1.949,2.279),(-1.79,2.305),(-1.61,2.356)],
           [(-1.829,2.193),(-1.72,2.224),(-1.57,2.296)],
           [(-1.740,2.118),(-1.66,2.159),(-1.54,2.229)]]
    mark=trace(x,z,paths,.026)*np.clip((abs(y)-.13)*7,0,1)
    grain,ridge=flowing_toolmarks(x,y,z,nx,ny,nz,scale=4.2)
    return .003*ridge-.003*grain-.011*mark+.004*4*mark*(1-mark),mark*.87


def ruff(rig,a):
    for sign,label in SIDES:
        mane=[]
        for i in range(11):
            t=i/10
            x=-1.59+.105*t
            y=.240+.292*math.sin(math.pi*t*.84)
            z=2.746-.83*t+.063*math.sin(i*1.73)
            span=.40+.46*math.sin(math.pi*t*.91)+.067*math.sin(i*2.61)
            curl=.155+.116*math.cos(i*1.73)**2
            path=[(x,sign*(y-.039),z-.015),(x+.115,sign*(y+.048),z+.098),
                  (x+span*.44,sign*(y+.079),z+.040),
                  (x+span*.74,sign*(y+.095),z-.067),
                  (x+span,sign*(y+.077),z+curl*.26),
                  (x+span-.097,sign*(y+.052),z+curl)]
            mane+=carved_lock("Broad ivory flame of the tiger ruff",path,.088+.039*math.sin(math.pi*t),
                              a["Shade" if i%4==2 else "Stone"],(0,sign,.36),edge=a["Highlight"])
        fixture(f"Dense sweeping jade ruff {label}",rig,"Neck",mane,ratio=.52)

        cheeks=[]
        for i in range(5):
            x=-1.86+i*.070
            y=sign*(.296+i*.043)
            z=2.197+.086*i
            path=[(x,y,z),(x+.065,y+sign*.024,z-.079),(x+.161,y+sign*.065,z-.146),
                  (x+.283,y+sign*.091,z-.126),(x+.328,y+sign*.091,z-.051),
                  (x+.297,y+sign*.058,z+.023)]
            cheeks+=carved_lock("Swept serrated jade cheek lock",path,.068+.006*(i%3),
                               a["Stone"],(-.20,sign,.28),edge=a["Highlight"])
        fixture(f"Full cheek ruff {label}",rig,"Head",cheeks,ratio=.44)

    crown=[]
    for i in range(5):
        y=(i-2)*.123
        x=-1.71+.042*abs(i-2)
        z=2.658+.024*math.cos(i*1.6)
        path=[(x,y,z),(x+.083,y,z+.13),(x+.236,y+.031,z+.191),
              (x+.392,y+.076,z+.141),(x+.502,y+.086,z+.200),
              (x+.415,y+.088,z+.304+.038*math.cos(i*2.02))]
        crown+=carved_lock("Folded crown flame behind the royal forehead",path,.089,
                           a["Stone"],(0,0,1),edge=a["Highlight"])
    fixture("Piled and curling white jade crown",rig,"Head",crown,ratio=.54)


def plates(rig,a,body):
    center,u,v=map(Vector,((-1.862,0,2.529),(0,-.294,0),(.202,0,.205)))
    normal=u.cross(v).normalized()
    crack=[]
    for x,y in ((.61,.62),(.69,.48),(.61,.39),(.79,.25),(.71,.06),(.80,-.065)):
        bulge=.081*(1-.72*x*x-.70*y*y)
        crack.append(center+u*x+v*y+normal*(bulge+.052))
    fracture=[cord("Stained crack kept clear of the royal glyph",crack,.010,a["Recess"],6),
              cord("Violet line at crown edge",[p+normal*.009 for p in crack],.004,a["glow"],5)]
    armor(rig,a,1,"Head",center,u,v,KITE,.081,ROYAL,fracture,
          finish=("Ivory slab","Recess","Rim","Silver bronze"),detail=1.05)
    armor(rig,a,2,"Chest",(-1.412,0,1.639),(0,-.630,0),(-.148,0,.467),KITE,.133,
          CLOUDS,finish=FINISH,detail=1.04,fissure=True)
    for i,(sign,side) in enumerate(SIDES,3):
        x=LEGS["Front."+side][0][0]
        armor(rig,a,i,"Front."+side,(x,sign*.691,1.902),(-sign*.432,0,0),
              (.109,-sign*.232,.424),SHOULDER,.147,"cloud",finish=FINISH,detail=1.03,fissure=True)
    fitted_plate(rig,a,5,"Spine",body,(.53,0,2.185),(.591,0,-.055),(0,.510,0),SHOULDER,.104,
          CLOUDS,finish=FINISH,detail=1.03,fissure=True)


def sculpt(rig):
    a=guardian_palette("White tiger","granite",details=DETAILS,
                       customize=abraded_swatches("Silver bronze","Claw","Rim","Inlay"))
    body=torso(rig,a,LEGS,
        ([(-1.28,0,1.62),(-1.06,0,1.67),(-.79,0,1.69),(-.42,0,1.68),
          (.00,0,1.66),(.43,0,1.59),(.81,0,1.561),(1.17,0,1.58),(1.48,0,1.626)],
         [(.329,.422),(.638,.746),(.692,.794),(.603,.692),(.414,.501),
          (.427,.513),(.560,.599),(.432,.472),(.128,.153)]),
        ([(-.79,0,1.46),(-1.02,0,1.83),(-1.22,0,2.11),(-1.53,0,2.32)],
         [(.351,.396),(.534,.538),(.470,.445),(.269,.273)]),
        ((.437,.473,.221),(.406,.459,.199)),foot="Stone",foot_size=(.510,.516,.252),resolution=.016,tris=12300,ankle_overlap=.30)
    emboss(body,stripes,amount=.36)
    head=feline_face(rig,a,(-1.691,0,2.355),(1.46,1.55,1.25),fangs=.137,jaw_drop=.058)
    ears(rig,a,(-1.51,.282,2.494),(-1.32,.488,2.687),width=.125)
    ruff(rig,a)
    tail_lofts(rig,a,TAIL,[(.129,.135),(.113,.116),(.099,.101),(.078,.086)],stripe="Silver bronze")
    plumes=[]
    for i in range(5):
        y=.269+.064*math.cos(i*2.3)
        x=2.332+.051*math.sin(i*2.1)
        z=2.34+.029*i
        plumes+=carved_lock("Sculpted flame at the white jade tail tip",
            [(x+.016,y,z-.128),(x+.058,y,z+.044),(x-.012,y,z+.163),
             (x-.162,y,z+.233),(x-.290,y,z+.199),(x-.286,y,z+.111)],
            .071+.009*(i%2),a["Stone"],(0,1,.17),edge=a["Highlight"])
    fixture("Swept tiger tail plume",rig,"Tail.03",plumes,ratio=.52)
    plates(rig,a,body)
    jade=Finish((.793,.780,.726),(.426,.414,.373),(.916,.903,.851),
                (.302,.320,.336),.46,.06,.71,groove_depth=.022,edge_height=.009)
    return a,[body,head],lambda:bake_relief(a,"Baihu chased jade",
         [(body,jade,stripes),(head,jade,cheek_stripes)])


def animate(rig):
    move(rig,LEGS,attack=-.185,drop=.59,chest=13,neck=17,jaw=24,tail=14,step=("Front.L","Front.R"))
