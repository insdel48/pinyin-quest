"""Tianlu, a snow-leopard and deer silhouette carved from granite and green jade."""
import math
import random

import numpy as np
from mathutils import Vector

from common import bone_parent, cord, merge, simplify, skin, smooth_path, sphere, surface, sweep
from kit import (SHOULDER, animate_clips, armor, cast_union, guardian_rig,
                 leg_names, profile, rotation, transition)
from form import (cloven_hoof, curl_tip, feather_row, feline_skull, fluted_ribbon, jointed_limb,
                  lock_bundle, spiral_relief)
from materials import guardian_palette
from sculpt_bake import bake_sculpt

LEGS = {
    "Front.L": ((-.66,.326,1.36),(-.486,.326,.73),(-.66,.326,.164),(-.86,.326,.065)),
    "Front.R": ((-.74,-.326,1.36),(-.575,-.326,.73),(-.74,-.326,.164),(-.94,-.326,.065)),
    "Hind.L": ((.76,.296,1.34),(.50,.296,.80),(.92,.296,.188),(.84,.296,.065)),
    "Hind.R": ((.82,-.296,1.34),(.53,-.296,.80),(1.028,-.296,.188),(.948,-.296,.065)),
}
CHAINS = [(leg_names(label), points) for label,points in LEGS.items()]
SCALE = (.84,1,1)
STUDIO_SIZE = 2.53
CAMERAS = [
    ("three-quarter",(.18,0,1.25),-.57,.07,3.37),
    ("side",(.13,0,1.25),0,.033,4.04),
    ("head",(-1.02,0,2.00),-.66,.041,1.39),
    ("concept",(.20,0,1.275),-.553,.036,3.12),
]
HAZE = (
    ("Chest",(-.97,.25,1.27),(-.82,.33,1.47),(-.62,.41,1.64),.103),
    ("Spine",(.19,.23,1.68),(.43,.35,1.81),(.68,.37,1.97),.091),
)
ARMOR=("Celadon jade","Jade seam","Gold leaf on jade","Jade inlay")
DETAILS = (
    ("Gold leaf on jade",(.55,.37,.16),.42,.76,"metal",0),
    ("Weathered limestone lip",(.47,.43,.40),.74,.03,"granite",0),
    ("Stone ear hollow",(.223,.200,.190),.82,.015,"granite",0),
)
CHEST_OUTLINE = [(-.98,.38),(-.89,.78),(-.64,.97),(-.43,.75),(0,.60),(.43,.75),
                 (.64,.97),(.89,.78),(.98,.38),(.86,-.24),(.52,-.50),(0,-1),
                 (-.52,-.50),(-.86,-.24)]


def skeleton(root):
    bones=[
        ("Spine",(.46,0,1.38),(-.26,0,1.49),"Master"),
        ("Chest",(-.51,0,1.42),(-.90,0,1.62),"Spine"),
        ("Neck",(-.83,0,1.59),(-1.09,0,1.85),"Chest"),
        ("Head",(-1.04,0,1.82),(-1.54,0,1.80),"Neck"),
        ("Jaw",(-1.09,0,1.76),(-1.54,0,1.67),"Head"),
        ("Tail.01",(.96,0,1.38),(1.36,.05,1.39),"Spine"),
        ("Tail.02",(1.36,.05,1.39),(1.69,.12,1.62),"Tail.01"),
        ("Tail.03",(1.69,.12,1.62),(1.86,.20,1.95),"Tail.02"),
    ]
    for sign,side in ((1,"L"),(-1,"R")):
        bones += [(f"Wing.{side}",(-.46,sign*.34,1.50),(.01,sign*.55,1.62),"Chest"),
                  (f"Ear.{side}",(-.96,sign*.18,1.97),(-.83,sign*.29,2.12),"Head")]
    return guardian_rig(root,"Tianlu Skeleton",bones,CHAINS)


def mineral_marks(x,y,z,nx,ny,nz, *, small=False):
    """Sharp, broken rosettes etched into the stone in sculpt space."""
    spacing = .128 if small else .118+.058*np.clip((z-.56)*2.3,0,1)
    u, v = (x+.017*np.sin(z*21))/spacing, z/(spacing*1.13)
    row = np.floor(v)
    u += .48*(row%2)
    column = np.floor(u)
    seed = column*31.7+row*17.1
    dx = u-column-.5-.12*np.sin(seed)
    dz = v-row-.5-.10*np.cos(seed*1.31)
    angle = np.arctan2(dz,dx)
    distance = np.hypot(dx,.95*dz)
    radius = .25 + .042*np.cos(seed)+.042*np.sin(3*angle+seed)
    mask = np.clip((.077-abs(distance-radius))*40,0,1)
    missing = np.clip((.39+np.cos(3*angle+seed*.58))*5.7,0,1)
    core = np.clip((.145-distance)*55,0,1)
    etched = np.maximum(mask*(.23+.77*missing),np.where(np.cos(seed)>.57,core*.66,0))
    flank = np.clip((abs(ny)-.10)*3.9,0,1)
    if small:
        flank *= np.clip((x+1.53)*6,0,1)*np.clip((1.999-z)*12,0,1)
    else:
        flank *= np.clip((z-.12)*2.4,0,1)*np.clip((x+1.02)*5,0,1)
    return etched*flank*.88, np.clip((.035-abs(distance-radius-.095))*25,0,1)*flank*.26


def face_marks(x,y,z,nx,ny,nz):
    return mineral_marks(x,y,z,nx,ny,nz,small=True)


def body_weights(v):
    x,y,z=v
    chest=1-transition(-.80,.22,x)
    neck=transition(1.49,1.86,z)*(1-transition(-1.06,-.61,x))
    trunk={"Spine":(1-chest)*(1-neck),"Chest":chest*(1-neck),"Neck":neck}
    label=("Front." if x < .05 else "Hind.")+("L" if y>0 else "R")
    thigh,shin,_=leg_names(label)
    limb=1-transition(.93,1.44,z)
    lower=1-transition(.44,.87,z)
    return {bone:weight*(1-limb) for bone,weight in trunk.items()} | {
        thigh:limb*(1-lower),shin:limb*lower}


def body(rig,a):
    stone=a["Granite"]
    trunk=profile([(-1.04,0,1.35),(-.86,0,1.37),(-.64,0,1.387),(-.39,0,1.47),
                   (-.10,0,1.535),(.19,0,1.545),(.48,0,1.49),(.72,0,1.435),
                   (.94,0,1.40),(1.13,0,1.38)],
                  [(.155,.178),(.438,.365),(.486,.412),(.38,.354),(.245,.273),
                   (.209,.229),(.287,.310),(.367,.349),(.292,.291),(.078,.089)])
    neck=profile([(-.74,0,1.21),(-.86,0,1.526),(-.969,0,1.764),(-1.07,0,1.944)],
                 [(.226,.237),(.288,.273),(.261,.211),(.148,.151)])
    parts=[sweep("Deep ribcage and wasp waist",smooth_path(trunk,4),stone,36,normal=(0,0,1)),
           sweep("Stone neck core",smooth_path(neck,4),stone,29,normal=(0,1,0))]
    for label,points in LEGS.items():
        hip,knee,ankle,hoof=map(Vector,points)
        front=label.startswith("Front")
        inward=Vector((.005,-math.copysign(.103,hip.y),.16))
        sections=[
            (0,0,.128,.142), (0,.24,.157 if front else .196,.170 if front else .237),
            (0,.52,.121 if front else .143,.163 if front else .195),
            (0,.73,.075,.099), (0,.94,.063,.081), (1,.05,.062,.090),
            (1,.24,.048,.065), (1,.50,.035,.047), (1,.72,.038,.049),
            (1,.91,.044,.055), (1,1,.055,.059), (2,.28,.043,.048),
        ]
        above_hip=hip+inward
        thigh=(above_hip,knee,ankle,hoof)
        parts.append(jointed_limb("Tendon and knuckle relief",thigh,sections,stone))
        if front:
            center=hip.lerp(knee,.32)
            parts.append(sphere("Triceps on shoulder",center,(.136,.125,.232),
                                stone,20,13,rotation=(0,-.30,0)))
        else:
            center=hip.lerp(knee,.26)
            parts.append(sphere("Rounded haunch",center,(.204,.149,.244),
                                stone,23,13,rotation=(0,.27,0)))
        hooves=cloven_hoof(hoof,a["Stone ear hollow"],width=.153,length=.227,height=.145)
        bone_parent(merge("Open split hoof "+label,hooves),rig,leg_names(label)[2])
    casting=cast_union("Continuous anatomically carved granite body",parts,stone,.0145,11500)
    return skin(casting,rig,body_weights)


def head(rig,a):
    stone=a["Granite"]
    parts=feline_skull((-1.18,0,1.94),(1.02,1.12,1.0),stone)
    head=cast_union("Round snow leopard cranium and cheekbones",parts,stone,.009,5000)
    bone_parent(head,rig,"Head")
    nose_profile=[(-1.584,.053,.019),(-1.580,.090,.037),(-1.556,.108,.046),(-1.520,.082,.047)]
    nose=surface("Broad triangular feline nose",[
        [(x,w*math.cos(t)*(1+.36*math.sin(t)),1.852+h*math.sin(t))
         for t in [math.tau*j/22 for j in range(22)]] for x,w,h in nose_profile],a["Stone ear hollow"])
    bone_parent(nose,rig,"Head")
    lower=profile([(-1.545,0,1.765),(-1.464,0,1.735),(-1.31,0,1.720),(-1.15,0,1.77)],
                  [(.036,.092),(.063,.152),(.074,.174),(.077,.141)])
    jaw=[sweep("Deep crescent lower jaw",smooth_path(lower,4),stone,23,normal=(0,0,1)),
         sphere("Recess of the mouth",(-1.409,0,1.779),(.151,.137,.020),a["Mouth interior"],19,10)]
    for sign in (-1,1):
        fang=profile([(-1.464,sign*.117,1.755),(-1.490,sign*.145,1.712),(-1.490,sign*.147,1.661),
                      (-1.468,sign*.139,1.620)],[(.032,.035),(.027,.028),(.016,.016),(.001,.001)])
        bone_parent(sweep("Paired exposed stone canines",smooth_path(fang,3),a["Ivory granite"],
                          11,normal=(0,1,0)),rig,"Head")
        for i in range(3):
            point=(-1.442+.056*i,sign*(.158+.024*i),1.836+.017*(i%2))
            bone_parent(sphere("Whisker pit",point,(.012,.005,.008),a["Stone ear hollow"],8,6),rig,"Head")
        socket=sphere("Recess under the feline brow",(-1.392,sign*.210,1.978),(.060,.039,.028),
                       a["Stone ear hollow"],18,10,rotation=(0,-.31,sign*.40))
        eye=sphere("Violet eye inside socket",(-1.402,sign*.238,1.981),(.035,.017,.013),a["glow"],17,10,
                   rotation=(0,-.23,sign*.42))
        brow=fluted_ribbon("Tapered upper orbital ridge",profile([
            (-1.457,sign*.111,1.991),(-1.422,sign*.192,1.999),
            (-1.379,sign*.241,2.006),(-1.337,sign*.267,2.021),(-1.280,sign*.272,2.010)],
            [(.003,.008),(.014,.017),(.021,.024),(.016,.019),(.002,.005)]),
            a["Ivory granite"],normal=(0,sign,.28),sides=10)
        lid=fluted_ribbon("Tapered lower feline lid",profile([
            (-1.450,sign*.142,1.975),(-1.422,sign*.196,1.960),
            (-1.385,sign*.234,1.964),(-1.361,sign*.250,1.986)],
            [(.003,.006),(.009,.011),(.006,.011),(.002,.003)]),
            a["Weathered limestone lip"],normal=(0,sign,.18),sides=8)
        bone_parent(merge("Violet eye socket and brow",[socket,eye,brow,lid]),rig,"Head")
        side="L" if sign==1 else "R"
        ear_points=[(-1.104,sign*.188,2.052),(-1.093,sign*.273,2.141),
                    (-1.028,sign*.346,2.253),(-.968,sign*.361,2.289)]
        ears=lock_bundle("Upright rounded ear",profile(ear_points,
                  [(.027,.076),(.044,.095),(.027,.064),(.003,.006)]),[stone],normal=(-.71,sign*.42,.1))
        inner=[(x-.028, y+sign*.019,z-.016) for x,y,z in ear_points[:-1]]
        ears+=lock_bundle("Recessed ear concha",profile(inner,[(.009,.028),(.018,.060),(.004,.024)]),
                          [a["Stone ear hollow"]],normal=(-.71,sign*.42,.1))
        bone_parent(merge("Upright carved ear "+side,ears),rig,"Ear."+side)
    bone_parent(merge("Carved jaw and mouth",jaw),rig,"Jaw")
    horn=profile([(-1.357,0,2.047),(-1.390,0,2.166),(-1.413,0,2.274),
                  (-1.412,0,2.368),(-1.370,0,2.462),(-1.295,0,2.535)],
                 [(.104,.091),(.091,.079),(.071,.060),(.049,.046),(.026,.024),(.002,.001)])
    path=smooth_path(horn,5)
    material=a["Old gilding"]
    parts=[sweep("Single hooked horn",path,material,22,normal=(0,1,0),
                 ripple=lambda i,t:.088*math.cos(5*t+i*.34))]
    for i in range(3,len(path)-2,3):
        center,w,d=path[i]
        tangent=(Vector(path[i+1][0])-Vector(path[i-1][0])).normalized()
        normal=tangent.cross(Vector((0,1,0)))
        points=[Vector(center)+Vector((0,1,0))*w*math.cos(t)+normal*d*math.sin(t)+tangent*.008*math.sin(t)
                for t in (math.tau*j/20 for j in range(21))]
        parts.append(cord("Hammered collar on horn",points,.007,a["Gold leaf on jade"],6))
    bone_parent(simplify(merge("Ridged antler of burnished stone",parts),.65),rig,"Head")
    return head


def neck_relief(rig,a):
    rng=random.Random(301)
    for sign in (-1,1):
        locks=[]
        for tier,count in enumerate((8,9,8)):
            for i in range(count):
                t=i/(count-1)
                root=(-1.21+.096*t+.10*tier, sign*(.11+.014*tier+.059*math.sin(t*math.pi)),
                      2.203-.775*t+.022*tier)
                reach=.27+.20*math.sin(t*math.pi)+.072*tier+rng.uniform(-.065,.077)
                roll=.035+rng.random()*.041
                turn=(1 if (i+tier)%5 not in (1,2) else -1)
                x,y,z=root
                coords=[
                    root, (x+.13, y+sign*.108,z+.06*turn),
                    (x+reach*.48,y+sign*(.167+.031*tier),z+.063*turn-.083*t),
                    (x+reach*.82,y+sign*(.180+.029*tier),z-.067+.042*math.cos(i*3+tier)),
                    (x+reach,y+sign*(.174+.030*tier),z-.059+.042*math.cos(i*3+tier)),
                ]
                width=.048+.018*rng.random()
                controls=profile(coords,[(.006,.009),(.023,width*.78),(.032,width),
                                         (.022,width*.68),(.016,width*.57)])
                locks+=lock_bundle("Separate flowing stone strands",
                    curl_tip(controls,(0,-sign*.31,turn),radius=roll,degrees=155+(i*7)%32,steps=6),
                    [a["Granite"],a["Ivory granite"]],normal=(0,sign,.15),subdivisions=2)
        bone_parent(simplify(merge("Overlapping sculpted ruff",locks),.39),rig,"Neck")
        cheek=[]
        for i in range(5):
            t=i/4
            p=(-1.43+.082*t,sign*(.179+.032*t),1.878-.112*t)
            x,y,z=p
            cheek+=lock_bundle("Layered cat cheek whisk",profile([p,(x+.109,y+sign*.096,z-.033),
                 (x+.203,y+sign*.130,z-.044), (x+.292-t*.073,y+sign*.129,z-.026),
                 (x+.307-t*.076,y+sign*.122,z+.043)],
                 [(.003,.007),(.023,.045),(.026,.051),(.018,.028),(.001,.001)]),
                 [a["Ivory granite"],a["Granite"]],normal=(0,sign,.2),subdivisions=2)
        bone_parent(simplify(merge("Carved snow leopard cheek ruff",cheek),.66),rig,"Head")


def wing_geometry(rig,a):
    for sign,side in ((1,"L"),(-1,"R")):
        pieces=[]
        high=.29 if sign==1 else -.065
        for row,count in enumerate((9,9,8)):
            roots=[]
            tips=[]
            for i in range(count):
                t=i/(count-1)
                roots.append((-.47+.46*t+row*.023,sign*(.405+.079*row+.013*t),
                              1.54+.21*t+high*t*.64-.073*row))
                extension=.19*t if sign==1 else 0
                tips.append((-.102+.61*t+row*.042+extension,sign*(.50+.066*row-.047*t),
                             1.36+.63*t+high*t-.065*row+.015*math.cos(i*2.24)))
            pieces += feather_row("Individual granite flight feathers",roots,tips,
                    lambda i: a["Ivory granite" if (i+row)%3 else "Granite"],
                    normal=(0,sign,.19),half_width=.055-.008*row,camber=.045,bend=(.024,0,-.047))
        shoulder=sphere("Stone wing volute boss",(-.409,sign*.474,1.544),(.166,.122,.159),
                         a["Granite"],21,12,rotation=(0,-.24,0))
        pieces.append(shoulder)
        axes=((sign,0,0),(0,0,1))
        pieces.append(spiral_relief("Carved scroll at wing shoulder",(-.420,sign*.592,1.533),
                      axes,.140,.015,1.38,.015,a["Ivory granite"]))
        pieces.append(spiral_relief("Dark engraved return below spiral",(-.420,sign*.587,1.533),
                      axes,.161,.020,1.38,.011,a["Weathered limestone lip"]))
        bone_parent(simplify(merge("Folded wings of separate carved feathers",pieces),.52),rig,"Wing."+side)


def tail(rig,a):
    body=[(.943,0,1.425),(1.19,.014,1.337),(1.40,.045,1.327),(1.62,.081,1.40),
          (1.81,.132,1.55),(1.90,.181,1.76),(1.856,.214,1.96)]
    shaft=sweep("Rising stone tail swept from the rump",smooth_path(profile(body,
          [(.147,.153),(.131,.137),(.094,.100),(.077,.084),(.066,.073),(.049,.055),(.021,.024)]),4),
          a["Granite"],22,normal=(0,1,0))
    def weights(v):
        top=transition(1.51,1.81,v.z)
        middle=transition(1.16,1.64,v.x)
        return {"Tail.01":(1-middle)*(1-top),"Tail.02":middle*(1-top),"Tail.03":top}
    skin(shaft,rig,weights)
    curls=[]
    for index in range(12):
        ring=index%6/6*math.tau
        tier=index//6
        offset=.12*math.sin(ring)
        x=1.82+offset*.58
        y=.18+.133*math.cos(ring)
        z=1.69+tier*.14
        arc=.228+.087*math.sin(ring+.6)+.051*tier
        reach=.159+.115*math.cos(ring+.24)+.061*tier
        path=[(x,y,z),(x+reach*.49,y+.046,z+.100),
              (x+reach*.81,y+.082,z+arc*.60),(x+reach*.70,y+.115,z+arc*.84)]
        controls=profile(path,[(.004,.009),(.021,.041),(.026,.058),(.021,.045)])
        curls+=lock_bundle("Long curling strands in tail tuft",
                curl_tip(controls,(-1,-.15,.10),radius=.091+.044*tier+.023*math.sin(ring),
                         degrees=142+18*math.cos(ring),steps=7),
                [a["Granite"],a["Ivory granite"]],normal=(0,-1,.13),subdivisions=2)
    bone_parent(simplify(merge("Layered helical tail tuft",curls),.41),rig,"Tail.03")


def plating(rig,a):
    surround=[]
    collar=profile([(-1.357,0,2.063),(-1.374,0,2.094),(-1.389,0,2.137),(-1.395,0,2.152)],
                    [(.147,.129),(.141,.122),(.122,.110),(.117,.102)])
    surround.append(sweep("Open jade ferrule around horn root",collar,a["Celadon jade"],22,normal=(0,1,0),cap=False))
    for (x,y,z),width,depth in (collar[0],collar[-1]):
        surround.append(cord("Gilded horn root setting",[(x+depth*math.sin(t),y+width*math.cos(t),z)
                        for t in (math.tau*i/25 for i in range(26))],.011,a["Gold leaf on jade"],7))
    armor(rig,a,1,"Head",(-1.373,0,2.046),(0,-.203,0),(.145,0,.145),CHEST_OUTLINE,.044,"cloud",
          surround,finish=ARMOR,detail=.60,depth_scale=.79,fissure=True)
    body_curve=[]
    for sign in (-1,1):
        profiles=[
            [(-1.053,sign*.207,1.664),(-1.008,sign*.271,1.664),(-.924,sign*.328,1.719)],
            [(-1.172,sign*.243,1.496),(-1.083,sign*.325,1.531),(-.943,sign*.383,1.589)],
            [(-1.181,sign*.241,1.334),(-1.095,sign*.311,1.379),(-.970,sign*.376,1.439)],
            [(-1.116,sign*.191,1.245),(-1.04,sign*.272,1.285),(-.989,sign*.303,1.316)],
        ]
        body_curve.append(surface("Jade chest plate side return",profiles,a["Celadon jade"],closed=False,cap=False))
        body_curve.append(cord("Gilded shoulder return", [row[-1] for row in profiles],.017,
                               a["Gold leaf on jade"],7,3))
    armor(rig,a,2,"Chest",(-.973,0,1.423),(0,-.374,0),(-.054,0,.390),CHEST_OUTLINE,.151,"cloud",
          body_curve,finish=ARMOR,detail=.74,depth_scale=.80,fissure=True)
    saddle=[]
    for sign in (-1,1):
        stations=[(-.142,.245,1.817),(.027,.322,1.779),(.25,.362,1.735),
                  (.46,.341,1.718),(.62,.251,1.754)]
        row=[(x,sign*y,z) for x,y,z in stations]
        saddle.append(surface("Curved vertical jade saddle skirt",[
            row,[(x,1.075*y,z-.038) for x,y,z in row],
            [(x,1.092*y,z-.072) for x,y,z in row]],a["Celadon jade"],closed=False,cap=False))
        saddle.append(cord("Gilded side rim on back plate",[(x,1.094*y,z-.073) for x,y,z in row],
                           .018,a["Gold leaf on jade"],8,3))
    armor(rig,a,3,"Spine",(.245,0,1.765),(.421,0,-.032),(0,.352,.0),SHOULDER,.104,"cloud",
          saddle,finish=ARMOR,detail=.89,fissure=True)


def sculpt(rig):
    a=guardian_palette("Tianlu","granite",details=DETAILS)
    casting=body(rig,a)
    face=head(rig,a)
    neck_relief(rig,a)
    wing_geometry(rig,a)
    tail(rig,a)
    plating(rig,a)
    sections=[(casting,"granite",mineral_marks),(face,"granite",face_marks)]
    return a, [casting,face], lambda: bake_sculpt(a,"Tianlu",sections,tile=1024)


def animate(rig):
    pitch=(0,1,0)
    def pose(shift=(0,0,0), chest=0, neck=0, head=0, jaw=0, wing=0, tail=0, yaw=0, feet=None):
        p={"Master":rotation(pitch,0,shift),"Chest":rotation(pitch,chest),
           "Neck":rotation(pitch,neck),"Head":rotation(pitch,head),"Jaw":rotation(pitch,jaw),
           "Tail.01":rotation((0,0,1),tail),"Tail.02":rotation(pitch,tail*.66),
           "Tail.03":rotation((0,0,1),-tail*.77)}
        for sign,side in ((1,"L"),(-1,"R")):
            p[f"Wing.{side}"]=rotation((1,0,.28),sign*wing)
            p[f"Ear.{side}"]=rotation((0,0,1),sign*yaw)
        return p, feet or {}

    stand=pose()
    crouch=pose(shift=(.082,0,-.175),chest=-10,neck=-11,head=9,wing=16,tail=15,yaw=9)
    announce=pose(shift=(.013,0,.015),chest=10,neck=17,head=9,jaw=-24,wing=38,tail=-14)
    strike=pose(shift=(-.19,0,-.24),chest=-17,neck=-11,head=5,jaw=-15,wing=-38,tail=-14,
                feet={"Front.L":(-.43,0,.31),"Front.R":(-.28,0,.17)})
    land=pose(shift=(-.16,0,-.18),chest=-11,neck=-7,head=7,jaw=-5,wing=10,tail=-12,
              feet={"Front.L":(-.28,0,.035),"Front.R":(-.15,0,.04)})
    flinch=pose(shift=(.15,0,-.10),chest=15,neck=13,head=-25,jaw=-13,wing=20,tail=16,yaw=-18)
    down=pose(shift=(-.03,0,-.56),chest=-13,neck=-27,head=-22,wing=-25,tail=-16,yaw=13,
              feet={"Front.L":(-.16,0,.01),"Front.R":(-.14,0,.01)})
    animate_clips(rig,{
        "Idle": {0:stand,16:pose(shift=(0,0,-.016),chest=2,neck=4,head=-3,wing=6,tail=9,yaw=13),
                 30:stand,46:pose(shift=(0,0,-.023),chest=-3,neck=-5,head=2,wing=-3,tail=-8,yaw=-7),60:stand},
        "Roar": {0:stand,7:crouch,15:announce,22:pose(shift=(.018,0,0),chest=13,neck=20,
                 head=12,jaw=-30,wing=49,tail=-19),26:announce,32:stand},
        "Attack": {0:stand,4:crouch,10:strike,14:land,20:stand},
        "Hit": {0:stand,3:flinch,6:crouch,10:stand},
        "Defeat": {0:stand,7:flinch,13:crouch,27:down,31:down,36:down},
    },CHAINS)
