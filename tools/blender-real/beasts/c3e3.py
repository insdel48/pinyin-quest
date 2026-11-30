"""Baxia: a basalt dragon-turtle carrying a weathered, blank stone stele."""
import math

import numpy as np

from mathutils import Vector

from common import cord, mesh_object, rounded, sphere
from form import spiral_relief
from kit import SHOULDER, armor, guardian_rig, leg_names, rotation, violet_eye
from materials import guardian_palette
from beasts.c3_cast import DARK_BRONZE, bake_cast, cloud_incisions, scale_incisions
from beasts.c3_metalwork import LOCK_METAL, crowned_mane, lock, lock_finish
from beasts.forms_ch3 import (SIDES, WAVES, animate_guardian, articulated_body,
                              blade, loft, mount)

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
    LOCK_METAL,
    ("Dark cast dragon face",(.233,.267,.235),.57,.54,"metal",0),
    ("Chased brow bronze",(.332,.353,.286),.49,.52,"metal",0),
    ("Dark dragon mouth",(.064,.049,.046),.78,.10,"metal",0),
    ("Antique ivory bronze",(.62,.46,.268),.46,.43,"metal",0),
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
        ("Head",(-.94,0,1.67),(-1.69,0,1.69),"Neck"),
        ("Jaw",(-.99,0,1.60),(-1.66,0,1.42),"Head"),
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
    mount(rig,"Shell","Domed carapace, scutes and flared margin",all_pieces,.235)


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


def dragon_head(rig,a):
    face="Dark cast dragon face"
    crest="Chased brow bronze"
    dark="Dark dragon mouth"
    gilt="Rubbed bronze lock"
    tusk="Antique ivory bronze"
    skull=loft("Long Baxia muzzle and vaulted brow",
        [(-1.734,0,1.658),(-1.676,0,1.708),(-1.533,0,1.711),
         (-1.355,0,1.750),(-1.164,0,1.807),(-.973,0,1.796),(-.721,0,1.735)],
        [(.117,.080),(.161,.111),(.171,.099),(.206,.137),(.245,.185),(.243,.186),(.126,.113)],
        a[face],sides=32,steps=4)
    mount(rig,"Head","Long sculpted bronze dragon head",[skull])
    jaws=[loft("Hinged long dragon jaw",
        [(-1.65,0,1.391),(-1.552,0,1.375),(-1.367,0,1.397),(-1.18,0,1.471),(-.96,0,1.563)],
        [(.096,.057),(.134,.073),(.164,.077),(.187,.093),(.144,.103)],
        a[face],sides=24,steps=4),
        sphere("Deep dark inside of the open jaw",(-1.34,0,1.478),(.325,.127,.038),a[dark],18,10)]
    upper=[]
    horns=[]
    for sign,side in SIDES:
        n=(0,sign,.24)
        upper.append(sphere("Rounded nasal boss",(-1.667,sign*.120,1.746),
                            (.110,.072,.056),a[crest],18,11))
        upper.append(sphere("Deep nostril",(-1.722,sign*.161,1.759),
                            (.046,.031,.023),a[dark],15,9))
        violet_eye(rig,a,(-1.282,sign*.226,1.852),sign,"Head",crest,dark,size=1.15)
        upper+=blade("Overhanging worked dragon eyebrow",
            [(-1.466,sign*.117,1.814),(-1.405,sign*.185,1.868),(-1.279,sign*.226,1.910),
             (-1.155,sign*.232,1.927),(-1.070,sign*.208,1.974)],
            [(.005,.010),(.026,.039),(.033,.051),(.028,.037),(.002,.003)],a,crest,gilt,n)
        upper+=blade("Reverse curl of the upper lip",
            [(-1.722,sign*.105,1.613),(-1.617,sign*.167,1.602),(-1.485,sign*.185,1.647),
             (-1.307,sign*.203,1.634),(-1.118,sign*.224,1.604),(-1.017,sign*.220,1.676)],
            [(.005,.009),(.022,.030),(.025,.034),(.026,.036),(.015,.024),(.002,.003)],a,face,crest,n)
        horns+=blade("Swept horn curling back across the mane",
            [(-1.137,sign*.145,1.931),(-1.079,sign*.186,2.073),(-.929,sign*.209,2.186),
             (-.751,sign*.226,2.257),(-.652,sign*.236,2.369),(-.657,sign*.235,2.452)],
             [(.063,.078),(.071,.071),(.054,.058),(.036,.043),(.021,.026),(.001,.002)],
             a,"Blackened horn",gilt,n)
        for i in range(5):
            x=-1.601+i*.101
            y=sign*(.125+i*.012)
            z=1.628+.013*i
            height=.115 if i in (0,3) else .072
            upper.append(loft("Curved visible upper dragon tooth",
                [(x,y,z),(x-.015,y*1.07,z-height*.49),(x+.023,y*1.03,z-height)],
                [(.024,.022),(.015,.014),(.0014,.0014)],a[tusk],normal=n,sides=8))
            if i<4:
                jaws.append(loft("Lower dragon tooth",
                    [(x+.040,y*.92,1.430+.020*i),(x+.038,y*.99,1.472+.020*i),
                     (x+.008,y,1.501+.020*i)],[(.019,.020),(.012,.013),(.001,.001)],
                    a[tusk],normal=n,sides=7))
        upper.append(lock("Low curling dragon whisker",
            [(-1.671,sign*.142,1.666),(-1.634,sign*.208,1.619),(-1.523,sign*.226,1.545),
             (-1.368,sign*.258,1.538),(-1.252,sign*.277,1.543),(-1.192,sign*.267,1.593),
             (-1.231,sign*.259,1.634)],.022,a,n))
        for i in range(3):
            x=-1.607+.115*i
            y=sign*(.077+.066*i)
            z=1.375+.045*i
            jaws.append(lock("Pendant returning dragon beard",
                [(x,y,z),(x+.010,y+sign*.042,z-.067),(x+.042,y+sign*.058,z-.126),
                 (x+.088,y+sign*.073,z-.192),(x+.146,y+sign*.081,z-.204),
                 (x+.188,y+sign*.087,z-.183),(x+.190,y+sign*.079,z-.156)],
                 .044-.007*i,a,n))
    mount(rig,"Head","Brow crests, long lips, teeth and whiskers",upper,.77)
    mount(rig,"Head","Twin backward curving dragon horns",horns,.92)
    mount(rig,"Jaw","Separate open dragon jaw and pendant beard",jaws,.70)
    crowned_mane(rig,a,(-.984,0,1.740),(.81,1.04,.94),
                 reach=.51,width=.062,rows=(10,7),ratio=.46)
    return skull


def baxia_atlas(label,base,orm,normal):
    lock_finish(label,base,orm,normal)
    if label==LOCK_METAL[0]:
        base[:]=base*np.array((.62,.73,.84))
        orm[:,:,1]=np.clip(orm[:,:,1]+.12,0,1)


def face_scales(x,y,z,nx,ny,nz):
    return scale_incisions(x,y,z,nx,ny,nz,pitch=.109,depth=.62)


def sculpt(rig):
    a=guardian_palette("Baxia","granite",size=1024,details=DETAILS,customize=baxia_atlas)
    body,neck=bodywork(rig,a)
    skull=dragon_head(rig,a)
    carapace(rig,a)
    stele(rig,a)
    castings=[(body,DARK_BRONZE,cloud_incisions),(neck,DARK_BRONZE,scale_incisions),
              (skull,((.181,.245,.208),(.442,.391,.293),(.075,.131,.103),.61,.51),face_scales)]
    return a,[obj for obj,_,_ in castings],lambda:bake_cast(a,"Baxia",castings)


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
