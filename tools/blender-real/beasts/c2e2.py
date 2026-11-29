"""Dangkang. A pot-fired blue-grey boar, chestnut bronze bristles and wheat engravings."""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from common import bone_parent, cord, sphere, surface
from form import feather_row
from kit import cast_union
from materials import guardian_palette
from beasts.forms_ch2 import (SIDES, carved_lock, abraded_swatches, ears, eyes, fixture, horn, legs_from, loft, move,
                             rig_for, sculpt_castings, swatch, tail_lofts, torso, trace)

STUDIO_SIZE=2.20
CAMERAS=[("concept",(.045,0,1.13),-.73,.50,3.52)]
HAZE=(("Spine",(.02,.36,1.84),(.18,.44,1.95),(.36,.49,2.02),.061),
      ("Spine",(.31,.48,1.2),(.49,.57,1.38),(.65,.55,1.51),.069))
LEGS=legs_from(
    ((-.76,.371,1.19),(-.92,.431,.60),(-.85,.452,.170),(-1.024,.456,.056)),
    ((.75,.381,1.21),(.60,.419,.63),(.992,.465,.186),(.879,.469,.06)),stagger=.14)
JOINTS=[(.70,0,1.34),(-.545,0,1.32),(-.85,0,1.24),(-1.19,0,1.08),
        (-1.24,0,1.00),(-1.63,0,.74)]
TAIL=[(1.15,0,1.53),(1.39,-.036,1.76),(1.44,-.074,2.01),(1.25,-.087,2.09)]
DETAILS=(
    swatch("Stone",(.308,.340,.351),.64,.13,"ceramic"),
    swatch("Highlight",(.421,.419,.365),.56,.31,"granite"),
    swatch("Recess",(.146,.130,.113),.71,.15),
    swatch("Metal",(.554,.392,.236),.40,.74,"metal"),
    swatch("Rim",(.559,.468,.328),.53,.35,"metal"),
    swatch("Claw",(.348,.265,.170),.45,.65,"metal"),
    swatch("Clay slab",(.520,.498,.454),.62,.16,"ceramic"),
    swatch("Bristle",(.231,.220,.199),.55,.49,"metal"),
    swatch("Wheat gold",(.488,.389,.253),.55,.41,"metal"),
    swatch("Quilt seams",(.335,.308,.259),.72,.18,"ceramic"),
    swatch("Mane lip",(.396,.322,.235),.49,.61,"metal"),
    swatch("Inlay",(.402,.355,.268),.58,.25),
)


def skeleton(root):
    return rig_for(root,"Dangkang ceramic skeleton",JOINTS,TAIL,LEGS)


def motif_paths():
    bamboo=[]
    for k in range(3):
        cx=-.93+k*.26
        cz=.60+k*.175
        bamboo.append([(cx-.12,cz-.21),(cx-.033,cz-.025),(cx+.12,cz+.292)])
        for i in range(3):
            x=cx-.047+i*.054
            z=cz-.035+i*.115
            for sign in (-1,1):
                bamboo.append([(x,z),(x+sign*.094,z+.040),(x+sign*(.168-i*.019),z+.103)])
                bamboo.append([(x,z),(x+sign*.073,z+.066),(x+sign*(.168-i*.019),z+.103)])
    return bamboo

MOTIFS=motif_paths()


def incisions(x,y,z,nx,ny,nz):
    side=np.clip((abs(ny)-.08)*4,0,1)
    mark=trace(x,z,MOTIFS,.008,.005)*side
    lip=trace(x,z,MOTIFS,.014,.006)*side
    strata=.5+.5*np.sin(22*z+7*x+1.17*np.sin(10*x-3*z))
    return mark*.81+.093*strata**12,-mark*.93+lip*.28-.46*strata**10


def face(rig,a):
    stone=a["Stone"]
    face=[
        loft("Long boar rostrum with sloping brow",[(-.79,0,1.36),(-1.035,0,1.31),
                    (-1.265,0,1.16),(-1.457,0,.969),(-1.664,0,.817)],
             [(.283,.284),(.351,.339),(.279,.247),(.202,.161),(.166,.100)],stone,sides=34),
    ]
    for sign,_ in SIDES:
        face.append(sphere("Bristled jaw jowl",(-1.135,sign*.23,1.043),
                           (.289,.139,.193),stone,21,12,rotation=(0,-.23,sign*.21)))
    cast=cast_union("Sloped boar skull and snout",face,stone,.009,5100)
    bone_parent(cast,rig,"Head")
    fixture("Turned up nostril disc",rig,"Head",[
        sphere("Boar rhinarium",(-1.681,0,.822),(.068,.177,.115),a["Claw"],28,16,
               rotation=(0,-.38,0)),
        *[sphere("Deep flared nostril",(-1.733,s*.087,.860),(.020,.048,.034),a["Recess"],18,12,
                 rotation=(s*.29,-.35,s*.17)) for s,_ in SIDES],
    ])
    fixture("Hinged boar jaw",rig,"Jaw",[
        loft("Wide lower jowl",[(-1.043,0,1.030),(-1.257,0,.896),(-1.461,0,.756),(-1.660,0,.746)],
             [(.211,.121),(.238,.143),(.192,.096),(.120,.039)],stone,sides=23),
        sphere("Mouth cavity",(-1.48,0,.789),(.176,.168,.030),a["Recess"],24,12),
    ])
    eyes(rig,a,(-1.362,.272,1.182),size=1.07)
    ears(rig,a,(-1.046,.235,1.455),(-1.099,.463,1.681),width=.105)
    for sign,_ in SIDES:
        horn(rig,a,"Long upward bronze tusk",
             [(-1.36,sign*.176,.828),(-1.52,sign*.231,.741),(-1.700,sign*.26,.777),
              (-1.816,sign*.28,.913),(-1.852,sign*.302,1.061),(-1.823,sign*.304,1.184)],
             [(.091,.078),(.081,.080),(.075,.062),(.059,.046),(.032,.025),(.001,.002)],
             groove=.010,bone="Jaw")
    return cast


def bristles(rig,a,body,head):
    # Trace the ceramic crest so each lock emerges from the crown and stays above the shoulder.
    surfaces=[]
    for casting in (body,head):
        transform=casting.matrix_world
        surfaces.append(BVHTree.FromPolygons(
            [transform@vertex.co for vertex in casting.data.vertices],
            [tuple(face.vertices) for face in casting.data.polygons]))
    def height(x,y):
        hits=[surface.ray_cast(Vector((x,y,2.7)),Vector((0,0,-1)),2)[0] for surface in surfaces]
        return max((p.z for p in hits if p is not None),default=1.28)

    pieces=[]
    for lane in range(-6,7):
        lateral=lane/6
        side=math.copysign(1,lateral)
        reach=.48+.17*(1-abs(lateral))+.075*math.sin(lane*2.1)
        root=-1.54+.18*abs(lateral)+.029*math.sin(lane*2.27)
        coords=[]
        for j,(t,offset,lift) in enumerate(((0,0,-.013),(.24,.06,.061),(.52,.079,.089),
                                           (.77,.123,.064),(1,.067,.127),(.86,.032,.243))):
            x=root+reach*t
            y=lateral*.25+side*(offset+.026*math.sin(t*math.tau+lane*.7)*math.sin(t*math.pi))
            z=height(x,y)+lift
            if j==5:
                z=max(z,coords[-1][2]+.071)
            coords.append((x,y,z))
        pieces+=carved_lock("Lifted broad S-curve on the bronze crest",coords,.098-.019*abs(lateral),
                           a["Bristle"],(0,lateral*.79,.82),edge=a["Mane lip"])
    for sign,_ in SIDES:
        for i in range(5):
            x=-1.35+.085*i
            y=sign*(.233+.038*i)
            z=1.267+.126*i
            pieces+=carved_lock("Folded jowl and neck curl",
                [(x,y,z),(x+.078,y+sign*.032,z+.026),(x+.171,y+sign*.049,z-.055),
                 (x+.270,y+sign*.061,z-.063),(x+.302,y+sign*.042,z+.004),
                 (x+.254,y+sign*.021,z+.070)],.070,a["Bristle"],(0,sign,.26),
                edge=a["Mane lip"])
    fixture("Close-set curling crest and jowl mane",rig,"Neck",pieces,ratio=.60)
    tail=[]
    for i in range(5):
        y=-.075+.048*math.cos(i*2.4)
        z=1.974+.020*i
        tail+=carved_lock("Tightly curled bronze tail flame",
            [(1.43,y,z-.105),(1.51,y,z+.011),(1.442,y,z+.126),
             (1.31,y,z+.155),(1.178,y,z+.102),(1.193,y,z+.026)],
            .068,a["Bristle"],(0,1,.12),edge=a["Mane lip"])
    fixture("Sculpted curl of the boar tail",rig,"Tail.03",tail,ratio=.49)


def saddle(rig,a,body):
    """Quilt the whole saddle on one curved surface, with three breakable sections."""
    transform=body.matrix_world
    mesh=body.data
    tree=BVHTree.FromPolygons([transform@v.co for v in mesh.vertices],
                             [tuple(face.vertices) for face in mesh.polygons])

    def point(u,t,lift=0):
        # Rounded front and rear corners narrow into the hanging sides.
        x=.184+u*(.490-.085*(abs(t)/1.48)**3)+.041*(t/1.48)**2
        direction=Vector((0,math.sin(t),math.cos(t)))
        origin=Vector((x,0,1.416))
        hit,_,_,_=tree.ray_cast(origin+direction*1.21,-direction,1.18)
        base=hit if hit is not None else origin+direction*.49
        q1=.5+.5*math.cos(math.pi*(2.54*u+2.12*t))
        q2=.5+.5*math.cos(math.pi*(2.54*u-2.12*t))
        return base+direction*(.030+.041*(q1*q2)**.62+lift)

    def braid(samples,lifted):
        pieces=[]
        for phase in (0,math.pi):
            twist=[]
            for i,((u,t),p) in enumerate(zip(samples,lifted,strict=True)):
                normal=Vector((0,math.sin(t),math.cos(t)))
                tangent=(lifted[min(i+1,len(lifted)-1)]-lifted[max(0,i-1)]).normalized()
                helix=i*math.tau/5+phase
                twist.append(p+.020*(normal*math.sin(helix)+tangent.cross(normal)*math.cos(helix)))
            pieces.append(cord("Thick braided hemp saddle binding",twist,.015,a["Rim"],6))
        return pieces

    for index,(lo,hi) in enumerate(((-.712,.712),(.733,1.45),(-1.45,-.733)),1):
        angle=[lo+(hi-lo)*i/24 for i in range(25)]
        across=[-1+2*i/22 for i in range(23)]
        patch=[[point(u,t) for t in angle] for u in across]
        pieces=[surface("Continuous puffed ceramic quilting",patch,a["Clay slab"],closed=False,cap=False)]
        # Dark stitching follows the troughs between the padded diamonds.
        for sense in (-1,1):
            for line in range(-5,6):
                samples=[((2*line+1-sense*2.12*t)/2.54,t) for t in angle]
                stitches=[point(u,t,.003) for u,t in samples if -1<=u<=1]
                if len(stitches)>1:
                    pieces.append(cord("Recessed quilt stitch",stitches,.0065,a["Quilt seams"],5))
        rims=[[(edge,t) for t in angle] for edge in (-1,1)]
        if index!=1:
            rims.append([(u,hi if index==2 else lo) for u in across])
        for rim in rims:
            pieces+=braid(rim,[point(u,t,.013) for u,t in rim])
        joints=angle[-1:] if index==3 else angle[:1] if index==2 else [lo,hi]
        for t in joints:
            pieces.append(cord("Quiet violet fracture at padded panel seam",
                               [point(u,t,.012) for u in across[3:-3:3]],.0035,a["glow"],5))
            pieces.append(cord("Rolled hem of the adjoining saddle section",
                               [point(u,t) for u in across],.017,a["Clay slab"],7))
        fixture(f"Armor{index}",rig,"Spine",pieces,ratio=.80)


def wheat_relief(rig,a,body):
    mesh=body.data
    transform=body.matrix_world
    tree=BVHTree.FromPolygons([transform@v.co for v in mesh.vertices],
                             [tuple(face.vertices) for face in mesh.polygons])
    for sign,label in SIDES:
        pieces=[]
        for index in range(4):
            x=.646+.045*index
            z=1.160+.157*index

            def seat(px,pz):
                hit,_,_,_=tree.ray_cast(Vector((px,sign*1.4,pz)),Vector((0,-sign,0)),1.6)
                return None if hit is None else hit+Vector((0,sign*.008,0))

            stalk=[seat(x+.062*i,z+.062*i-.006*i*i) for i in range(7)]
            stalk=[p for p in stalk if p is not None]
            if len(stalk)>1:
                pieces.append(cord("Raised curved stem of ripe wheat",stalk,.009,a["Wheat gold"],6,2))
            for side in (-1,1):
                pairs=[(seat(x+.063*i,z+.062*i-.006*i*i),
                        seat(x+.066*i+.088,z+.062*i-.006*i*i+side*.052+.023)) for i in range(1,6)]
                pairs=[(a,b) for a,b in pairs if a is not None and b is not None]
                pieces+=feather_row("Carved grains of wheat above blue-grey fired clay",
                                    [a for a,b in pairs],[b for a,b in pairs],
                                    lambda i:a["Wheat gold"],normal=(0,sign,.14),
                                    half_width=.013,camber=.009)
        fixture(f"Chased wheat relief on the {label} haunch",rig,"Spine",pieces,ratio=.41)


def sculpt(rig):
    a=guardian_palette("Dangkang kiln casting","ceramic",details=DETAILS,
                       customize=abraded_swatches("Metal","Claw","Rim","Bristle","Mane lip"))
    body=torso(rig,a,LEGS,
        ([(-1.14,0,1.20),(-.90,0,1.28),(-.62,0,1.375),(-.25,0,1.415),
          (.09,0,1.425),(.43,0,1.40),(.77,0,1.385),(1.024,0,1.415),(1.20,0,1.48)],
         [(.324,.339),(.524,.526),(.586,.621),(.627,.693),(.608,.694),
          (.566,.668),(.531,.568),(.386,.428),(.172,.209)]),
        ([(-.655,0,1.23),(-.902,0,1.31),(-1.193,0,1.23)],
         [(.394,.430),(.463,.442),(.286,.247)]),
        ((.255,.291,.142),(.269,.326,.138)),foot="Claw",foot_size=(.299,.313,.173),
        hoof=True,resolution=.014,tris=11600)
    head=face(rig,a)
    bristles(rig,a,body,head)
    tail_lofts(rig,a,TAIL,[(.123,.108),(.087,.075),(.060,.063),(.031,.037)])
    saddle(rig,a,body)
    wheat_relief(rig,a,body)
    blue=((.254,.287,.331),(.608,.508,.351),.65,.16,.27)
    return a,[body,head],lambda:sculpt_castings(a,"Dangkang ceramics",
        [(body,blue,incisions),(head,blue,incisions)],tile=1024)


def animate(rig):
    move(rig,LEGS,attack=-.13,drop=.31,chest=9,neck=12,jaw=21,tail=19,step=("Front.L",))
