"""Tianma: a Han-inspired gilt bronze horse with rising, cloud-shaped wings."""
from mathutils import Vector

from common import bone_parent, sphere
from form import fluted_ribbon, spiral_relief
from kit import DOME, armor, joint_chain, profile, violet_eye
from materials import guardian_palette
from beasts import forms_ch4 as form

SCALE = .89
STUDIO_SIZE = 2.56
LEGS = {
    "Front.L": ((-.65,.265,1.45),(-.79,.27,.78),(-.96,.28,.179),(-1.07,.28,.068)),
    "Front.R": ((-.64,-.265,1.45),(-.61,-.29,.73),(-.75,-.29,.178),(-.85,-.29,.068)),
    "Hind.L": ((.70,.25,1.41),(.53,.25,.85),(.40,.26,.175),(.30,.26,.068)),
    "Hind.R": ((.83,-.25,1.43),(.73,-.28,.81),(1.24,-.28,.180),(1.16,-.28,.068)),
}
TRUNK = (
    [(-.98,0,1.29),(-.75,0,1.37),(-.52,0,1.47),(-.23,0,1.43),(.09,0,1.44),
     (.37,0,1.48),(.70,0,1.48),(.93,0,1.45),(1.13,0,1.42)],
    [(.103,.16),(.317,.43),(.389,.445),(.391,.408),(.366,.379),
     (.292,.312),(.334,.352),(.270,.285),(.069,.095)],
)
NECK = (
    [(-.65,0,1.31),(-.77,0,1.63),(-.91,0,1.90),(-1.04,0,2.19),(-1.16,0,2.41)],
    [(.226,.218),(.270,.327),(.221,.264),(.156,.190),(.095,.114)],
)
TAIL = [(1.025,0,1.60),(1.24,-.034,1.59),(1.47,-.09,1.66),(1.61,-.119,1.63),(1.73,-.14,1.57)]
FINISH = ("Patinated turquoise","Cast crease","Golden lip","Golden lip")
CAMERAS = [
    ("concept",(.20,0,1.275),-.71,.059,3.33),
    ("head",(-1.10,0,2.04),-.68,.07,1.70),
    ("side",(.25,0,1.27),-.15,.044,3.83),
]
HAZE = (
    ("Chest",(-.88,.25,1.19),(-.69,.36,1.40),(-.53,.45,1.55),.115),
    ("Spine",(.28,.31,1.41),(.47,.44,1.62),(.67,.41,1.81),.094),
    ("Neck",(-1.04,.13,1.84),(-.86,.24,2.03),(-.60,.34,2.17),.082),
)


def wing_joints(sign):
    rear = .16 if sign == 1 else 0
    high = .10 if sign == 1 else 0
    return [(-.57,sign*.261,1.69+high),(.24+rear,sign*.59,2.10+high),
            (1.40+rear,sign*.89,2.76+high)]


def skeleton(root):
    bones = form.tail_bones([TAIL])
    for sign,side in form.SIDES:
        bones += joint_chain("Chest",[f"Wing.{side}.1",f"Wing.{side}.2"],wing_joints(sign))
    return form.skeleton(root,"Tianma",LEGS,(-.79,0,1.68),(-1.08,0,2.26),(-1.17,0,2.22),bones)


def equine_head(rig,a):
    body = a["Foundry bronze"]
    parts = [
        sphere("Broad frontal bone and poll",(-1.162,0,2.402),(.212,.201,.174),body,26,15,
               rotation=(0,.20,0)),
        sphere("Wide equine cheek and masseter",(-1.149,0,2.249),(.191,.183,.204),body,24,14,
               rotation=(0,.26,0)),
        form.shape("Straight nasal bone, premaxilla and wide blunt muzzle",
            [(-1.09,0,2.424),(-1.251,0,2.395),(-1.340,0,2.312),(-1.431,0,2.220),
             (-1.518,0,2.127),(-1.570,0,2.081),(-1.610,0,2.062)],
            [(.125,.132),(.170,.136),(.135,.117),(.111,.103),
             (.105,.091),(.119,.086),(.094,.068)],body,sides=28),
    ]
    face = form.cast_union("Equine head with long nose and broad jowl",parts,body,.008,4500)
    bone_parent(face,rig,"Head")
    pieces = []
    jaw = form.shape("Angled mandible, chin and lower lip",
        [(-1.092,0,2.281),(-1.168,0,2.155),(-1.289,0,2.104),(-1.454,0,2.029),(-1.598,0,2.017)],
        [(.147,.094),(.147,.079),(.119,.065),(.111,.060),(.089,.047)],
        a["Foundry bronze"],sides=20)
    bone_parent(jaw,rig,"Jaw")
    for sign,_ in form.SIDES:
        violet_eye(rig,a,(-1.271,sign*.191,2.367),sign,"Head","Golden lip","Mouth interior",size=.84)
        pieces.append(sphere("Flared oval horse nostril",(-1.577,sign*.105,2.095),(.044,.022,.031),
            a["Mouth interior"],18,10,rotation=(0,-.44,sign*.22)))
        pieces.append(form.cord("Muzzle seam",[(-1.624,0,2.031),(-1.609,sign*.097,2.021),
            (-1.554,sign*.120,2.014),(-1.495,sign*.114,2.037)],.009,a["Mouth interior"],7,3))
        rim = [(-1.615,sign*.098,2.077),(-1.594,sign*.118,2.123),
               (-1.562,sign*.121,2.134),(-1.532,sign*.109,2.105)]
        pieces.append(form.cord("Flared nostril rim on the muzzle",rim,.009,
                                a["Burnished muzzle"],7,3))
        plane = profile([(-1.342,sign*.119,2.307),(-1.284,sign*.153,2.296),
            (-1.224,sign*.169,2.258),(-1.180,sign*.156,2.203)],
            [(.006,.007),(.013,.018),(.019,.024),(.002,.004)])
        pieces.append(fluted_ribbon("Zygomatic arch above the masseter",plane,a["Old gilding"],
                                   normal=(0,sign,.16),sides=8))
        ear = profile([(-1.195,sign*.102,2.491),(-1.188,sign*.146,2.586),
                       (-1.193,sign*.170,2.676),(-1.229,sign*.182,2.730)],
                       [(.032,.051),(.041,.066),(.023,.041),(.001,.004)])
        pieces.append(fluted_ribbon("Pointed horse ear",ear,a["Foundry bronze"],normal=(-1,sign*.38,0)))
        inner = [(Vector(p)+Vector((-.027,0,0)),d*.49,w*.59) for p,d,w in ear]
        pieces.append(fluted_ribbon("Darker ear concha",inner,a["Cast crease"],normal=(-1,sign*.38,0)))
    form.attach(rig,"Head","Nostrils, muzzle folds and ear pair",pieces)
    return face


def cloud_wings(rig,a):
    """Stack long flight vanes, rounded coverts and engraved front scrolls."""
    for sign,side in form.SIDES:
        shift = .10 if sign>0 else 0
        for segment in (1,2):
            parts = []
            first,last = (0,6) if segment==1 else (5,12)
            for j in range(first,last):
                t = j/11
                x = -.40+1.45*t+shift*.42
                y = sign*(.39+.37*t+shift*.37)
                z = 1.58+.70*t**1.24+shift
                length = .53+.12*t
                lift = .10+.39*t*t
                base = [(x-.18,y-sign*.080,z+.102),(x+.02,y,z-.056),
                        (x+.41*length,y+sign*.068,z-.099),
                        (x+.76*length,y+sign*.100,z+.10*lift),
                        (x+.97*length,y+sign*.106,z+.60*lift),
                        (x+.92*length,y+sign*.088,z+.89*lift),
                        (x+.79*length,y+sign*.073,z+lift)]
                parts.append(form.flame_lock("Broad primary copper feather",base,
                    [(.023,.075),(.039,.119),(.050,.130),(.030,.103),(.021,.074),(.012,.042),(.002,.004)],
                    a["Wing copper" if j%4 else "Dark wing groove"],normal=(0,sign,.28),
                    sides=12,steps=2,fluting=.07))
            for j in range(first,last-1):
                t = j/11
                x = -.45+1.34*t+shift*.42
                y = sign*(.485+.33*t+shift*.37)
                z = 1.71+.81*t**1.42+shift
                parts.append(form.flame_lock("Layered copper cloud covert",
                    [(x-.10,y-sign*.070,z-.026),(x+.057,y,z-.105),
                     (x+.208,y+sign*.053,z-.111),(x+.305,y+sign*.073,z-.033),
                     (x+.346,y+sign*.066,z+.065),(x+.279,y+sign*.044,z+.114)],
                    [(.023,.061),(.034,.100),(.050,.112),(.040,.085),(.021,.049),(.002,.003)],
                    a["Wing copper" if j%3 else "Dark wing groove"],normal=(0,sign,.26),
                    sides=12,steps=2,fluting=.10))
            bone = f"Wing.{side}.{segment}"
            leaf = form.simplify(form.merge(f"Overlapping cloud vanes {side} {segment}",parts),.63)
            stations = ((-.12,1.663,.128),(.168,1.78,.126),(.411,1.889,.10)) if segment==1 else (
                (.65,1.982,.114),(.920,2.127,.115),(1.164,2.321,.090))
            scrolls = []
            for x,z,radius in stations:
                scroll = form.projected_scroll(leaf,sign,x,z+shift,radius,.012,a["Golden lip"])
                if scroll is not None:
                    scrolls.append(scroll)
            bone_parent(leaf,rig,bone)
            if scrolls:
                form.attach(rig,bone,f"Raised wing scrolls {side} {segment}",scrolls)


def tail_tresses(rig,a):
    form.tail_skin(rig,0,TAIL,[(.101,.119),(.102,.111),(.080,.092),(.054,.064),(.004,.006)],
                   a["Mane bronze"])
    crests = [
        [(1.10,1.64),(1.31,1.82),(1.56,2.005),(1.80,2.043),(1.925,1.987),(1.934,2.084),(1.84,2.174)],
        [(1.11,1.59),(1.35,1.77),(1.59,1.874),(1.86,1.878),(2.018,1.801),(2.043,1.873),(1.986,1.954)],
        [(1.10,1.53),(1.36,1.67),(1.60,1.710),(1.89,1.672),(2.034,1.586),(2.051,1.646),(2.008,1.752)],
        [(1.16,1.51),(1.36,1.56),(1.56,1.528),(1.79,1.401),(1.935,1.36),(1.990,1.461),(1.943,1.512)],
        [(1.20,1.48),(1.40,1.48),(1.55,1.411),(1.69,1.278),(1.821,1.214),(1.922,1.238),(1.918,1.326)],
    ]
    for layer in range(2):
        pieces = []
        for i,outline in enumerate(crests):
            y = -.104+.048*i-.172*layer
            points = [(x-.042*layer,y-.134*j/6,z-.037*layer)
                      for j,(x,z) in enumerate(outline)]
            pieces.append(form.flame_lock("Curled bronze horsehair lock",points,
                [(.031,.065),(.054,.097),(.055,.092),(.044,.069),
                 (.026,.043),(.016,.028),(.002,.003)],
                 a[("Mane bronze","Mane crest","Wing copper")[(i+layer)%3]],normal=(0,-1,.13)))
        form.attach(rig,f"Tail.01.{layer+2}",f"Heavy recurved horsehair {layer+1}",pieces,.67)


def horse_armor(rig,a):
    armor(rig,a,1,"Head",(-1.369,0,2.431),(0,-.153,0),(.101,0,.164),
          DOME,.076,"cloud",finish=FINISH,detail=.69,depth_scale=.87)
    form.center_plate(rig,a,2,(-1.026,0,1.511),.363,.354,FINISH,pattern="cloud",bulge=.139)
    flank = []
    for sign,_ in form.SIDES:
        outline = [
            (.02,sign*.302,1.77),(-.019,sign*.371,1.63),(-.057,sign*.392,1.41),
            (-.095,sign*.358,1.20),(-.111,sign*.264,1.078),
        ]
        flank_points = [[(x+offset,y,z-.015*abs(offset)) for x,y,z in outline]
                        for offset in (-.12,-.092,0,.092,.12)]
        flank.append(form.surface("Curved turquoise belly band",flank_points,a["Patinated turquoise"],
                                  closed=False,cap=False))
        for arc in (flank_points[0],flank_points[-1]):
            flank.append(form.cord("Raised gilt belly band edge",arc,.021,a["Golden lip"],7,3))
        for x,y,z in outline[1:-1]:
            flank.append(spiral_relief("Belly band cloud relief",(x,1.012*y,z),
                         ((sign,0,0),(0,0,1)),.075,.010,1.11,.013,a["Golden lip"]))
    armor(rig,a,3,"Spine",(.019,0,1.817),(.137,0,0),(0,.263,0),DOME,.051,"cloud",
          flank,finish=FINISH,detail=.56,depth_scale=.62)
    for label,points in LEGS.items():
        x,y,_ = points[-1]
        sign = 1 if y>0 else -1
        clouds = []
        for i in range(4):
            px = x-.115+.091*i
            pz = .042+.015*(i%2)
            py = y+sign*(.099+.011*(i%2))
            clouds.append(sphere("Low cast cloud beneath the hoof",(px,py-sign*.030,pz),
                (.078,.070,.043),a["Wing copper"],13,9))
            clouds.append(spiral_relief("Gilt wind curls on copper cloud",
                (px,py+sign*.014,pz+.003),((sign,0,0),(0,0,1)),.045,.006,1.20,.011,a["Golden lip"]))
        form.attach(rig,form.leg_names(label)[2],"Spiral copper cloud "+label,clouds,.56)


def sculpt(rig):
    a = guardian_palette("Tianma","bronze",details=(
        ("Golden lip",(.64,.461,.226),.42,.81,"metal",0),
        ("Patinated turquoise",(.225,.476,.388),.54,.38,"jade",0),
        ("Cast crease",(.114,.176,.148),.76,.52,"bronze",0),
        ("Wing copper",(.451,.327,.221),.54,.68,"metal",0),
        ("Mane crest",(.51,.356,.220),.43,.72,"metal",0),
        ("Dark wing groove",(.281,.299,.222),.61,.56,"metal",0),
    ),customize=form.flame_finish)
    body = form.quadruped(rig,LEGS,TRUNK,NECK,a["Foundry bronze"],a["Old gilding"],horse=True,strong=1.12)
    face = equine_head(rig,a)
    form.ruff(rig,a,-1.14,2.565,("Mane bronze","Wing copper","Mane crest"),
              reach=.70,spread=.34,horse=True)
    cloud_wings(rig,a)
    tail_tresses(rig,a)
    horse_armor(rig,a)
    return a,[body,face],lambda: form.bake_cast(a,"Tianma",
        [(body,form.volutes),(face,form.volutes)],"gilt bronze")


def animate(rig):
    form.animate_guardian(rig,LEGS,[len(TAIL)-1],gait="gallop",wings=True,drop=.68,rise_limit=0)
