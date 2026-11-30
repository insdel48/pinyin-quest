"""Dangkang. A pot-fired blue-grey boar, chestnut bronze bristles and wheat engravings."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from common import bone_parent, cord, smooth_path, sphere, surface, sweep
from kit import cast_union
from beasts.bronze_mane import flame_lock, mane_finish
from beasts.relief_bake import Finish, bake_relief, emboss
from materials import guardian_palette
from beasts.forms_ch2 import (SIDES, carved_lock, abraded_swatches, ears, eyes, fixture, horn, legs_from, loft, move,
                             rig_for, swatch, tail_lofts, torso, trace)

STUDIO_SIZE=2.20
CAMERAS=[("concept",(.045,0,1.13),-.73,.50,3.52)]
HAZE=(("Spine",(.02,.36,1.84),(.18,.44,1.95),(.36,.49,2.02),.061),
      ("Spine",(.31,.48,1.2),(.49,.57,1.38),(.65,.55,1.51),.069))
LEGS=legs_from(
    ((-.76,.453,1.12),(-.92,.475,.55),(-.85,.493,.175),(-1.024,.497,.056)),
    ((.75,.419,1.16),(.60,.464,.58),(.992,.498,.193),(.879,.502,.06)),stagger=.14)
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
    swatch("Bristle",(.395,.262,.169),.47,.65,"metal"),
    swatch("Deep bristle",(.284,.228,.170),.54,.57,"metal"),
    swatch("Wheat gold",(.610,.464,.283),.48,.53,"metal"),
    swatch("Quilt seams",(.335,.308,.259),.72,.18,"ceramic"),
    swatch("Mane lip",(.396,.322,.235),.49,.61,"metal"),
    swatch("Inlay",(.402,.355,.268),.58,.25),
)


def skeleton(root):
    return rig_for(root,"Dangkang ceramic skeleton",JOINTS,TAIL,LEGS)


BAMBOO_STEMS=[(-1.02,.35,.26,.53),(-.88,.68,.29,.58),(-.56,1.07,.27,.42)]


def incisions(x,y,z,nx,ny,nz):
    sider=np.clip((abs(ny)-.05)*4.1,0,1)
    stem_mask=np.zeros_like(x)
    leaf_mask=np.zeros_like(x)
    vein_mask=np.zeros_like(x)
    for px,pz,dx,dz in BAMBOO_STEMS:
        stem=[(px,pz),(px+.43*dx,pz+.48*dz),(px+dx,pz+dz)]
        stem_mask=np.maximum(stem_mask,trace(x,z,[stem],.010,.009))
        for t in (.34,.62,.88):
            for side in (-1,1):
                bx=px+t*t*dx
                bz=pz+t*dz
                vx=side*(.155-.024*t)
                vz=.097+.053*t
                length=np.hypot(vx,vz)
                u=((x-bx)*vx+(z-bz)*vz)/(length*length)
                w=((z-bz)*vx-(x-bx)*vz)/length
                tip=np.clip(u,0,1)
                radius=.025*np.sin(math.pi*tip)
                cross=w-.013*np.sin(math.pi*tip)
                leaf=np.clip((radius-abs(cross))/.010,0,1)
                leaf_mask=np.maximum(leaf_mask,leaf)
                vein_mask=np.maximum(vein_mask,leaf*np.exp(-(cross/.004)**2))
    band=5.5*z+4*x+.72*np.sin(8*y)
    seam=np.exp(-(np.sin(band)/.10)**2)*.0016
    relief=(.010*stem_mask+.014*leaf_mask-.010*vein_mask)*sider-seam
    return relief,np.zeros_like(x)


def cheek_detail(x,y,z,nx,ny,nz):
    phase=42*(z+.18*x+.018*np.sin(26*y))
    side=np.clip((abs(ny)-.19)*3,0,1)
    return side*(-.003*(.5+.5*np.cos(phase))**8),np.zeros_like(x)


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
    # Three staggered courses climb over the crown. The whole first half of
    # each lock tracks the casting. Its separate, returning tip clears the row below.
    for row,(start,reach,width) in enumerate(((-1.48,.44,.079),(-1.26,.52,.089),(-1.02,.55,.096))):
        for i in range(8):
            lane=(i-3.5)/3.5
            sign=math.copysign(1,lane)
            x=start+.069*abs(lane)+.026*math.sin(i*2.2+row)
            y=lane*(.205+.052*row)
            reach_i=reach+.040*math.sin(i*1.8+row*.72)
            height_bias=.027*math.sin(i*1.9+row)
            controls=[]
            for t,spread,rise in ((0,0,-.02),(.14,.012,.086),(.33,.054,.134),
                                  (.53,.095,.100),(.77,.111,.082),(1,.086,.136),
                                  (1.02,.043,.217),(.87,.018,.264)):
                along=x+t*reach_i
                lateral=y+sign*spread
                z=height(along,lateral)+rise+height_bias*t
                controls.append((along,lateral,z))
            pieces.append(flame_lock("Layered copper S-lock of the boar crest",controls,width,
                a["Bristle" if i%3 else "Deep bristle"],(0,lane*.66,1),fullness=.79))

    for sign,_ in SIDES:
        for i in range(6):
            x=-1.39+.115*i
            y=.237+.047*i
            z=1.263+.108*i
            pieces.append(flame_lock("Descending hooked copper lock at the temple",[
                (x,sign*y,z),(x+.061,sign*(y+.060),z+.047),
                (x+.147,sign*(y+.115),z+.026),(x+.226,sign*(y+.143),z-.056),
                (x+.304,sign*(y+.139),z-.083),(x+.356,sign*(y+.117),z-.038),
                (x+.335,sign*(y+.094),z+.034),(x+.264,sign*(y+.079),z+.062),
            ],.071,a["Bristle"],(0,sign,.33)))
    fixture("Layered bronze crest and curled temple fringe",rig,"Neck",pieces,ratio=.62)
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
            x=.602+.037*index
            z=1.160+.156*index

            def seat(t,height=0):
                px=x+.375*t
                pz=z+.226*t-.094*t*t+height
                hit,normal,_,_=tree.ray_cast(Vector((px,sign*1.4,pz)),Vector((0,-sign,0)),1.6)
                return None if hit is None else (hit,normal)

            stalk=[seat(i/10) for i in range(11)]
            line=[point+normal*.012 for point,normal in filter(None,stalk)]
            if len(line)<4:
                continue
            pieces.append(cord("Burnished curved wheat stem above clay",line,.011,a["Wheat gold"],7))
            for side in (-1,1):
                for i in range(6):
                    t=.17+.113*i
                    grain=[seat(t+dt,side*h) for dt,h in ((0,0),(.067,.025),(.135,.050),(.183,.058))]
                    if any(sample is None for sample in grain):
                        continue
                    points=[p+n*lift for (p,n),lift in zip(grain,(.009,.023,.026,.014),strict=True)]
                    sizes=((.006,.008),(.012,.019),(.010,.014),(.0014,.0025))
                    kernels=[(point,w,d) for point,(w,d) in zip(points,sizes,strict=True)]
                    pieces.append(sweep("Separate sculpted wheat kernel",smooth_path(kernels,2),
                                        a["Wheat gold"],sides=8,normal=(0,sign,.14)))
        fixture(f"Raised grain ears on the {label} haunch",rig,"Spine",pieces,ratio=.45)


def sculpt(rig):
    a=guardian_palette("Dangkang kiln casting","ceramic",details=DETAILS,
                       customize=mane_finish(abraded_swatches("Metal","Claw","Rim","Wheat gold"),
                                             {"Bristle","Deep bristle"}))
    body=torso(rig,a,LEGS,
        ([(-1.14,0,1.20),(-.90,0,1.28),(-.62,0,1.375),(-.25,0,1.415),
          (.09,0,1.425),(.43,0,1.40),(.77,0,1.385),(1.024,0,1.415),(1.20,0,1.48)],
         [(.360,.366),(.569,.584),(.652,.670),(.688,.733),(.679,.723),
          (.628,.695),(.585,.605),(.418,.442),(.188,.218)]),
        ([(-.655,0,1.23),(-.902,0,1.31),(-1.193,0,1.23)],
         [(.425,.469),(.482,.482),(.322,.264)]),
        ((.327,.343,.164),(.321,.373,.157)),foot="Claw",foot_size=(.352,.334,.185),
        hoof=True,resolution=.014,tris=11600,ankle_overlap=.19)
    head=face(rig,a)
    for part in rig.children:
        if part.parent_bone in {"Head","Jaw"}:
            part.location.z-=.094
    bpy.context.view_layer.update()
    emboss(body,incisions,amount=.41)
    bristles(rig,a,body,head)
    tail_lofts(rig,a,TAIL,[(.123,.108),(.087,.075),(.060,.063),(.031,.037)])
    saddle(rig,a,body)
    wheat_relief(rig,a,body)
    blue=Finish((.270,.327,.356),(.112,.166,.163),(.515,.443,.308),
                (.51,.44,.30),.64,.47,.51,groove_depth=.011,edge_height=.014)
    return a,[body,head],lambda:bake_relief(a,"Dangkang grey bronze",
        [(body,blue,incisions),(head,blue,cheek_detail)])


def animate(rig):
    move(rig,LEGS,attack=-.13,drop=.31,chest=9,neck=12,jaw=21,tail=19,step=("Front.L",))
