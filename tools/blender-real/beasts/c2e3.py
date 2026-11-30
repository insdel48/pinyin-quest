"""Xuanguai tortoise. Falcon-faced bronze, a rock carapace and an articulated snake tail."""
import math

import numpy as np

from common import bone_parent, cord, sphere, surface
from form import feather_row
from kit import cast_union
from mathutils import Vector
from materials import guardian_palette
from beasts.forms_ch2 import (HEX, SIDES, abraded_swatches, eyes, fitted_plate, fixture, legs_from, loft, move,
                             rig_for, sculpt_castings, swatch, tail_lofts, torso)

STUDIO_SIZE=2.56
CAMERAS=[("concept",(.16,0,1.23),-.52,.36,3.80)]
HAZE=(("Spine",(.014,.566,1.63),(.18,.63,1.78),(.43,.64,1.90),.069),
      ("Spine",(-.59,.39,1.73),(-.41,.48,1.87),(-.18,.43,1.96),.052))
LEGS=legs_from(
    ((-.65,.366,.79),(-.73,.702,.504),(-.66,.715,.166),(-.84,.782,.052)),
    ((.64,.396,.755),(.94,.696,.498),(.91,.726,.168),(.76,.778,.052)),stagger=.13)
JOINTS=[(.73,0,.86),(-.55,0,.98),(-.86,0,1.05),(-1.12,0,1.39),
        (-1.16,0,1.28),(-1.43,0,1.22)]
TAIL=[(.98,.036,.95),(1.59,.09,1.34),(1.71,.11,1.76),(1.49,.097,2.29)]
DETAILS=(
    swatch("Stone",(.216,.223,.223),.71,.08),
    swatch("Highlight",(.556,.401,.238),.47,.65,"metal"),
    swatch("Dark feather",(.321,.252,.163),.58,.48,"metal"),
    swatch("Recess",(.147,.115,.092),.65,.28),
    swatch("Falcon bronze",(.413,.297,.159),.51,.64,"metal"),
    swatch("Claw",(.552,.391,.221),.49,.61,"metal"),
    swatch("Shell stone",(.216,.225,.212),.76,.09),
    swatch("Shell scroll",(.394,.332,.237),.62,.47,"metal"),
    swatch("Shell scutes",(.263,.263,.239),.71,.17),
    swatch("Rim",(.58,.405,.216),.42,.72,"metal"),
    swatch("Inlay",(.433,.347,.236),.53,.41),
)
FINISH=("Shell stone","Recess","Rim","Inlay")
SEAL=[
    [(-.62,-.48),(-.62,.37),(-.36,.37),(-.36,.60),(.38,.60),(.38,.36),(.62,.36),(.62,-.46),
     (.37,-.46),(.37,-.62),(-.38,-.62),(-.38,-.48),(-.62,-.48)],
    [(-.43,.16),(.26,.16),(.26,.40),(-.14,.40),(-.14,-.26),(.22,-.26)],
    [(.45,-.16),(.18,-.16),(.18,-.40),(-.43,-.40),(-.43,-.09),(0,-.09),(0,.28)],
]


def skeleton(root):
    return rig_for(root,"Xuanguai carapace skeleton",JOINTS,TAIL,LEGS)


def shell_surface(u,v):
    # The lower edge undulates at the scute joints. Broad marginal scutes cover that lip.
    s,c=math.sin(u),math.cos(u)
    taper=1-.095*c
    x=.08+1.16*c*math.sin(v)
    y=.825*taper*s*math.sin(v)
    z=.86+1.095*math.cos(v)**.79+.035*math.cos(9*u)*math.sin(v)**5
    return (x,y,z)


def shell(rig,a):
    rings=[[shell_surface(i*math.tau/64,v) for i in range(64)]
           for v in (.019,.10,.23,.36,.49,.62,.75,.88,1.01,1.14,1.27,1.40,1.49,1.546,math.pi/2)]
    shell=surface("Single deep arched stone carapace",rings,a["Shell stone"])
    bone_parent(shell,rig,"Spine")
    marginal=[]
    for index in range(18):
        left=(index+.035)*math.tau/18
        right=(index+.965)*math.tau/18
        rows=[]
        for j,(v,offset) in enumerate(((1.37,.006),(1.42,.043),(1.49,.062),(1.55,.058),
                                       (math.pi/2,.028),(math.pi/2,.009))):
            row=[]
            for i in range(7):
                angle=left+(right-left)*i/6
                x,y,z=shell_surface(angle,v)
                row.append((x+math.cos(angle)*offset,y+math.sin(angle)*offset,
                            z-(.039 if j==5 else 0)))
            rows.append(row)
        marginal.append(surface("Carved marginal carapace scute",rows,a["Shell scutes"],closed=False,cap=False))
        points=[rows[2][i] for i in range(7)]
        marginal.append(cord("Lifted shell lip",points,.015,a["Inlay"],6,2))
        if index%2==0:
            angle=(left+right)*.5
            center=Vector(shell_surface(angle,1.496))
            outward=Vector((math.cos(angle),math.sin(angle),0))
            tangent=Vector((-math.sin(angle),math.cos(angle),0))
            center+=outward*.076
            scroll=[]
            for step in range(17):
                t=step/16
                turn=math.tau*1.09*t
                radius=.071*(1-t)+.013
                scroll.append(center+tangent*(radius*math.cos(turn))+
                              Vector((0,0,radius*.61*math.sin(turn))))
            marginal.append(cord("Raised bronze cloud scroll on the stone lip",scroll,.012,
                                  a["Shell scroll"],5))
    fixture("Separate marginal carapace scutes and cloud-scroll lip",rig,"Spine",marginal,ratio=.81)
    return shell


def face(rig,a):
    bronze=a["Falcon bronze"]
    face=cast_union("Falcon cranium and heavy supraorbital ridge",[
        sphere("Raptor cranium",(-1.23,0,1.505),(.308,.254,.279),bronze,28,18),
        *[sphere("Lateral raptor brow",(-1.333,s*.180,1.586),(.181,.112,.102),bronze,
                 20,12,rotation=(0,-.38,s*.17)) for s,_ in SIDES]],
        bronze,.009,4300)
    bone_parent(face,rig,"Head")
    pieces=[loft("Curved raptor upper mandible",
        [(-1.383,0,1.518),(-1.510,0,1.464),(-1.637,0,1.395),(-1.679,0,1.309),(-1.652,0,1.210)],
        [(.132,.095),(.116,.093),(.078,.074),(.043,.05),(.002,.004)],a["Highlight"],sides=29)]
    for sign,_ in SIDES:
        pieces.append(sphere("Dark nostril in the cere",(-1.541,sign*.099,1.481),(.036,.012,.013),
                             a["Recess"],13,8,rotation=(0,.35,sign*.24)))
        pieces.append(cord("Hook of the upper mandible",[(-1.431,sign*.105,1.411),
             (-1.541,sign*.080,1.372),(-1.619,sign*.044,1.334),(-1.645,sign*.011,1.245)],
             .012,a["Recess"],7,3))
    fixture("Hooked beak and cere",rig,"Head",pieces)
    fixture("Lower beak",rig,"Jaw",[loft("Flattened lower mandible",[(-1.36,0,1.352),(-1.474,0,1.332),
          (-1.589,0,1.315),(-1.647,0,1.315)],[(.135,.056),(.098,.047),(.058,.035),(.006,.006)],
          a["Dark feather"],sides=21)])
    eyes(rig,a,(-1.409,.276,1.568),size=.90)
    return face


def feathers(rig,a):
    for sign,_ in SIDES:
        pieces=[]
        for tier in range(4):
            roots=[]
            tips=[]
            for i in range(7):
                x=-1.405+i*.070+.019*tier
                y=sign*(.12+i*.020+.009*tier)
                z=1.699-.165*tier-.052*(i/6)**2
                roots.append((x,y,z))
                tips.append((x+.174+.022*i,y+sign*(.126+.024*tier),
                             z-.239-.032*tier+.035*math.cos(i*.7)))
            pieces+=feather_row("Overlapping cast raptor hackle",roots,tips,
                lambda i:a[("Falcon bronze","Dark feather","Highlight")[(i+tier)%3]],
                normal=(0,sign,.24),half_width=.067+.006*tier,camber=.062,bend=(.025,0,-.026))
        fixture("Bronze neck hackle",rig,"Neck",pieces,ratio=.59)
        brow=feather_row("Spread metallic crown feathers",
            [(-1.440+i*.039,sign*(.065+.028*i),1.631+.013*i) for i in range(5)],
            [(-1.165+i*.048,sign*(.104+.025*i),1.741+.048*math.cos(i*.7)) for i in range(5)],
            lambda i:a["Highlight" if i%2 else "Falcon bronze"],normal=(-.15,sign*.38,1),
            half_width=.057,camber=.032,bend=(0,0,.013))
        orbital=feather_row("Swept supraorbital quills",
            [(-1.481+i*.046,sign*(.167+i*.026),1.627+.019*i) for i in range(4)],
            [(-1.266+i*.043,sign*(.252+i*.031),1.668+.020*i) for i in range(4)],
            lambda i:a["Highlight" if i%2 else "Falcon bronze"],normal=(-.22,sign*.53,.87),
            half_width=.039,camber=.034,bend=(.022,0,.017))
        fixture("Pointed prairie falcon crown",rig,"Head",brow+orbital,ratio=.78)


def scales(x,y,z,nx,ny,nz):
    v=z/.095
    row=np.floor(v)
    u=(x+.42*np.abs(y))/.113+.5*np.mod(row,2)
    dx=abs(np.mod(u,1)-.5)
    dy=abs(np.mod(v,1)-.5)
    ridge=np.maximum(dx,dy+.46*dx)
    leg=np.clip((.86-z)*4.8,0,1)
    groove=np.clip((ridge-.455)*15,0,1)*leg
    lip=np.clip((ridge-.38)*9,0,1)*(1-groove)*leg
    return groove*.77,lip*.49-groove*.95


def shell_seams(x,y,z,nx,ny,nz):
    # Locally staggered hexagonal scutes, concentric growth lines, and fractured layers.
    u=(x-.08)/.41+.033*np.sin(15*y)
    v=y/.35+.056*np.cos(9*x+5*z)
    row=np.floor(v)
    metric=np.full(x.shape,3,dtype=np.float32)
    for offset in (-1,0,1):
        r=row+offset
        dv=abs(v-r-.5)
        du=abs(np.mod(u+.5*np.mod(r,2),1)-.5)
        measure=np.maximum(du,dv*.70+du*.48)
        metric=np.minimum(metric,measure)
    zone=np.clip((z-.895)*6,0,1)
    groove=np.exp(-((metric-.488)/.047)**2)*zone
    inner=np.exp(-((metric-.390)/.045)**2)*zone
    flake=.5+.5*np.sin(23*x-17*y+5*np.sin(12*z+4*y))
    stratum=(.5+.5*np.sin(29*metric+1.4*flake))**13*zone
    return np.clip(.91*groove+.32*stratum+.10*flake,0,1), .76*inner-.99*groove-.38*stratum


def plates(rig,a,carapace):
    mounts=(
        ((-.57,.174,1.795),(.265,0,.138),(0,.283,-.062)),
        ((-.06,-.22,1.855),(.291,0,.042),(0,.275,.081)),
        ((.52,-.482,1.656),(.294,0,-.132),(0,.255,.161)),
    )
    for i,(center,u,v) in enumerate(mounts,1):
        fitted_plate(rig,a,i,"Spine",carapace,center,u,v,HEX,.059,SEAL,
                     stand_off=.051,finish=FINISH,detail=.76,depth_scale=.72,fissure=True)


def sculpt(rig):
    a=guardian_palette("Xuanguai basalt and bronze","bronze",details=DETAILS,
                       customize=abraded_swatches("Falcon bronze","Highlight","Claw","Rim","Inlay"))
    body=torso(rig,a,LEGS,
        ([(-1.00,0,.787),(-.78,0,.804),(-.53,0,.84),(-.17,0,.851),
          (.20,0,.849),(.58,0,.830),(.89,0,.815),(1.122,0,.856)],
         [(.143,.249),(.252,.468),(.340,.595),(.362,.665),
          (.376,.684),(.312,.601),(.253,.496),(.093,.167)]),
        ([(-.74,0,.916),(-.94,0,1.09),(-1.05,0,1.30),(-1.126,0,1.453)],
         [(.181,.191),(.224,.229),(.191,.166),(.119,.128)]),
        ((.232,.254,.164),(.231,.267,.159)),foot="Stone",foot_size=(.381,.386,.174),
        resolution=.013,ankle_overlap=.15,tris=13200)
    carapace=shell(rig,a)
    face(rig,a)
    feathers(rig,a)
    tail_lofts(rig,a,TAIL,[(.204,.185),(.171,.166),(.135,.123),(.074,.068)],scute="Recess")
    fixture("Hooked and tapering stone snake tail tip",rig,"Tail.03",[
        loft("Snake tail tip",[(1.49,.097,2.26),(1.51,.085,2.385),(1.65,.081,2.475),
             (1.84,.067,2.505)],[(.077,.071),(.069,.063),(.038,.032),(.002,.001)],a["Stone"]),
    ])
    plates(rig,a,carapace)
    under=((.276,.274,.244),(.154,.155,.143),.73,.08,.15)
    black=((.202,.208,.214),(.088,.097,.103),.75,.09,.19)
    return a,[body,carapace],lambda:sculpt_castings(a,"Xuanguai stone",
        [(body,under,scales),(carapace,black,shell_seams)],tile=1024)


def animate(rig):
    move(rig,LEGS,attack=-.097,drop=.249,chest=6,neck=18,jaw=17,tail=17,step=("Front.L",),shell=True)
