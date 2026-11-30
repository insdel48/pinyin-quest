"""Chaofeng: a lean, sighthound-like bronze guardian with a storm-wave ruff."""
import math

import numpy as np
from mathutils import Vector

from common import skin, smooth_path
from kit import armor, guardian_rig, joint_chain, leg_names, rotation, transition
from materials import guardian_palette
from beasts.c3_cast import bake_cast, cloud_incisions
from beasts.c3_metalwork import LOCK_METAL, crowned_mane, lock, lock_finish, remove_stock_ruff
from beasts.forms_ch3 import (LEAF, SIDES, WAVES, animal_head, animate_guardian,
                              articulated_body, bend_weights, loft, mount)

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
    LOCK_METAL,
    ("Sea green dark cast",(.182,.278,.249),.63,.56,"bronze",0),
    ("Wave copper",(.33,.232,.155),.49,.68,"bronze",0),
    ("Hammered brass",(.507,.346,.190),.44,.65,"metal",0),
    ("Copper engraving",(.277,.158,.093),.61,.57,"metal",0),
    ("Cloud relief bronze",(.393,.338,.232),.54,.63,"bronze",0),
    ("Blue-green wire",(.264,.408,.363),.51,.60,"bronze",0),
)
FINISH=("Wave copper","Copper engraving","Hammered brass","Horn and talons")
BODY_BRONZE=((.219,.262,.229),(.490,.419,.277),(.062,.168,.130),.62,.57)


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
    for sign,side in SIDES:
        strands=[]
        for tier,count in enumerate((9,7)):
            for i in range(count):
                t=i/(count-1)
                phase=i*2.63+tier*1.77
                x=-.816+.082*t+.119*tier
                y=sign*(.153+.090*t+.047*tier)
                z=2.013-.712*t+.058*tier
                reach=.42+.14*math.sin(t*math.pi)+.076*tier+.052*math.cos(phase)
                roll=(.115+.072*math.sin(phase)**2)*(-1 if (i+2*tier)%5 in (1,4) else 1)
                points=[(x,y,z),(x+.22*reach,y+sign*.08,z+.06),
                        (x+.43*reach,y+sign*.153,z-.031),
                        (x+.76*reach,y+sign*.168,z-.088+.029*math.cos(phase)),
                        (x+reach,y+sign*.141,z-.084+roll*.50),
                        (x+reach*1.067,y+sign*.104,z-.054+roll*.99),
                        (x+reach*.824,y+sign*.090,z-.032+roll*1.269)]
                strands.append(lock("Rolled neck mantle lock",points,
                    .071+.012*math.cos(phase),a,(0,sign,.16)))
        mount(rig,"Neck","Layered cast bronze neck mantle "+side,strands,.45)
    tail=loft("Tapered wolf tail",TAIL,[(.13,.14),(.120,.126),(.10,.10),(.088,.095),
        (.061,.077),(.009,.015)],a["Wave copper"],sides=22)
    skin(tail,rig,bend_weights(TAIL,TAIL_NAMES))
    strands=[]
    for tier,count in enumerate((7,6)):
        for i in range(count):
            phase=i*2.41+tier*.97
            x=1.068+.14*(i/(count-1))-.074*tier
            y=.054+.136*math.sin(phase)
            z=1.365+.127*math.cos(phase)
            reach=.58+.090*tier+.13*math.cos(phase+.63)
            rise=(.177+.105*math.sin(phase)**2)*(-1 if (i+tier)%5 in (0,3) else 1)
            points=[(x,y,z),(x+.19*reach,y+.025,z+.046),
                    (x+.43*reach,y+.061,z-.013),(x+.68*reach,y+.083,z-.101),
                    (x+.91*reach,y+.081,z-.073+rise*.47),
                    (x+reach,y+.057,z-.056+rise*.91),
                    (x+.797*reach,y+.024,z-.023+rise*1.23)]
            strands.append(lock("Tapered S curl following the tail brush",points,.070+.012*math.cos(phase),
                                a,(0,-1,.24)))
    mount(rig,TAIL_NAMES[2],"Overlapping bronze tail flame locks",strands,.55)


def plating(rig,a,body):
    armor(rig,a,1,"Chest",(-.921,0,1.304),(0,-.335,0),(.124,0,.350),LEAF,.134,
          WAVES,finish=FINISH,detail=1.02,depth_scale=.91)
    for i,(s,side) in enumerate(SIDES,2):
        joint="FrontShin."+side
        hip,knee,ankle,_=map(Vector,LEGS["Front."+side])
        position=knee.lerp(ankle,.22)+Vector((-.085,s*.036,.018))
        armor(rig,a,i,joint,position,(-s*.127,-.096,s*.028),(.052,0,.325),LEAF,.064,
              WAVES,finish=FINISH,detail=.77,depth_scale=.73)
        for x,z,radius,joint in ((-.52,1.38,.227,"Chest"),(.01,1.48,.211,"Spine"),
                                 (.56,1.38,.249,"Spine"),(-.55,.96,.116,"Front."+side),
                                 (.68,.93,.132,"Hind."+side)):
            cloud_relief(rig,a,body,s,joint,x,z,radius)
        for layout in ("Front","Hind"):
            _,knee,ankle,_=map(Vector,LEGS[layout+"."+side])
            x,_,z=knee.lerp(ankle,.43)
            cloud_relief(rig,a,body,s,layout+"Shin."+side,x,z,.074 if layout=="Front" else .087)



def cloud_relief(rig,a,body,sign,joint,x,z,size):
    paths=[
        [(-1.08,-.49),(-.84,-.18),(-.50,-.13),(-.38,.04),(-.61,.34),(-.49,.64),
         (-.15,.77),(.12,.61),(.13,.32),(-.07,.23),(-.25,.35),(-.13,.49)],
        [(-.35,.01),(.04,.01),(.29,.17),(.41,.46),(.66,.57),(.92,.37),(.94,.12),
         (.72,-.031),(.54,.10),(.62,.26)],
        [(-.97,-.51),(-.65,-.47),(-.42,-.35),(-.17,-.35),(.064,-.49),
         (.42,-.51),(.77,-.38),(.98,-.17)],
    ]
    pieces=[]
    for line in paths:
        projected=[]
        trace=smooth_path([((u,0,v),1,1) for u,v in line],2)
        for (u,_,v),_,_ in trace:
            hit,p,n,_=body.ray_cast((x+u*size,sign*1.4,z+v*size),
                                     (0,-sign,0),distance=1.4)
            if hit and abs(n.y)>.26:
                projected.append((p,n))
        if len(projected)<.82*len(trace):
            continue
        widths=[.28+.72*max(0,math.sin(math.pi*i/(len(projected)-1)))**.48 for i in range(len(projected))]
        pieces.append(loft("Recessed broad cloud border",[p+n*.006 for p,n in projected],
                          [(size*.042*w,size*.121*w) for w in widths],
                          a["Blue-green wire"],sides=7,steps=1))
        pieces.append(loft("Broad worn cloud relief crest",[p+n*.019 for p,n in projected],
                          [(size*.050*w,size*.094*w) for w in widths],
                          a["Cloud relief bronze"],sides=8,steps=1))
    if pieces:
        mount(rig,joint,"Raised double-cloud scroll on the cast bronze",pieces,.474)


def chased_clouds(x,y,z,nx,ny,nz):
    pitch=.307
    groove,rim=cloud_incisions(x,y,z,nx,ny,nz,pitch=pitch)
    # The tight leg clouds follow the oblique cast tendons instead of cutting across them.
    fine_groove,fine_rim=cloud_incisions(x+.095*z,y,z,nx,ny,nz,pitch=.191)
    leg=np.clip((1.14-z)*3.0,0,1)
    return groove*(1-leg)+fine_groove*leg,rim*(1-leg)+fine_rim*leg


def sculpt(rig):
    a=guardian_palette("Chaofeng","bronze",size=1024,details=DETAILS,customize=lock_finish)
    body,neck=casting(rig,a)
    head=animal_head(rig,a,(-.766,0,1.879),(.91,.82,.76),"wolf","Sea green dark cast",
                     "Hammered brass","Horn and talons","Wave copper",ruff=1.13)
    remove_stock_ruff(rig)
    crowned_mane(rig,a,(-.766,0,1.879),(.91,.86,.80),
                 reach=.51,width=.079,rows=(10,7),ratio=.47)
    ruff_and_tail(rig,a)
    plating(rig,a,body)
    castings=[(body,BODY_BRONZE,chased_clouds),(neck,BODY_BRONZE,chased_clouds),
              (head,BODY_BRONZE,None)]
    return a,[obj for obj,_,_ in castings],lambda:bake_cast(a,"Chaofeng",castings)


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
