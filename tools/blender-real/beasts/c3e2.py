"""Chaofeng: a lean, sighthound-like bronze guardian with a storm-wave ruff."""
import math

import numpy as np
from mathutils import Vector

from common import cord, skin
from kit import armor, guardian_rig, joint_chain, leg_names, rotation, transition
from materials import FAMILIES, guardian_palette
from sculpt_bake import bake_sculpt
from beasts.forms_ch3 import (LEAF, SIDES, WAVES, animal_head, animate_guardian,
                              articulated_body, bend_weights, flame_lock, loft, mount, wave_relief)

STUDIO_SIZE=2.44
SCALE=(1,1,.95)
CAMERAS=[("concept",(.15,0,1.17),-.65,.07,3.41),
         ("head",(-.78,0,1.86),-.65,.055,1.70)]
LEGS={
    "Front.L":((-.56,.279,1.36),(-.44,.316,.735),(-.60,.331,.128),(-.731,.332,.064)),
    "Front.R":((-.69,-.275,1.34),(-.53,-.292,.744),(-.75,-.311,.127),(-.879,-.312,.064)),
    "Hind.L":((.69,.255,1.35),(.47,.289,.889),(.91,.340,.168),(.815,.348,.064)),
    "Hind.R":((.76,-.251,1.35),(.55,-.275,.91),(1.088,-.314,.174),(.992,-.318,.063)),
}
CHAINS=[(leg_names(label),points) for label,points in LEGS.items()]
TAIL=[(.81,0,1.35),(1.103,.021,1.365),(1.36,.049,1.29),(1.58,.088,1.23),
      (1.80,.125,1.37),(1.89,.134,1.61)]
TAIL_NAMES=tuple("Tail.%02d"%i for i in range(1,len(TAIL)))
HAZE=(("Chest",(-.77,.34,1.287),(-.54,.45,1.49),(-.28,.50,1.65),.10),
      ("Spine",(.39,.248,1.38),(.61,.34,1.53),(.79,.39,1.61),.091))
DETAILS=(
    ("Sea green dark cast",(.182,.278,.249),.63,.56,"bronze",0),
    ("Wave copper",(.33,.232,.155),.49,.68,"bronze",0),
    ("Hammered brass",(.507,.346,.190),.44,.65,"metal",0),
    ("Copper engraving",(.277,.158,.093),.61,.57,"metal",0),
    ("Blue-green wire",(.264,.408,.363),.51,.60,"bronze",0),
)
FINISH=("Wave copper","Copper engraving","Hammered brass","Horn and talons")


def skeleton(root):
    bones=[("Spine",(.51,0,1.37),(-.25,0,1.45),"Master"),
           ("Chest",(-.29,0,1.43),(-.67,0,1.55),"Spine"),
           ("Neck",(-.64,0,1.46),(-.84,0,1.82),"Chest"),
           ("Head",(-.74,0,1.88),(-1.35,0,1.84),"Neck"),
           ("Jaw",(-.94,0,1.78),(-1.42,0,1.72),"Head")]
    return guardian_rig(root,"Chaofeng skeleton",bones+joint_chain("Spine",TAIL_NAMES,TAIL),CHAINS)


def casting(rig,a):
    points=[(-.91,0,1.46),(-.73,0,1.40),(-.51,0,1.40),(-.23,0,1.45),
            (.08,0,1.51),(.38,0,1.47),(.68,0,1.38),(.87,0,1.33),(1.00,0,1.34)]
    trunk=loft("Deep forequarters, tucked waist and arched haunches",points,
        [(.17,.22),(.30,.423),(.371,.441),(.333,.323),(.224,.216),(.261,.245),(.321,.319),
         (.229,.234),(.059,.073)],a["Sea green dark cast"],sides=31,steps=4)
    body=articulated_body(rig,a,LEGS,trunk,"Sea green dark cast","Horn and talons")
    neck=loft("High wolf neck and carved throat",
        [(-.54,0,1.37),(-.64,0,1.59),(-.76,0,1.79),(-.83,0,1.947)],
        [(.289,.238),(.27,.227),(.210,.188),(.170,.132)],a["Sea green dark cast"],sides=25)
    def neck_weights(v):
        share=transition(1.47,1.79,v.z)
        return {"Neck":share,"Chest":1-share}
    skin(neck,rig,neck_weights)
    return body,neck


def ruff_and_tail(rig,a):
    for s,side in SIDES:
        strands=[]
        for row,count in enumerate((8,7)):
            for i in range(count):
                t=i/(count-1)
                x=-.795+.085*row+.10*t
                y=s*(.127+.094*row+.094*math.sin(t*math.pi))
                z=2.071-.766*t+.032*row
                reach=.42+.10*row+.15*math.sin(t*math.pi)+.073*math.cos(i*2.1)
                end=(x+reach,y+s*(.15+.026*row),z+.027-.14*t+.067*math.cos(i*2.74))
                path=[(x,y,z),(x+.16,y+s*.112,z+.050+.029*math.sin(i*2)),(x+reach*.62,y+s*.18,z-.020),end]
                width=.088+.013*math.sin(i*2.8)
                strands.append(flame_lock("Overlapping carved crest of the bronze ruff",path,width,
                    a,"Wave copper",(0,s,.16),
                    curl=1 if i%4 else -.85,radius=.089+.023*math.sin(i*2.3)))
        mount(rig,"Neck","Layered water-wave bronze ruff "+side,strands,.53)
    tail=loft("Tapered wolf tail",TAIL,[(.13,.14),(.120,.126),(.10,.10),(.088,.095),
        (.061,.077),(.009,.015)],a["Wave copper"],sides=22)
    skin(tail,rig,bend_weights(TAIL,TAIL_NAMES))
    for tier,count in enumerate((6,7)):
        strands=[]
        for i in range(count):
            t=i/(count-1)
            phase=i*2.41+tier*.83
            x=1.052+.175*t-.105*tier
            y=.045+.152*math.sin(phase)
            z=1.365+.099*math.cos(phase)
            dx=.57+.12*tier+.12*math.cos(phase+.63)
            bend=.095*math.cos(phase)
            path=[(x,y,z),(x+dx*.27,y+.029,z+.027+bend*.34),
                  (x+dx*.64,y+.054,z-.102+bend), (x+dx,y+.084,z-.054+bend*.83)]
            strands.append(flame_lock("Broad curling cast tail lock",path,.088+.018*math.cos(phase),
                            a,"Wave copper",(0,-1,.17),curl=1 if i%3 else -.85,
                            radius=.103+.021*math.cos(phase)))
        mount(rig,TAIL_NAMES[2],"Layered bronze wave tail tier "+str(tier+1),strands,.48)


def plating(rig,a,body):
    armor(rig,a,1,"Chest",(-.921,0,1.304),(0,-.335,0),(.124,0,.350),LEAF,.134,
          WAVES,finish=FINISH,detail=1.02,depth_scale=.91)
    for i,(s,side) in enumerate(SIDES,2):
        joint="FrontShin."+side
        hip,knee,ankle,_=map(Vector,LEGS["Front."+side])
        position=knee.lerp(ankle,.22)+Vector((-.085,s*.036,.018))
        armor(rig,a,i,joint,position,(-s*.127,-.096,s*.028),(.052,0,.325),LEAF,.064,
              WAVES,finish=FINISH,detail=.77,depth_scale=.73)
        for x,z,radius,joint in ((-.535,1.36,.207,"Chest"),(.36,1.45,.157,"Spine"),
                                 (.69,1.36,.199,"Spine"),(-.54,1.04,.117,"Front."+side),
                                 (.61,.99,.117,"Hind."+side)):
            pieces=[]
            for offset in (0,.037,.072):
                path=[]
                for k in range(36):
                    t=k/35
                    r=(radius-offset)*(.96-.77*t)
                    angle=math.tau*1.13*t-1.3
                    u=x+r*math.cos(angle)
                    v=z+r*math.sin(angle)*.84
                    hit,p,n,_=body.ray_cast((u,s*1.4,v),(0,-s,0),distance=1.4)
                    if hit and abs(n.y)>.24:
                        path.append(p+n*.006)
                if len(path)>7:
                    pieces.append(cord("Sunken bronze wave seam",path,.010,a["Copper engraving"],5))
                    pieces.append(cord("Worn ridge beside the sea-wave seam",[
                        point+Vector((0,s*.004,.008)) for point in path],.006,
                        a["Blue-green wire"],5))
            if pieces:
                mount(rig,joint,"Layered tidal engraving "+side,pieces,.44)


def incisions(x,y,z,nx,ny,nz):
    groove,lip=wave_relief(x,y,z,nx,ny,nz,pitch=.187)
    flow=48*(z+.052*np.cos(8*x)+.028*np.sin(14*x+3*y))
    comb=np.clip((np.cos(flow)-.72)*5,0,1)
    fade=.29+.39*np.square(np.sin(3*x-4*z))
    return np.maximum(groove*fade,comb*.53),np.maximum(lip*fade,comb*.38)


def sculpt(rig):
    a=guardian_palette("Chaofeng","bronze",size=1024,details=DETAILS)
    body,neck=casting(rig,a)
    head=animal_head(rig,a,(-.766,0,1.879),(.91,.82,.76),"wolf","Sea green dark cast",
                     "Hammered brass","Horn and talons","Wave copper",ruff=1.13)
    ruff_and_tail(rig,a)
    plating(rig,a,body)
    def bake():
        FAMILIES["chaofeng bronze"]=((.174,.221,.192),(.458,.385,.253),(.042,.141,.119),.60,.59)
        try:
            bake_sculpt(a,"Bronze with saltwater patina",
                [(body,"chaofeng bronze",incisions),(neck,"chaofeng bronze",incisions),
                 (head,"chaofeng bronze",None)],tile=644)
        finally:
            del FAMILIES["chaofeng bronze"]
    return a,[body,neck,head],bake


def animate(rig):
    labels=list(LEGS)
    def pose(*,x=0,z=0,neck=0,jaw=0,tail=0,chest=0,yaw=0,feet=None):
        bones={"Master":rotation((0,1,0),0,(x,0,z)),
               "Chest":rotation((0,1,0),chest),"Neck":rotation((0,1,0),neck),
               "Head":rotation((0,0,1),yaw),"Jaw":rotation((0,1,0),jaw)}
        for i,bone in enumerate(TAIL_NAMES):
            bones[bone]=rotation((0,0,1),tail*(.7+i*.17))
        return bones,feet or {}
    animate_guardian(rig,pose,CHAINS,breath=pose(z=-.011,neck=2,tail=4),
        gather=pose(x=.018,z=-.091,chest=-6,neck=4,tail=-10),
        roar=pose(z=-.022,chest=3,neck=19,jaw=-33,tail=14),
        launch=pose(z=.21,x=-.06,chest=7,neck=9,jaw=-17,tail=17,
                    feet=dict(zip(labels,[(-.27,.03,.53),(-.25,-.03,.49),(-.05,0,.32),(-.04,0,.30)]))),
        strike=pose(z=.13,x=-.10,chest=-10,neck=8,jaw=-23,
                    feet=dict(zip(labels,[(-.39,.040,.28),(-.32,-.04,.25),(-.04,0,.23),(-.07,0,.22)]))),
        recoil=pose(z=-.047,chest=2,neck=-4,jaw=-5,tail=-7,yaw=-5),
        bow=pose(z=-.31,chest=-16,neck=-23,tail=9,yaw=5),
        down=pose(z=-.44,chest=-22,neck=-25,tail=5,yaw=7))
