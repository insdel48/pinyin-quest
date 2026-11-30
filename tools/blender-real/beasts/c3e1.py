"""Chiwen: a jade fish body with an upturned bronze caudal blade."""
import math

import numpy as np
from mathutils import Vector

from common import bone_parent, cord, merge, mesh_object, simplify, skin, smooth_path, sphere
from form import spiral_relief
from kit import armor, guardian_rig, joint_chain, rotation
from materials import guardian_palette
from beasts.c3_cast import JADE_BRONZE, bake_cast, scale_incisions
from beasts.c3_metalwork import LOCK_METAL, crowned_mane, lock_finish, remove_stock_ruff
from beasts.forms_ch3 import (LEAF, SIDES, WAVES, animal_head, animate_guardian,
                              bend_weights, blade, loft, mount, plated_ring)

STUDIO_SIZE=2.4
CAMERAS=[("concept",(.02,0,1.19),-.68,.087,3.42),
         ("head",(-.98,0,1.71),-.60,.09,1.78)]
BODY=[(-1.19,0,1.05),(-1.08,0,.91),(-.75,0,.72),(-.35,0,.655),
      (.11,0,.59),(.49,0,.56),(.78,0,.58),(1.04,0,.73),
      (1.26,0,1.00),(1.39,0,1.29),(1.43,0,1.59)]
RADII=[(.25,.26),(.36,.48),(.48,.64),(.56,.65),(.52,.58),(.43,.48),
       (.30,.35),(.225,.27),(.166,.204),(.113,.16),(.075,.086)]
TAIL=BODY[6:]
TAIL_NAMES=("Tail.01","Tail.02","Tail.03","Tail.04")
HAZE=(("Chest",(-.98,.31,.98),(-1.03,.46,1.21),(-.93,.54,1.35),.095),
      ("Spine",(.15,.50,.73),(.38,.58,.91),(.59,.52,1.02),.09))
DETAILS=(
    LOCK_METAL,
    ("Verdigris scale joints",(.278,.414,.328),.57,.42,"metal",0),
    ("Dorsal fan membrane",(.402,.308,.177),.55,.62,"bronze",0),
    ("Sea jade scales",(.210,.350,.306),.47,.20,"jade",0),
    ("Jade scale edges",(.307,.452,.363),.45,.27,"jade",0),
    ("Bronze flutes",(.34,.265,.167),.55,.62,"bronze",0),
    ("Bronze gold rims",(.59,.410,.202),.39,.76,"metal",0),
    ("Cobalt jade",(.123,.204,.501),.38,.29,"jade",0),
    ("Blue polished edges",(.270,.395,.714),.40,.21,"jade",0),
    ("Lapis seam",(.084,.123,.284),.56,.23,"jade",0),
    ("Pearl droplets",(.44,.70,.68),.23,.32,"jade",0),
    ("Mouth interior",(.082,.068,.071),.70,.1,"jade",0),
)
FINISH=("Cobalt jade","Lapis seam","Bronze gold rims","Blue polished edges")
SCALE_OUTLINE=[(-1,.30),(-.74,.79),(0,.83),(.74,.79),(1,.30),(.74,-.46),
               (.31,-.81),(0,-.89),(-.31,-.81),(-.74,-.46)]


def skeleton(root):
    bones=[
        ("Spine",(.53,0,.57),(-.19,0,.68),"Master"),
        ("Chest",(-.23,0,.67),(-.89,0,.99),"Spine"),
        ("Head",(-.75,0,1.38),(-1.42,0,1.47),"Chest"),
        ("Jaw",(-.91,0,1.32),(-1.45,0,1.25),"Head"),
    ]
    return guardian_rig(root,"Chiwen skeleton",bones+joint_chain("Spine",TAIL_NAMES,TAIL))


def fin(rig,a,joint,name,root,contour,*,normal=(0,-1,0)):
    """Trace each continuous lobe and its radial rays in the swept bronze web."""
    root=Vector(root)
    normal=Vector(normal).normalized()
    edge=[p for p,_,_ in smooth_path([(p,1,1) for p in contour],3)]
    n=len(edge)
    sections=(.22,.44,.64,.81,.93,1)
    def fin_surface(t,i):
        border=Vector(edge[i])
        fan=(border-root)
        camber=math.sin(math.pi*t)*(.040+.034*math.cos(i*math.tau/3))
        roll=.050*max(0,(t-.81)/.19)**1.55
        return root.lerp(border,t)+normal*(camber+roll)-fan.normalized()*roll*.46
    pts=[root]+[fin_surface(t,i) for t in sections for i in range(n)]
    faces=[(0,i+1,i+2) for i in range(n-1)]
    for ring in range(len(sections)-1):
        start=1+ring*n
        faces.extend((start+i,start+i+n,start+i+n+1,start+i+1) for i in range(n-1))
    uv=[(.5,0)]+[(i/(n-1),t) for t in sections for i in range(n)]
    web=mesh_object(name,pts,faces,a["Dorsal fan membrane"],[uv[i] for face in faces for i in face])
    rim=[fin_surface(1,i) for i in range(n)]
    parts=[web,cord("Rolled and burnished copper lip",rim,.011,a["Bronze gold rims"],6)]
    for i in range(0,n,3):
        points=[fin_surface(t,i)+normal*lift for t,lift in
                ((.05,.001),(.26,.015),(.55,.019),(.81,.014),(.949,.007),(1,.004))]
        parts.append(loft("Raised sweeping fin bone",points,
            [(.009,.010),(.023,.020),(.019,.017),(.013,.015),(.009,.012),(.002,.003)],
            a["Bronze gold rims"],normal=normal,sides=7,steps=2))
    mount(rig,joint,name,parts,.64)


def scale_and_lock_finish(label,base,orm,normal):
    lock_finish(label,base,orm,normal)
    if label=="Dorsal fan membrane":
        v,u=np.mgrid[0:1:complex(len(base)),0:1:complex(len(base))]
        fold=.5-.5*np.cos(math.tau*(6*u+.061*np.sin(3.4*v)))
        ground=np.array((.359,.294,.187))
        verdigris=np.array((.085,.208,.167))
        shadow=(fold**1.84)*(.44+.33*np.sin(np.pi*v))
        base[:]=ground+shadow[...,None]*(verdigris-ground)
        orm[:,:,0]=1-.22*shadow
        orm[:,:,1]=.54+.17*shadow
        normal[:,:,0]=np.clip(normal[:,:,0]+.112*np.sin(math.tau*6*u),0,1)
        return
    if label not in ("Verdigris scale joints","Jade scale edges"):
        return
    y,x=np.mgrid[-1:1:complex(len(base)),-1:1:complex(len(base))]
    radius=np.maximum(np.abs(x)*.94,np.hypot(x*.74,y))
    stain=np.clip((radius-.68)/.27,0,1)**1.35
    polish=np.exp(-np.square((radius-.709)/.063))*(.35+.17*np.clip(-y,0,1))
    patina=np.array((.052,.147,.117))
    ground=np.array((.263,.401,.318))
    bright=np.array((.635,.512,.307))
    base[:]=ground+(patina-ground)*stain[...,None]+(bright-ground)*polish[...,None]
    if label=="Jade scale edges":
        base[:]*=np.array((.64,.79,.72))
    orm[:,:,0]=1-.33*stain
    orm[:,:,1]=.57+.18*stain-.21*polish
    orm[:,:,2]=.57-.25*stain+.155*polish


def dorsal_fan(rig,a,x,z,height,index):
    """Sculpt a folded fan with scalloped webbing and seven cast bone rays."""
    root=Vector((x-.17,-.067,z-.087))
    ribs=[]
    sections=(.13,.27,.43,.60,.77,.90,1)
    for i in range(7):
        u=i/6
        angle=1.64-1.27*u
        reach=height*(1.00-.12*u+.055*math.sin(math.pi*u))
        crest=root+Vector((reach*math.cos(angle),-.021-.040*math.sin(math.pi*u),
                           reach*math.sin(angle)))
        tip=crest+Vector((.103-.049*u,-.016+.044*u,-height*(.12-.04*u)))
        path=[(root,.015,.016),
              (root.lerp(crest,.31)+Vector((-.051,-.029,.021)),.020,.017),
              (root.lerp(crest,.71)+Vector((-.044,-.046,.033)),.016,.014),
              (crest,.012,.009),(tip,.002,.002)]
        ribs.append(smooth_path(path,4))
    rings=[]
    for t in sections:
        k=round(t*(len(ribs[0])-1))
        ring=[]
        for a0,b0 in zip(ribs,ribs[1:]):
            a0,b0=Vector(a0[k][0]),Vector(b0[k][0])
            for lane in range(3):
                u=lane/3
                p=a0.lerp(b0,u)
                p=p.lerp(root,(.094*t**3)*math.sin(math.pi*u))
                p.y+=.036*math.sin(math.pi*u)*math.sin(t*math.pi*.83)
                ring.append(p)
        rings.append(ring+[Vector(ribs[-1][k][0])])
    count=len(rings[0])
    nodes=[p for ring in rings for p in ring]
    faces=[(j*count+i,j*count+i+1,(j+1)*count+i+1,(j+1)*count+i)
           for j in range(len(rings)-1) for i in range(count-1)]
    uv=[(i%count/(count-1),i//count/(len(rings)-1)) for f in faces for i in f]
    parts=[mesh_object("Scalloped membrane of the folded dorsal fan",nodes,faces,
              a["Dorsal fan membrane"],uv)]
    for i,path in enumerate(ribs):
        points=[Vector(p)+Vector((0,-.006,0)) for p,_,_ in path]
        parts.append(loft("Tapering bronze bone ray with a recurved tip",points,
              [(w,d) for _,w,d in path],a["Bronze gold rims" if i%2==0 else "Bronze flutes"],
              sides=6,steps=1))
    mount(rig,"Spine","Layered bronze dorsal fan "+str(index),parts,.59)


def body_and_fins(rig,a):
    body=loft("Continuous jade body with rounded belly and tapered caudal peduncle",
              BODY,RADII,a["Sea jade scales"],sides=40,steps=5)
    tail_weights=bend_weights(TAIL,TAIL_NAMES)
    def weights(v):
        if v.x>.79:
            return tail_weights(v)
        t=max(0,min(1,(.79-v.x)*9))
        front=max(0,min(1,(-v.x-.05)*1.5))
        return {"Chest":t*front,"Spine":t*(1-front),TAIL_NAMES[0]:1-t}
    for vertex in body.data.vertices:
        vertex.co.z=max(.002,vertex.co.z)
    body.data.update()
    skin(body,rig,weights)
    for sign,side in SIDES:
        scales=[]
        for row in range(10):
            z=.165+row*.117
            for i in range(13):
                x=-1.07+(i+.5*(row%2))*.171
                hit,position,normal,_=body.ray_cast((x,sign*1.45,z),(0,-sign,0),distance=1.4)
                if not hit or abs(normal.y)<.38:
                    continue
                u=Vector((0,0,1)).cross(normal).normalized()
                v=normal.cross(u).normalized()
                scales.append(plated_ring(position-normal*.013,u*.094,v*.091,
                    SCALE_OUTLINE,.047,a["Verdigris scale joints"],
                    "Overlapping fitted jade scallop"))
        skin(simplify(merge("Ordered hand-carved flank scales "+side,scales),.456),rig,weights)
        fin(rig,a,"Chest","Weight bearing ventral flipper "+side,(-.92,sign*.278,.53),
            [(-1.23,sign*.40,.045),(-1.03,sign*.67,.016),(-.56,sign*.79,.016),
             (-.76,sign*.61,.117),(-.89,sign*.48,.32)])
        fin(rig,a,"Spine","Trailing ground fin "+side,(.50,sign*.32,.41),
            [(.38,sign*.57,.060),(.78,sign*.75,.016),(1.17,sign*.57,.017),
             (.96,sign*.51,.112),(.84,sign*.48,.29)])
        f=sign*.512
        mount(rig,"Spine","Bronze wave filigree "+side,[
            cord("Arcing gilt jade seam",[(-.55,f,.48),(-.29,f*1.12,.33),(.05,f*1.11,.28),
                 (.38,f*.92,.31),(.61,f*.80,.43),(.78,f*.60,.58)],.014,a["Bronze gold rims"],7,3),
            *[spiral_relief("Gilded spandrel of wave ornament",(x,sign*y,z),((-sign,0,0),(0,0,1)),
                           radius,.023,1.27,.015,a["Bronze gold rims"]) for x,y,z,radius in
                           ((-.36,.568,.75,.141),(.019,.594,.81,.144),(.37,.504,.59,.116))],
            *[cord("Raised gill fold",[(.20+dx,sign*.501,.61),(.34+dx,sign*.471,.70),
                      (.39+dx,sign*.421,.84)],.012,a["Jade scale edges"],6,3) for dx in (-.24,-.15,-.06)],
        ])
        for i in range(5):
            radius=.019+.006*(i%3)
            bone_parent(sphere("Small carved bubble",(-1.32+i*.097,sign*(.38+(i%2)*.072),
                        1.12+i*.048+math.sin(i*3)*.045),(radius,)*3,a["Pearl droplets"],10,7),rig,"Chest")
    fin_profiles=((-.42,1.29,.94),(-.13,1.29,.81),(.17,1.21,.64),
                  (.50,1.07,.49),(.78,.94,.36),(1.045,1.01,.25))
    for i,(x,z,height) in enumerate(fin_profiles,1):
        dorsal_fan(rig,a,x,z,height,i)
    fin(rig,a,"Tail.04","Upturned scimitar caudal fin",(1.34,0,1.14),
        [(1.23,0,1.47),(1.02,0,1.65),(.86,0,1.74),(1.03,0,1.79),(1.22,0,1.77),
         (1.20,0,1.96),(1.04,0,2.22),(.83,0,2.35),(1.19,0,2.28),
         (1.44,0,2.07),(1.58,0,1.79),(1.55,0,1.48)])
    return body


def gill_neck(rig,a):
    neck=loft("Continuous sculpted throat and gill saddle",
        [(-.74,0,1.075),(-.76,0,1.225),(-.80,0,1.371),(-.84,0,1.502),(-.91,0,1.575)],
        [(.371,.267),(.34,.307),(.27,.259),(.236,.256),(.18,.187)],
        a["Sea jade scales"],sides=27)
    def weights(v):
        share=max(0,min(1,(v.z-1.26)*4.25))
        return {"Chest":1-share,"Head":share}
    skin(neck,rig,weights)
    blades=[]
    for sign,_ in SIDES:
        for row in range(4):
            x=-.985+.088*row
            z=1.432+.015*row
            blades+=blade("Carved crescent gill cover",
                [(x-.062,sign*.208,z+.066),(x-.010,sign*.238,z+.020),
                 (x+.035,sign*.267,z-.047),(x+.055,sign*.297,z-.147),
                 (x+.104,sign*.305,z-.204)],
                [(.003,.009),(.013,.025),(.021,.037),(.017,.031),(.001,.001)],
                a,"Sea jade scales","Bronze flutes",(0,sign,.18))
    skin(simplify(merge("Imbricate gill crescents",blades),.49),rig,weights)
    return neck


def plating(rig,a):
    settings=[
        ("Chest",(-1.310,-.028,1.148),(0,-.282,0),(.036,0,.208),.089),
        ("Chest",(-1.349,-.058,.584),(0,-.351,0),(.028,0,.305),.111),
        ("Spine",(-.029,-.195,1.207),(.521,0,-.151),(0,.351,.234),.141),
    ]
    for index,(joint,c,u,v,bulge) in enumerate(settings,1):
        c,u,v=map(Vector,(c,u,v))
        n=u.cross(v).normalized()
        scales=[]
        for row,count in enumerate((3,4,3)):
            y=.49-row*.42
            for i in range(count):
                x=(i-(count-1)/2)*.408
                point=c+u*x+v*y+n*(bulge*(1-.72*x*x-.70*y*y)+.036)
                scales.append(plated_ring(point,u*.237,v*.276,SCALE_OUTLINE,.019,
                    a["Cobalt jade" if (i+row)%3 else "Blue polished edges"],"Layered sapphire scale"))
        armor(rig,a,index,joint,c,u,v,LEAF,bulge,[WAVES[0],WAVES[3]],scales,
              finish=FINISH,detail=.97,depth_scale=.90)


def forehead_relief(rig,a,head):
    ornaments=[]
    outline=[(-.85,.27),(-.55,.67),(.49,.67),(.91,.22),(.64,-.53),(0,-.75),(-.64,-.53)]
    for row in range(4):
        x=-1.18+row*.103
        for column in range(5):
            y=(column-2+.24*(row%2))*.082
            hit,p,n,_=head.ray_cast((x,y,2.31),(0,0,-1),distance=.78)
            if not hit or n.z<.53:
                continue
            u=Vector((0,1,0))
            v=n.cross(u).normalized()
            u=v.cross(n)
            ornaments.append(plated_ring(p-n*.006,u*.048,v*.060,outline,.020,
                         a["Jade scale edges"],"Worked copper plate on dragon forehead"))
    for sign,_ in SIDES:
        guide=[(-1.245,sign*.162,1.773),(-1.15,sign*.239,1.809),(-1.034,sign*.296,1.847),
               (-.918,sign*.303,1.888),(-.825,sign*.271,1.945)]
        ornaments+=blade("Layered bronze-green supraorbital ridge",guide,
              [(.004,.005),(.013,.021),(.018,.025),(.016,.025),(.002,.002)],
              a,"Sea jade scales","Bronze flutes",(0,sign,.41))
    mount(rig,"Head","Small bronze scales and chased brow crests",ornaments,.72)


def face_engraving(x,y,z,nx,ny,nz):
    return scale_incisions(x,y,z,nx,ny,nz,pitch=.092,depth=.54)


def sculpt(rig):
    a=guardian_palette("Chiwen","jade",size=1024,details=DETAILS,customize=scale_and_lock_finish)
    body=body_and_fins(rig,a)
    neck=gill_neck(rig,a)
    head=animal_head(rig,a,(-.752,0,1.641),(1.02,1.29,.93),"fish","Sea jade scales",
                     "Bronze gold rims","Bronze flutes","Bronze flutes",ruff=1.14)
    remove_stock_ruff(rig)
    crowned_mane(rig,a,(-.752,0,1.64),(1.02,1.22,.98),
                 reach=.49,width=.071,rows=(10,8),ratio=.46)
    plating(rig,a)
    forehead_relief(rig,a,head)
    face=((.098,.233,.170),(.310,.356,.230),(.035,.104,.077),.68,.59)
    castings=[(body,JADE_BRONZE,scale_incisions),(neck,JADE_BRONZE,scale_incisions),
              (head,face,face_engraving)]
    return a,[obj for obj,_,_ in castings],lambda:bake_cast(a,"Chiwen",castings)


def animate(rig):
    def pose(*,lift=0,pitch=0,jaw=0,tail=0,yaw=0):
        bones={"Chest":rotation((0,1,0),pitch),
               "Head":rotation((0,0,1),yaw),"Jaw":rotation((0,1,0),jaw),
               "Master":rotation((0,1,0),0,(0,0,lift))}
        for i,bone in enumerate(TAIL_NAMES):
            bones[bone]=rotation((0,1,0),tail*(.46+.16*i))
        return bones,{}
    animate_guardian(rig,pose,(),breath=pose(pitch=1.8,tail=-2,yaw=2),
        gather=pose(pitch=-5,tail=-16),roar=pose(pitch=11,jaw=-31,tail=8),
        launch=pose(pitch=7,jaw=-13,tail=-24),strike=pose(pitch=-5,jaw=-34,tail=33),
        recoil=pose(pitch=-2,jaw=-6,tail=6,yaw=-6),bow=pose(pitch=-17,tail=11,yaw=7),
        down=pose(pitch=-24,jaw=-6,tail=15,yaw=10))
