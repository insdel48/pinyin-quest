"""Tianma: a Han-inspired gilt bronze horse with rising, cloud-shaped wings."""
import numpy as np

from mathutils import Vector

from common import bone_parent, merge, skin, sphere
from form import fluted_ribbon, spiral_relief
from kit import DOME, armor, joint_chain, profile, violet_eye
from materials import guardian_palette
from beasts import forms_ch4 as form
from beasts import forms_ch4_detail as detail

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
    [(-.64,0,1.32),(-.80,0,1.62),(-.92,0,1.89),(-.968,0,2.162),(-1.083,0,2.418)],
    [(.254,.272),(.312,.353),(.255,.326),(.201,.252),(.123,.153)],
)
TAIL = [(1.025,0,1.60),(1.24,-.034,1.59),(1.47,-.09,1.66),(1.61,-.119,1.63),(1.73,-.14,1.57)]
FINISH = ("Patinated turquoise","Cast crease","Golden lip","Golden lip")
CAMERAS = [
    ("concept",(.134,0,1.338),-.70,.065,3.48),
    ("head",(-1.10,0,2.04),-.68,.07,1.70),
    ("side",(.25,0,1.27),-.15,.044,3.83),
]
HAZE = (
    ("Chest",(-.88,.25,1.19),(-.69,.36,1.40),(-.53,.45,1.55),.115),
    ("Spine",(.28,.31,1.41),(.47,.44,1.62),(.67,.41,1.81),.094),
    ("Neck",(-1.04,.13,1.84),(-.86,.24,2.03),(-.60,.34,2.17),.082),
)


def wing_joints(sign):
    return [(-.57,sign*.356,1.65),(-.29,sign*.77,2.20),(.10,sign*1.24,2.79)]


def skeleton(root):
    bones = form.tail_bones([TAIL])
    for sign,side in form.SIDES:
        bones += joint_chain("Chest",[f"Wing.{side}.1",f"Wing.{side}.2"],wing_joints(sign))
    return form.skeleton(root,"Tianma",LEGS,(-.79,0,1.68),(-1.08,0,2.26),(-1.17,0,2.22),bones)


def equine_head(rig,a):
    body = a["Foundry bronze"]
    parts = [
        sphere("Broad horse forehead and poll",(-1.103,0,2.406),(.234,.209,.179),body,26,15,
               rotation=(0,.18,0)),
        sphere("Jaw hinge and prominent masseter",(-1.171,0,2.264),(.217,.200,.198),body,26,15,
               rotation=(0,.33,0)),
        form.shape("Long straight nasal bridge with broad blunt nose",
            [(-1.130,0,2.463),(-1.270,0,2.424),(-1.390,0,2.329),(-1.515,0,2.232),
             (-1.650,0,2.126),(-1.713,0,2.075),(-1.761,0,2.065),(-1.783,0,2.060)],
            [(.133,.129),(.175,.137),(.156,.120),(.129,.105),
             (.112,.101),(.122,.101),(.099,.078),(.056,.043)],body,sides=28),
    ]
    face = form.cast_union("Equine head with long nose and broad jowl",parts,body,.008,4500)
    bone_parent(face,rig,"Head")
    pieces = []
    jaw = form.shape("Angled mandible, chin and lower lip",
        [(-1.105,0,2.284),(-1.176,0,2.145),(-1.346,0,2.086),(-1.578,0,1.991),(-1.744,0,1.993)],
        [(.153,.104),(.170,.107),(.136,.089),(.115,.073),(.095,.048)],
        a["Foundry bronze"],sides=20)
    bone_parent(jaw,rig,"Jaw")
    for sign,_ in form.SIDES:
        violet_eye(rig,a,(-1.277,sign*.205,2.376),sign,"Head","Golden lip","Mouth interior",size=.84)
        pieces.append(sphere("Flared oval horse nostril",(-1.707,sign*.116,2.109),(.052,.023,.038),
            a["Mouth interior"],18,10,rotation=(0,-.44,sign*.22)))
        pieces.append(form.cord("Muzzle seam",[(-1.769,0,2.005),(-1.745,sign*.104,2.003),
            (-1.677,sign*.126,1.992),(-1.603,sign*.117,2.023)],.009,a["Mouth interior"],7,3))
        rim = [(-1.751,sign*.101,2.087),(-1.723,sign*.128,2.143),
               (-1.685,sign*.133,2.150),(-1.652,sign*.114,2.118)]
        pieces.append(form.cord("Flared nostril rim on the muzzle",rim,.009,
                                a["Burnished muzzle"],7,3))
        plane = profile([(-1.342,sign*.119,2.307),(-1.284,sign*.153,2.296),
            (-1.224,sign*.169,2.258),(-1.180,sign*.156,2.203)],
            [(.006,.007),(.013,.018),(.019,.024),(.002,.004)])
        pieces.append(fluted_ribbon("Zygomatic arch above the masseter",plane,a["Old gilding"],
                                   normal=(0,sign,.16),sides=8))
        ear = profile([(-1.151,sign*.132,2.524),(-1.139,sign*.164,2.599),
                       (-1.149,sign*.185,2.658),(-1.170,sign*.185,2.702)],
                       [(.032,.051),(.041,.066),(.023,.041),(.001,.004)])
        pieces.append(fluted_ribbon("Pointed horse ear",ear,a["Foundry bronze"],normal=(-1,sign*.38,0)))
        inner = [(Vector(p)+Vector((-.027,0,0)),d*.49,w*.59) for p,d,w in ear]
        pieces.append(fluted_ribbon("Darker ear concha",inner,a["Cast crease"],normal=(-1,sign*.38,0)))
    form.attach(rig,"Head","Nostrils, muzzle folds and ear pair",pieces)
    return face


def chased_feather(points, widths, sign, material):
    """Thin lenticular bronze with a cut shaft through the face of each vane."""
    sections = form.smooth_path(form.profile(points,[(w,.008) for w in widths]),2)
    section = [(-1,0),(-.84,.44),(-.51,.83),(-.13,1),(0,.49),(.13,1),
               (.51,.83),(.84,.44),(1,0),(.52,-.78),(0,-.93),(-.52,-.78)]
    rings = []
    for i,(point,width,depth) in enumerate(sections):
        center = Vector(point)
        tangent = (Vector(sections[min(i+1,len(sections)-1)][0]) -
                   Vector(sections[max(0,i-1)][0])).normalized()
        face = Vector((0,sign,.20))
        across = face.cross(tangent).normalized()
        outward = tangent.cross(across).normalized()
        rings.append([center+across*(u*width)+outward*(v*depth) for u,v in section])
    return form.surface("Separate bronze feather with incised rachis",rings,material)


def wing_finish(name,base,orm,normal):
    detail.chased_finish(name,base,orm,normal)
    if name != "Chased wing bronze":
        return
    u = np.linspace(0,1,base.shape[1])
    v = np.linspace(0,1,base.shape[0])[:,None]
    center = np.array((.351,.264,.162))
    seam = np.array((.14,.142,.098))
    edge = np.array((.568,.426,.259))
    lip = np.maximum(np.exp(-(np.minimum(u,1-u)/.060)**2),np.exp(-((u-2/3)/.055)**2))
    cut = np.maximum(np.exp(-((u-1/3)/.041)**2),np.exp(-((u-5/6)/.042)**2))
    root = np.clip((.29-v)*2.3,0,.62)
    stain = np.maximum(root,.70*cut)
    base[:] = center+(seam-center)*stain[...,None]+(edge-center)*lip[:,None]*(1-stain[...,None])
    orm[...,1] = .55+.16*stain-.16*lip
    normal[:] = (.5,.5,1)


def cloud_wings(rig,a):
    """One structural leading spar and three offset rows of six open vanes."""
    for sign,side in form.SIDES:
        def mirrored(points):
            return [(x,sign*y,z) for x,y,z in points]
        spar = mirrored([
            (-.58,.351,1.66),(-.51,.491,1.82),(-.49,.654,2.03),(-.435,.803,2.28),
            (-.315,.975,2.53),(-.074,1.147,2.75),(.20,1.236,2.843),(.34,1.254,2.805),
            (.405,1.251,2.717),(.359,1.235,2.640),(.273,1.217,2.641),
            (.240,1.206,2.705),(.282,1.209,2.742)])
        widths = [(.072,.079),(.067,.077),(.060,.071),(.055,.064),(.051,.061),
                  (.048,.061),(.050,.061),(.051,.057),(.047,.049),(.039,.038),
                  (.027,.030),(.017,.018),(.003,.004)]
        spine = form.shape("Wing leading bone and cloud volute",spar,widths,
                           a["Wing spar bronze"],sides=12,steps=3,normal=(0,sign,.11))
        parts = [spine]
        front_x,front_y,front_z = zip(*spar[:7])
        for row,(reach,width,height) in enumerate(((.43,.070,.095),(.69,.072,.030),(.95,.074,-.050))):
            for i in range(6):
                t = (i+.29*row)/6
                z = 1.648+1.026*t+height
                x = float(np.interp(z,front_z,front_x))+.13*row
                y = abs(float(np.interp(z,front_z,front_y)))+.018+.052*row
                length = reach*(.74+.34*t)
                lift = .109+.094*t
                points = mirrored([
                    (x-.052,y-.030,z+.023),
                    (x+length*.22,y+.011,z-.033),
                    (x+length*.52,y+.038,z-.066+lift*.15),
                    (x+length*.82,y+.068,z-.036+lift*.45),
                    (x+length,y+.086,z+lift*.49),
                    (x+length*.989,y+.089,z+lift*.84),
                    (x+length*.897,y+.080,z+lift)])
                parts.append(chased_feather(points,[.003,width*.71,width,width*.76,
                                                   width*.42,width*.20,.001],
                                            sign,a["Chased wing bronze"]))
        wing = form.simplify(merge(f"Leading spar and eighteen feathers {side}",parts),.73)
        def weights(v):
            tip = form.transition(2.02,2.56,v.z)
            return {f"Wing.{side}.1":1-tip,f"Wing.{side}.2":tip}
        skin(wing,rig,weights)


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
    for layer in range(3):
        pieces = []
        for i,outline in enumerate(crests):
            y = -.074+.041*i-.116*layer
            points = [(x-.054*layer,y-.111*j/4,z-.046*layer)
                      for j,(x,z) in enumerate(outline[:5])]
            pieces.append(detail.hooked_lock("S and C locks of the horse tail",points,
                [(.023,.041),(.048,.072),(.050,.067),(.033,.049),(.017,.031)],
                a[("Mane bronze","Mane crest","Mane base")[(i+layer)%3]],(0,-1,.14),
                radius=.072+.018*((i+layer)%3),bend=(-.2,-.15,1 if i%4!=2 else -1),angle=173))
        form.attach(rig,f"Tail.01.{min(4,layer+2)}",f"Curled horsehair layer {layer+1}",pieces,.67)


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
        hoof = form.sweep("Round hoof and coronet",
            [((x+.037,y,0.016),.083,.118),((x+.040,y,0.034),.090,.118),
             ((x+.061,y,0.108),.077,.101),((x+.079,y,0.135),.073,.085),
             ((x+.086,y,0.151),.073,.080),((x+.090,y,0.167),.064,.071)],
            a["Wing gilding"],20,normal=(0,1,0))
        crown = form.sweep("Raised gold coronet band",
            [((x+.079,y,0.128),.073,.084),((x+.080,y,0.132),.079,.090),
             ((x+.087,y,0.149),.077,.083),((x+.089,y,0.155),.069,.077)],
            a["Golden lip"],18,normal=(0,1,0))
        clouds = [hoof,crown]
        for i in range(2):
            px = x+.082+.090*i
            pz = .051+.009*i
            py = y+sign*(.099+.011*(i%2))
            clouds.append(sphere("Low cast cloud beneath the hoof",(px,py-sign*.030,pz),
                (.062,.055,.035),a["Wing copper"],13,9))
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
        ("Wing gilding",(.50,.375,.224),.55,.73,"metal",0),
        ("Mane base",(.391,.253,.158),.58,.71,"metal",0),
        ("Mane recess",(.258,.185,.116),.69,.57,"metal",0),
        ("Wing spar bronze",(.452,.332,.209),.54,.70,"metal",0),
        ("Chased wing bronze",(.324,.243,.152),.55,.69,"metal",0),
    ),customize=wing_finish)
    body = form.quadruped(rig,LEGS,TRUNK,NECK,a["Foundry bronze"],a["Old gilding"],horse=True,strong=1.17)
    face = equine_head(rig,a)
    detail.curled_mane(rig,a,(-1.043,2.439),reach=.78,spread=.34,horse=True)
    cloud_wings(rig,a)
    tail_tresses(rig,a)
    horse_armor(rig,a)
    form.raised_scrolls(rig,body,a["Foundry bronze"],
        [(.67,1.51,.135),(.85,1.28,.102),(-.58,1.19,.125)],depth=.006)
    bronze = ((.323,.243,.150),(.390,.293,.179),(.216,.172,.112),.57,.68)
    return a,[body,face],lambda: detail.cast_relief_bake(a,"Tianma",
        [(body,detail.cloud_relief,bronze),(face,detail.cloud_relief,bronze)])


def animate(rig):
    form.animate_guardian(rig,LEGS,[len(TAIL)-1],gait="gallop",wings=True,drop=.68,rise_limit=0,wing_amplitude=-.63,idle_wing=10)
