"""Baxia: a basalt dragon-turtle carrying a weathered, blank stone stele."""
import math

import numpy as np
from mathutils import Vector

from common import cord, mesh_object, rounded, sphere
from form import spiral_relief
from kit import SHOULDER, armor, guardian_rig, leg_names, rotation
from materials import FAMILIES, guardian_palette
from sculpt_bake import bake_sculpt
from beasts.forms_ch3 import (SIDES, WAVES, animal_head, animate_guardian, articulated_body,
                              blade, loft, mount, staggered_marks)

STUDIO_SIZE=2.56
CAMERAS=[("concept",(.04,0,1.23),-.68,.080,3.62),
         ("head",(-.88,0,1.70),-.70,.083,1.63)]
LEGS={
    "Front.L":((-.53,.328,.92),(-.60,.544,.48),(-.66,.616,.16),(-.82,.639,.086)),
    "Front.R":((-.70,-.302,.91),(-.84,-.484,.48),(-.94,-.525,.16),(-1.12,-.537,.086)),
    "Hind.L":((.74,.356,.86),(.79,.583,.48),(1.049,.614,.162),(.928,.630,.086)),
    "Hind.R":((.60,-.334,.86),(.59,-.539,.48),(.80,-.574,.16),(.68,-.584,.086)),
}
CHAINS=[(leg_names(label),points) for label,points in LEGS.items()]
HAZE=(("Shell",(.17,.23,1.69),(.20,.28,1.94),(.30,.22,2.13),.12),
      ("Chest",(-.76,.24,1.27),(-.81,.43,1.54),(-.68,.51,1.63),.09))
DETAILS=(
    ("Basalt",(.122,.140,.156),.83,.025,"granite",0),
    ("Basalt facets",(.191,.205,.213),.79,.025,"granite",0),
    ("Shell seam",(.070,.084,.092),.82,.02,"granite",0),
    ("Ancient stele",(.297,.312,.322),.84,.012,"granite",0),
    ("Weathered stele edges",(.261,.267,.262),.79,.04,"granite",0),
    ("Oxidized lock",(.35,.270,.176),.56,.61,"bronze",0),
    ("Rubbed bronze lock",(.57,.411,.258),.45,.69,"metal",0),
    ("Blackened horn",(.309,.270,.206),.63,.17,"granite",0),
)
FINISH=("Basalt facets","Shell seam","Rubbed bronze lock","Basalt")


def skeleton(root):
    bones=[
        ("Spine",(.68,0,.91),(-.04,0,.99),"Master"),
        ("Chest",(-.28,0,.94),(-.70,0,1.19),"Spine"),
        ("Neck",(-.73,0,1.08),(-.97,0,1.62),"Chest"),
        ("Head",(-.93,0,1.60),(-1.46,0,1.61),"Neck"),
        ("Jaw",(-1.00,0,1.50),(-1.53,0,1.40),"Head"),
        ("Shell",(.23,0,1.17),(.23,0,1.57),"Spine"),
        ("Tail",(.98,0,.78),(1.58,.04,1.08),"Spine"),
    ]
    return guardian_rig(root,"Baxia skeleton",bones,CHAINS)


def carapace(rig,a):
    def shell_pos(theta,u,lift=0):
        radius=math.sin(u*math.pi/2)
        return Vector((.188+1.046*math.cos(theta)*radius,.642*math.sin(theta)*radius,
                .90+.72*math.cos(u*math.pi/2)+.029*math.cos(4*theta)*radius+lift))
    def scute_rise(v,w):
        radius=math.hypot((v-.50)*2,(w-.50)*2)
        dome=math.sin(math.pi*v)*math.sin(math.pi*w)
        return .078*dome+.009*dome*math.cos(radius*math.tau*3)
    all_pieces=[]
    subdivisions=8
    for row,(low,high,count) in enumerate(((.03,.30,5),(.30,.62,8),(.62,.85,9),(.85,1.0,12))):
        for i in range(count):
            t=math.tau*(i+.5*(row%2))/count
            span=math.tau/count*.495
            points=[]
            for j in range(subdivisions):
                v=j/(subdivisions-1)
                u=low+(high-low)*v
                for k in range(subdivisions):
                    w=k/(subdivisions-1)
                    theta=t+span*(2*w-1)*(.94+.06*math.sin(math.pi*v))
                    ridge=scute_rise(v,w)
                    points.append(shell_pos(theta,u,ridge))
            faces=[(j*subdivisions+k,j*subdivisions+k+1,(j+1)*subdivisions+k+1,(j+1)*subdivisions+k)
                   for j in range(subdivisions-1) for k in range(subdivisions-1)]
            tex=[(idx%subdivisions/(subdivisions-1),idx//subdivisions/(subdivisions-1))
                 for face in faces for idx in face]
            all_pieces.append(mesh_object("Separately carved turtle scute",points,faces,
                              a["Basalt facets" if (i+row)%4==0 else "Basalt"],tex))
            for inset in (.19,.31):
                contour=[]
                for k in range(23):
                    phase=math.tau*k/22
                    v=.5+(.5-inset)*math.cos(phase)
                    w=.5+(.5-inset)*math.sin(phase)
                    theta=t+span*(2*w-1)*(.94+.06*math.sin(math.pi*v))
                    contour.append(shell_pos(theta,low+(high-low)*v,
                                   scute_rise(v,w)+.003))
                all_pieces.append(cord("Dark recessed scute growth mark",contour,
                                       .005,a["Shell seam"],5))
                all_pieces.append(cord("Abraded edge of scute growth ring",
                    [p+Vector((0,0,.009)) for p in contour],.0038,a["Basalt facets"],5))
    for u,r in ((.984,.030),(1,.020),(.839,.011),(.605,.010)):
        all_pieces.append(cord("Raised carapace margin",
            [shell_pos(k*math.tau/96,u,-.007 if u>.95 else -.008) for k in range(97)],
            r,a["Basalt facets"] if u>.95 else a["Shell seam"],8))
    all_pieces.append(loft("Deep seam bed under overlapping scutes",[(.18,0,.80),(.18,0,.91),(.18,0,1.17),
                       (.18,0,1.41),(.18,0,1.56)],[(.81,.53),(1.014,.626),(.93,.55),(.73,.42),(.33,.20)],
                       a["Shell seam"],normal=(1,0,0),sides=44))
    mount(rig,"Shell","Domed carapace, scutes and flared margin",all_pieces,.255)


def stele(rig,a):
    width=.358
    outline=[(-1,0),(-1,.76),(-.87,.83),(-.64,.85),(-.46,.96),(-.20,1.02),(.19,1.02),
             (.49,.97),(.64,.86),(.84,.83),(1,.75),(1,0)]
    points=[(x+s*.085,y,z) for s,frac in ((-1,1),(1,1)) for u,v in outline
            for x,y,z in [(.25,u*width*frac,1.52+v*.980)]]
    n=len(outline)
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    tex=[(.5+(points[i][1] if j<2 else points[i][0]-.25)/1.05,
          (points[i][2]-1.47)/1.09) for j,face in enumerate(faces) for i in face]
    pieces=[mesh_object("Blank stele slab",points,faces,a["Ancient stele"],tex)]
    for s in (-1,1):
        for inset,radius in ((.99,.028),(.90,.012)):
            line=[(.25+s*.091,u*width*inset,1.535+v*.965*inset) for u,v in outline]
            pieces.append(cord("Weathered stone archivolt",line,radius,a["Weathered stele edges"],8,2))
        for y in (-.23,0,.23):
            pieces.append(spiral_relief("Stone scroll above blank inscription",
                (.25+s*.101,y,2.31+.115*(1-abs(y)/.23)),((0,1,0),(0,0,1)),
                .088,.014,1.21,.012,a["Weathered stele edges"]))
        for idx,(y,z) in enumerate(((-.225,1.91),(.211,2.10),(.053,1.74))):
            pieces.append(cord("Chipped fracture in old stele",
                [(.25+s*.087,y,z),(.25+s*.088,y+.045,z+.021),
                 (.25+s*.089,y+.071,z+.087),(.25+s*.088,y+.123,z+.073)],
                .004+idx*.0007,a["Shell seam"],6))
    mount(rig,"Shell","Blank, arch-topped stele",pieces,.81)
    collar=[rounded("Base of removable stone collar",(.25,0,1.65),(.52,.93,.18),.046,a["Basalt facets"]),
            rounded("Stele raised stepped stone collar",(.25,0,1.752),(.43,.82,.072),.025,a["Basalt"])]
    for z,w,d in ((1.588,.444,.249),(1.711,.442,.247),(1.777,.390,.197)):
        collar.append(cord("Metal band around stepped stele collar",[
            (.25+x*d,y*w,z) for x,y in ((-1,-.87),(-.75,-1),(.75,-1),(1,-.87),(1,.87),
                     (.75,1),(-.75,1),(-1,.87),(-1,-.87))],.013,a["Oxidized lock"],8))
    for side,_ in SIDES:
        for x in (.015,.476):
            collar.append(loft("Lock strap holding the stone plinth",
                  [(x,side*.449,1.582),(x,side*.467,1.65),(x,side*.445,1.737)],
                  [(.026,.037),(.038,.036),(.021,.029)],a["Rubbed bronze lock"],normal=(0,1,0),sides=9))
            collar.append(sphere("Hammered locking stud",(x,side*.491,1.668),(.021,.014,.023),
                                 a["Oxidized lock"],12,8))
    armor(rig,a,1,"Shell",(-.035,0,1.650),(0,-.415,0),(0,0,.103),SHOULDER,.034,
          [WAVES[0],WAVES[1]],collar,finish=FINISH,detail=.67,depth_scale=.65)


def bodywork(rig,a):
    trunk=loft("Low turtle belly and pillar attachments",
        [(-.97,0,.91),(-.73,0,.845),(-.42,0,.80),(.02,0,.75),(.49,0,.74),
         (.81,0,.76),(1.00,0,.83),(1.22,0,.87)],
        [(.193,.225),(.425,.313),(.52,.316),(.54,.295),(.55,.290),
         (.448,.297),(.306,.20),(.061,.072)],a["Basalt"],sides=30)
    body=articulated_body(rig,a,LEGS,trunk,"Basalt","Blackened horn",build="turtle")
    neck=loft("Forward-curved armoured turtle throat",
        [(-.63,0,.93),(-.76,0,1.11),(-.91,0,1.34),(-.99,0,1.55),(-.92,0,1.70)],
        [(.300,.25),(.274,.24),(.244,.205),(.207,.166),(.141,.14)],a["Basalt"],sides=26)
    mount(rig,"Neck","Curved basalt neck", [neck])
    for i in range(5):
        z=1.00+i*.107
        x=-.963-i*.049
        mount(rig,"Neck","Inlaid crescent throat scute",blade("Imbricate stone underside",
            [(x+.126,-.186,z+.041),(x-.009,-.166,z+.028),(x-.055,0,z-.022),
             (x-.009,.166,z+.028),(x+.126,.186,z+.041)],
            [(.001,.004),(.025,.045),(.034,.055),(.025,.045),(.001,.004)],
            a,"Basalt facets","Shell seam",(-1,0,0)))
    tail=[loft("Uplifted tapering basalt tail",[(.98,0,.86),(1.20,.055,.80),(1.44,.082,.91),
        (1.65,.079,1.08),(1.72,.082,1.34),(1.65,.09,1.56)],
        [(.224,.199),(.171,.159),(.118,.137),(.102,.103),(.073,.077),(.005,.006)],a["Basalt"])]
    for i in range(5):
        x=1.35+i*.060
        z=1.03+i*.088
        tail+=blade("Curled rock tail crest",[(x,.064,z),(x+.143,.04,z+.066),
            (x+.142,.035,z+.183),(x+.064,.014,z+.230),(x+.024,.009,z+.182)],
            [(.010,.028),(.043,.055),(.033,.061),(.020,.035),(.001,.001)],
            a,"Basalt facets","Weathered stele edges",(0,-1,.06))
    mount(rig,"Tail","Sculpted basalt tail finial",tail,.86)
    for i,(s,side) in enumerate(SIDES,2):
        x=-.58 if s>0 else -.77
        locks=[rounded("Forged hinged shoulder clasp",(x-.023,s*.518,1.146),(.137,.093,.102),
                       .024,a["Rubbed bronze lock"])]
        armor(rig,a,i,"Front."+side,(x-.078,s*.505,.971),(-s*.297,-.124,.015),(-.075,s*-.09,.257),
              SHOULDER,.059,WAVES,locks,finish=FINISH,detail=.77,depth_scale=.65)
    for label,points in LEGS.items():
        side=1 if label.endswith(".L") else -1
        _,knee,ankle,_=map(Vector,points)
        for t in (.17,.54,.79):
            cx,cy,cz=knee.lerp(ankle,t)
            parts=[]
            for band in range(2):
                path=[]
                for i in range(20):
                    frac=i/19
                    r=(.111-band*.019)*(.97-.82*frac)
                    angle=math.tau*1.11*frac-.61
                    x=cx+r*math.cos(angle)
                    z=cz+r*math.sin(angle)*.69
                    hit,p,n,_=body.ray_cast((x,side*1.4,z),(0,-side,0),distance=1.4)
                    if hit and p.y*side>abs(cy)-.16:
                        path.append(p+n*.007)
                if len(path)>8:
                    parts.append(cord("Basalt chisel wave",path,.008,a["Shell seam"],5))
                    parts.append(cord("Raised worn lip of carved wave",[
                        point+Vector((0,side*.004,.008)) for point in path],
                        .005,a["Basalt facets"],5))
            if parts:
                mount(rig,leg_names(label)[1],"Eroded carved pillar folds",parts,.30)
    return body,neck


def stone_grooves(x,y,z,nx,ny,nz):
    grooves,raised=staggered_marks(x,y,z,nx,ny,nz,pitch=.225,step=.145)
    phase=np.sin(15*x+6*z+2*np.sin(7*y))
    cracks=np.clip(1-np.abs(phase+.15*np.sin(24*z))*8,0,1)
    mask=np.clip((np.cos(9*z+11*y)-.50)*4,0,1)
    return grooves*.91+cracks*mask*.47,raised*1.17


def bake_basalt(a,body,neck,head):
    FAMILIES["baxia basalt"]=((.114,.131,.147),(.385,.376,.337),(.040,.054,.068),.82,.025)
    try:
        bake_sculpt(a,"Basalt with mineral fissures",
            [(body,"baxia basalt",stone_grooves),(neck,"baxia basalt",stone_grooves),
             (head,"baxia basalt",None)],tile=644)
    finally:
        del FAMILIES["baxia basalt"]


def sculpt(rig):
    a=guardian_palette("Baxia","granite",size=1024,details=DETAILS)
    body,neck=bodywork(rig,a)
    head=animal_head(rig,a,(-.967,0,1.718),(.83,1.05,.93),"turtle","Basalt",
                     "Basalt facets","Blackened horn","Basalt facets",ruff=1.07)
    carapace(rig,a)
    stele(rig,a)
    return a,[body,neck,head],lambda:bake_basalt(a,body,neck,head)


def animate(rig):
    def pose(*,z=0,neck=0,chest=0,tail=0,jaw=0,shell=0,yaw=0,feet=None):
        return {"Master":rotation((0,1,0),0,(0,0,z)),"Chest":rotation((0,1,0),chest),
                "Neck":rotation((0,1,0),neck),"Tail":rotation((0,0,1),tail),
                "Head":rotation((0,0,1),yaw),"Jaw":rotation((0,1,0),jaw),
                "Shell":rotation((0,1,0),shell)},feet or {}
    raised={label:(0,0,.14) for label in LEGS}
    animate_guardian(rig,pose,CHAINS,breath=pose(z=-.016,neck=3,tail=4),
        gather=pose(z=-.112,chest=-4,neck=-2,tail=-9),
        roar=pose(z=-.032,chest=5,neck=20,jaw=-27,tail=11),
        launch=pose(z=.065,chest=6,neck=7,shell=3,feet=raised),
        strike=pose(z=-.14,chest=-9,neck=-5,shell=-4,jaw=-13),
        recoil=pose(z=-.080,neck=-5,tail=6,jaw=-9,yaw=-6),
        bow=pose(z=-.27,chest=-15,neck=-21,tail=6,shell=-3),
        down=pose(z=-.36,chest=-17,neck=-26,tail=4,shell=-4))
