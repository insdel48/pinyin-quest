"""Cast anatomy, relief and articulated ornaments for the western guardians."""
import math

import numpy as np
from mathutils import Vector

from common import bone_parent, cord, merge, simplify, skin, smooth_path, sphere, surface, sweep
from form import feline_skull, fluted_ribbon, jointed_limb, lock_bundle
from kit import (DOME, animate_clips, armor, cast_union, guardian_rig, joint_chain,
                 leg_names, profile, rotation, transition, violet_eye)
from materials import FAMILIES
from sculpt_bake import bake_sculpt

SIDES = ((1, "L"), (-1, "R"))
THUNDER = [
    [(-.72,.47),(-.18,.47),(-.18,-.27),(-.57,-.27),(-.57,.18),(-.37,.18),(-.37,-.08)],
    [(.72,.47),(.18,.47),(.18,-.27),(.57,-.27),(.57,.18),(.37,.18),(.37,-.08)],
    [(-.38,-.43),(0,-.69),(.38,-.43)],
]
SQUARE = [(-.84,.94),(.80,.94),(.97,.75),(.91,-.71),(.72,-.94),
          (-.77,-.94),(-.94,-.72),(-.99,.75)]
CHEVRON = [
    (-.97,.55),(-.84,.83),(-.52,.93),(0,.71),(.52,.93),(.84,.83),(.97,.55),
    (.78,-.15),(.46,-.54),(0,-.98),(-.46,-.54),(-.78,-.15),
]


def shape(name, points, sizes, material, *, sides=20, normal=(0,1,0), steps=4, flutes=0):
    path = smooth_path(profile(points, sizes), steps)
    return sweep(name, path, material, sides, normal,
                 ripple=lambda i,t: flutes*math.cos(6*t + .08*i))


def attach(rig, bone, label, parts, ratio=1):
    return bone_parent(simplify(merge(label, parts), ratio), rig, bone)


def chains(legs):
    return [(leg_names(label), points) for label, points in legs.items()]


def skeleton(root, title, legs, neck, head, jaw, appendages):
    bones = [
        ("Spine", (.47,0,1.30), (-.30,0,1.38), "Master"),
        ("Chest", (-.52,0,1.38), (-.88,0,1.58), "Spine"),
        ("Neck", neck, head, "Chest"),
        ("Head", head, (head[0]-.45,0,head[2]-.12), "Neck"),
        ("Jaw", jaw, (jaw[0]-.37,0,jaw[2]-.13), "Head"),
    ]
    return guardian_rig(root, title + " skeleton", bones + appendages, chains(legs))


def body_weights(v):
    x,y,z = v
    neck = transition(1.39,1.88,z) * (1-transition(-.76,-.45,x))
    chest = (1-transition(-.67,.22,x))*(1-neck)
    leg = 1-transition(.74,1.41,z)
    lower = 1-transition(.45,.77,z)
    paw = 1-transition(.085,.205,z)
    label = ("Front." if x < -.02 else "Hind.") + ("L" if y > 0 else "R")
    upper, shin, toe = leg_names(label)
    return {"Spine": (1-neck-chest)*(1-leg), "Chest": chest*(1-leg), "Neck": neck*(1-leg),
            upper:leg*(1-lower), shin:leg*lower*(1-paw), toe:leg*lower*paw}


def quadruped(rig, legs, trunk, neck, body, nail, *, horse=False, strong=1):
    parts = [
        shape("Continuous rib cage, tucked flank and haunch", *trunk, body, sides=36),
        shape("Breast ascending into the neck", *neck, body, sides=30),
    ]
    for label, points in legs.items():
        hip,knee,ankle,toe = map(Vector,points)
        sign = math.copysign(1,hip.y)
        front = label.startswith("Front")
        inset = hip + Vector((0,-sign*.10,.16))
        if horse:
            sections = [
                (0,0,.125,.19),(0,.23,.184,.229),(0,.46,.136,.173),
                (0,.71,.076,.088),(0,.96,.086,.101),
                (1,.07,.083,.100),(1,.24,.064,.073),(1,.54,.047,.061),
                (1,.77,.052,.058),(1,.96,.075,.083),(2,.34,.067,.072),
            ]
        else:
            sections = [
                (0,0,.17,.195),(0,.23,.205 if front else .225,.239 if front else .286),
                (0,.50,.166 if front else .179,.195 if front else .222),
                (0,.74,.133,.152),(0,.96,.106,.124),
                (1,.08,.115,.135),(1,.29,.117,.124),(1,.52,.087,.099),
                (1,.76,.081,.087),(1,.97,.107,.101),(2,.44,.104,.101),
            ]
        parts.append(jointed_limb("Sculpted shoulder, stifle, hock and fetlock",
            (inset,knee,ankle,toe), [(s,t,w*strong,d*strong) for s,t,w,d in sections],body))
        if front:
            bulge = hip.lerp(knee,.27) + Vector((.051,sign*.024,.017))
            muscle = (.142,.148,.281) if horse else (.181,.166,.274)
            parts.append(sphere("Shoulder triceps",bulge,tuple(v*strong for v in muscle),
                                body,20,12,rotation=(0,-.32,0)))
        else:
            bulge = hip.lerp(knee,.24) + Vector((.045,-sign*.028,.048))
            parts.append(sphere("Rounded biceps femoris",bulge,(.229*strong,.155*strong,.282*strong),
                                body,20,12,rotation=(0,.51,0)))
        x,y,z = toe
        if horse:
            hoof = sweep("One-piece bevelled bronze hoof", [
                ((x+.037,y,.003),.079,.111), ((x+.038,y,.016),.084,.114),
                ((x+.057,y,.096),.068,.091), ((x+.087,y,.141),.059,.066),
            ], nail, 20, normal=(0,1,0))
            bone_parent(hoof,rig,leg_names(label)[2])
            continue
        parts.append(sphere("Broad metacarpal pad",(x+.087,y,.111),
                            (.154,.147*strong,.105),body,20,12))
        digits = []
        for i in range(4):
            deviation = abs(i-1.5)
            offset = (i-1.5)*.084*strong
            xx = x-.036+.025*deviation
            zz = .10 + .014*(1.5-deviation)
            digits.append(shape("Sculpted digit and knuckle",
                [(xx-.088,y+offset,.032),(xx-.062,y+offset,.068),(xx-.005,y+offset,zz),
                 (xx+.056,y+.90*offset,.111),(xx+.103,y+.78*offset,.100)],
                [(.027,.025),(.037*strong,.044),(.045*strong,.054),
                 (.042*strong,.055),(.027*strong,.028)],body,sides=12,steps=2))
            digits.append(shape("Curved bronze claw",
                [(xx-.046,y+offset,.104),(xx-.087,y+offset,.089),
                 (xx-.116,y+offset,.056),(xx-.126,y+offset,.018)],
                [(.030*strong,.038),(.028*strong,.036),(.017*strong,.023),(.002,.002)],
                nail,sides=10,steps=2,flutes=.065))
        attach(rig,leg_names(label)[2],"Four separate digits and claws "+label,digits,.69)
    casting = cast_union("Joined cast anatomy",parts,body,.0135,12000)
    for vertex in casting.data.vertices:
        vertex.co.z = max(.002,vertex.co.z)
    return skin(casting,rig,body_weights)


def feline(rig, a, origin, scale, base, lip, dark, fang, *, ear_height=.19, gape=.02):
    """Short feline muzzle with separate mandible, canines and a sculpted orbit."""
    ox,oy,oz = origin
    sx,sy,sz = scale
    def point(x,y,z):
        return (ox+x*sx,oy+y*sy,oz+z*sz)
    def oval(name, coords, radii, material, tilt=None):
        return sphere(name,point(*coords),tuple(v*s for v,s in zip(radii,scale)),a[material],
                      16,10,rotation=tilt)
    cranium = cast_union("Feline cranium, zygoma and whisker pads",
                         feline_skull(origin,scale,a[base]),a[base],.0085,4600)
    bone_parent(cranium,rig,"Head")
    nose_rings = [
        [point(x,w*math.cos(t)*(1+.43*math.sin(t)),-.085+h*math.sin(t))
         for t in (math.tau*j/22 for j in range(22))]
        for x,w,h in ((-.403,.054,.021),(-.395,.093,.039),(-.373,.095,.048),(-.351,.081,.043))
    ]
    fixed = [surface("Triangular nose leather",nose_rings,a[dark])]
    jaw = [
        shape("Wide tapered mandible",[point(-.377,0,-.187-gape),point(-.306,0,-.225-gape),
            point(-.167,0,-.211),point(.012,0,-.151)],
            [(.063*sy,.032*sz),(.128*sy,.062*sz),(.155*sy,.069*sz),(.108*sy,.048*sz)],
            a[base],sides=25),
        oval("Interior of mouth",(-.205,0,-.169-gape*.6),(.161,.133,.028),"Mouth interior"),
        oval("Pale lower chin",(-.305,0,-.226-gape),(.088,.113,.035),lip),
    ]
    for sign, side in SIDES:
        eye = point(-.189,sign*.215,.047)
        violet_eye(rig,a,eye,sign,"Head",lip,dark,size=.76*sz)
        fixed.append(oval("Muzzle cheek plane",(-.25,sign*.104,-.115),(.126,.089,.057),lip,
                          (0,.14,sign*.23)))
        brow = profile([point(-.253,sign*.119,.081),point(-.202,sign*.186,.109),
            point(-.146,sign*.231,.118),point(-.092,sign*.258,.107),point(-.017,sign*.278,.084)],
            [(.004,.008),(.017,.028),(.030,.037),(.023,.034),(.002,.006)])
        fixed.append(fluted_ribbon("Knife-cut orbital shelf",brow,a[base],normal=(0,sign,.35)))
        fixed.append(cord("Upper lip cleft",[point(-.382,sign*.030,-.112),
            point(-.354,sign*.082,-.163),point(-.285,sign*.159,-.170),
            point(-.194,sign*.180,-.155)],.012*sz,a[dark],7,3))
        nostril = oval("Nasal aperture",(-.375,sign*.069,-.082),(.031,.032,.014),dark)
        fixed.append(nostril)
        for j in range(4):
            fixed.append(oval("Whisker pore",(-.333+.041*j,sign*(.159+.009*j),-.121+.012*(j%2)),
                              (.008,.005,.007),dark))
        fixed.append(shape("Upper saber canine",[point(-.307,sign*.115,-.160),
            point(-.332,sign*.127,-.209),point(-.335,sign*.133,-.254-gape*.35),
            point(-.315,sign*.126,-.286-gape*.42)],
            [(.032,.030),(.027,.022),(.016,.014),(.001,.001)],a[fang],sides=11,steps=3))
        for j in range(3):
            jaw.append(oval("Lower cheek tooth",(-.289+j*.048,sign*.112,-.166-gape*.81),
                           (.018,.016,.026 if j == 0 else .019),fang))
        controls = profile([point(.043,sign*.150,.159),point(.054,sign*.220,.213),
            point(.085,sign*.273,.201+ear_height*.63),point(.100,sign*.281,.193+ear_height)],
            [(.042,.052),(.050,.083),(.024,.054),(.002,.008)])
        fixed.extend(lock_bundle("Rounded pointed ear",controls,[a[base]],normal=(-.77,sign*.4,.20)))
        fold = [(Vector(p)+Vector((-.035,sign*.010,.002)),d*.41,w*.58) for p,d,w in controls]
        fixed.extend(lock_bundle("Ear concha",fold,[a[dark]],normal=(-.77,sign*.4,.20)))
    attach(rig,"Head","Nose, whisker pads, ears and upper dentition",fixed,.62)
    attach(rig,"Jaw","Articulating carved lower jaw",jaw,.58)
    return cranium


def flame_lock(name, points, sizes, material, *, normal, sides=12, steps=3, fluting=.16):
    """A broad lock with a thick root, deep flutes and one recurved tip."""
    return sweep(name,smooth_path(profile(points,sizes),steps),material,sides,normal=normal,
                 ripple=lambda i,t:fluting*(math.cos(6*t-.15*math.sin(i*.31))+.29*math.cos(12*t)))


def flame_finish(name, base, orm, normal):
    """Darken the channels between hair flutes and polish the curved ridges."""
    if not name.startswith("Mane "):
        return
    angle = np.linspace(0,math.tau,base.shape[1],endpoint=False)
    length = np.linspace(0,1,base.shape[0])[:,None]
    flute = np.cos(6*angle-.14*np.sin(length*math.pi*6))
    light = np.clip((flute-.34)*1.30,0,1)
    shadow = np.clip((-.25-flute)*1.25,0,1)
    base *= (1 + .20*light - .31*shadow)[...,None]
    np.clip(base,0,1,out=base)
    orm[...,1] = np.clip(orm[...,1]-.14*light+.11*shadow,0,1)


def ruff(rig, a, x, z, colors, *, reach=.68, spread=.43, horse=False):
    """Overlap broad flames over a short mantle, leaving grooves within the silhouette."""
    dark, middle, light = [a[name] for name in colors]
    for sign,side in SIDES:
        root_x = x+(.215 if horse else .025)
        shoulder = sign*spread
        mantle = shape("Continuous mantle beneath the sculpted locks",
            [(root_x,sign*spread*.34,z-.09),(root_x+.12,sign*spread*.37,z-.27),
             (root_x+.22,sign*spread*.42,z-.48),(root_x+.30,sign*spread*.47,z-.69)],
            [(.067,.101),(.077,.170),(.089,.173),(.032,.095)],dark,sides=24,
            normal=(0,sign,.1))
        pieces = [mantle]
        for tier,count in enumerate((8,7)):
            for i in range(count):
                t = (i+.26*tier)/count
                phase = 2.03*i+1.7*tier
                length = reach*(.86+.23*math.sin(math.pi*t)+.16*math.sin(phase))*(1-.25*tier)
                start_x = root_x+.10*t+.10*tier
                start_z = z-.69*t+.025*tier
                y = shoulder*(.48+.22*math.sin(math.pi*t)+.14*tier)
                lift = .119+.112*math.sin(phase)-.30*t
                curl = .118+.043*math.cos(phase)
                points = [(start_x-.034,y*.64,start_z-.015),
                    (start_x+.19*length,y*1.07,start_z+.08+lift*.47),
                    (start_x+.50*length,y*1.27,start_z+lift*.71+.026),
                    (start_x+.81*length,y*1.29,start_z+lift*.53-.074),
                    (start_x+length,y*1.17,start_z+lift*.41-.052),
                    (start_x+length+.018,y*1.11,start_z+lift*.48+curl*.54),
                    (start_x+length-.095,y*1.06,start_z+lift*.58+curl)]
                width = (.099-.014*tier)*(.89+.13*math.cos(phase))
                profiles = [(.035,width*.65),(.058,width),(.058,width*1.01),
                    (.041,width*.79),(.022,width*.49),(.011,width*.26),(.002,.002)]
                pieces.append(flame_lock("Broad recurved mane flame",points,profiles,
                    (middle,light,middle,dark)[(i+tier)%4],normal=(0,sign,.10)))
        attach(rig,"Neck","Deeply fluted mantle "+side,pieces,.66)
        if not horse:
            jowls = []
            for i in range(4):
                q = i/3
                position = Vector((x-.17+.19*q,sign*(.221+.054*q),z-.40-.24*q))
                coords = [position, position+Vector((.072,sign*.075,-.046)),
                          position+Vector((.175,sign*.104,-.090)),
                          position+Vector((.247-.086*q,sign*.103,-.075)),
                          position+Vector((.264-.10*q,sign*.082,-.018))]
                jowls.append(flame_lock("Layered cheek flame",coords,
                    [(.026,.039),(.043,.065),(.037,.052),(.021,.031),(.002,.003)],
                    light if i%3==0 else middle,normal=(0,sign,.11)))
            attach(rig,"Head","Hooked dense cheek ruff "+side,jowls,.76)
    crest = []
    for i in range(5):
        y = (i-2)*spread*.26
        h = .14+.048*math.sin(i*1.9)
        cx = x+(.26 if horse else .11)+.057*abs(i-2)
        coords = [(cx-.071,y,z-.016),(cx+.055,y*1.16,z+h*.64),
                  (cx+.222,y*1.42,z+h),(cx+.394,y*1.53,z+h*.66),
                  (cx+.51,y*1.56,z+h*.87),(cx+.46,y*1.61,z+h*1.32)]
        crest.append(flame_lock("Dense flames over the poll",coords,
            [(.032,.048),(.054,.078),(.054,.083),(.043,.064),(.020,.035),(.002,.004)],
            (middle,light,middle,dark)[i%4],normal=(0,0,1)))
    attach(rig,"Head","Overlapping crown flames",crest,.71)


def tail_bones(paths):
    bones = []
    for i, points in enumerate(paths):
        names = [f"Tail.{i+1:02d}.{j+1}" for j in range(len(points)-1)]
        bones.extend(joint_chain("Spine",names,points))
    return bones


def tail_skin(rig, index, path, sizes, material, *, facets=.05, normal=(0,1,0), sides=16, steps=5):
    """Weight a continuous casting by distance along its own articulated spline."""
    stations = smooth_path(profile(path,sizes),steps)
    def ripple(i,t):
        return facets*(.71*math.cos(5*t+.026*i)+.29*math.sin(i*.80))
    obj = sweep(f"Cast tail {index+1}",stations,material,sides,normal,ripple=ripple)
    centers = [Vector(p) for p,_,_ in stations]
    def weights(v):
        nearest = min(range(len(centers)),key=lambda j:(v-centers[j]).length_squared)
        t = nearest/steps
        joint = min(len(path)-2,int(t))
        tip = transition(.61,.99,t-joint)*.5 if joint < len(path)-2 else 0
        base = (1-transition(0,.39,t-joint))*.5 if joint else 0
        name = lambda j: f"Tail.{index+1:02d}.{j+1}"
        return {name(joint-1):base,name(joint):1-base-tip,name(joint+1):tip}
    return skin(obj,rig,weights)


def rosettes(x,y,z,nx,ny,nz):
    v = z/.173
    row = np.floor(v)
    u = x/.167+.5*(row%2)
    col = np.floor(u)
    seed = row*8.41+col*2.77
    du = u-col-.5-.093*np.sin(seed)
    dz = v-row-.5-.082*np.cos(seed*.63)
    angle = np.arctan2(dz,du)
    radius = np.hypot(du,.88*dz)
    outline = .266+.057*np.sin(angle*3+seed)
    distance = abs(radius-outline)
    ring = np.clip((.073-distance)*18,0,1)
    center = np.clip((.089-radius)*15,0,.32)
    visible = np.clip((abs(ny)-.14)*3,0,1)*np.clip((z-.12)*3.1,0,1)
    shoulder = np.clip((.075-abs(radius-outline-.103))*16,0,1)
    return np.maximum(ring,center)*visible,shoulder*visible*.68


def center_plate(rig,a,index,center,width,height,finish,*,pattern=THUNDER,bone="Chest",
                 bulge=.107,outline=CHEVRON,additions=(),detail=.81):
    return armor(rig,a,index,bone,center,(0,-width,0),(-.072,0,height),outline,bulge,pattern,
                 additions,finish=finish,detail=detail,depth_scale=.98)


def side_plate(rig,a,index,bone,x,y,z,sign,width,height,finish,*,pattern=THUNDER,bulge=.071,outline=DOME,forward=.12):
    return armor(rig,a,index,bone,(x,y,z),(-sign*width,-forward,.009),(.028,-sign*.081,height),
                 outline,bulge,pattern,finish=finish,detail=.82,depth_scale=.97)


def animate_guardian(rig, legs, tails, *, gait="pounce", wings=False, drop=.54, rise_limit=.025,
                     wing_amplitude=1, idle_wing=3):
    def pose(offset=(0,0,0), chest=0, neck=0, head=0, jaw=0, tail=0, wing=0,
             feet=None, phase=0):
        pitch = (0,1,0)
        x,y,z = offset
        bones = {"Master":rotation(pitch,0,(x,y,min(z,rise_limit))),"Chest":rotation(pitch,chest),
                 "Neck":rotation(pitch,neck),"Head":rotation(pitch,head),"Jaw":rotation(pitch,jaw)}
        for i,n in enumerate(tails):
            for joint in range(n):
                # Advancing phase makes neighboring tails sway independently.
                angle = tail*(.76+.24*math.cos(i*.91+joint*.67+phase))
                bones[f"Tail.{i+1:02d}.{joint+1}"] = rotation(
                    (0,0,1) if joint%2==0 else pitch,angle*(.65+.15*joint))
        if wings:
            wing *= wing_amplitude
            for sign, side in SIDES:
                bones[f"Wing.{side}.1"] = rotation((1,0,.19),sign*wing)
                bones[f"Wing.{side}.2"] = rotation((1,0,.19),-sign*wing*.52)
        return bones, feet or {}

    stand = pose()
    plant = {"Front.L":(-.30,0,.013),"Front.R":(-.24,0,.011)}
    if gait == "gallop":
        raise_feet = {"Front.L":(-.29,0,.39),"Front.R":(.08,0,.22)}
        strike_feet = {"Front.L":(-.53,0,.26),"Front.R":(-.29,0,.34)}
        lower_feet = {"Front.L":(-.26,0,.04),"Front.R":(-.19,0,.05)}
    else:
        raise_feet = {"Front.L":(-.24,0,.38),"Front.R":(-.06,0,.13)}
        strike_feet = {"Front.L":(-.50,0,.21),"Front.R":(-.20,0,.095)}
        lower_feet = {"Front.L":(-.24,0,.021),"Front.R":(-.12,0,.025)}
    animate_clips(rig,{
        "Idle":{0:stand,15:pose((.006,0,.014),2,1,-2,0,5,idle_wing),
                30:stand,45:pose((0,0,-.015),-2,-2,2,1,-5,-idle_wing,phase=1),60:stand},
        "Roar":{0:stand,6:pose((.045,0,-.075),-5,-6,2,-2,-7,-12),
                13:pose((.015,0,.018),6,13,15,-25,12,23,phase=.5),
                21:pose((.023,0,.025),8,14,20,-29,16,17,phase=1.1),
                26:pose((.028,0,-.055),1,4,7,-12,8,7),32:stand},
        "Attack":{0:stand,4:pose((.107,0,-.13),-10,-7,8,-5,-12,-20),
                  7:pose((.01,0,-.16),7,3,7,-11,13,32,raise_feet,phase=.8),
                  10:pose((-.17,0,-.19),-14,-5,5,-16,17,-23,strike_feet,phase=1.6),
                  15:pose((-.071,0,-.111),-10,-6,6,-4,-10,11,lower_feet),20:stand},
        "Hit":{0:stand,3:pose((.12,0,-.073),8,8,-13,-11,15,14,phase=.6),
               7:pose((.043,0,-.05),-5,-6,7,-3,-7,-7),10:stand},
        "Defeat":{0:stand,8:pose((.067,0,-.13),7,4,-9,-11,15,12,raise_feet),
                  17:pose((.024,0,-.31),-8,-10,-4,-5,-12,-16,lower_feet),
                  24:pose((-.033,0,-drop*.91),-15,-21,-9,-2,10,-28,plant),
                  31:pose((-.039,0,-drop),-18,-23,-12,0,7,-31,plant),
                  36:pose((-.039,0,-drop),-18,-23,-12,0,7,-31,plant)},
    },chains(legs))

CAST_COLORS = {
    "red clay": ((.387,.179,.123),(.64,.357,.227),(.195,.080,.050),.74,.07),
    "scaled sandstone": ((.56,.430,.275),(.78,.622,.386),(.278,.184,.119),.77,.07),
    "gold sandstone": ((.50,.355,.209),(.78,.617,.363),(.285,.192,.115),.78,.07),
    "gilt bronze": ((.333,.266,.188),(.57,.442,.265),(.105,.215,.172),.57,.64),
}


def bake_cast(atlas, name, pieces, family, tile=768):
    """Pass chapter-specific casting colors into the kit's relief and AO bake."""
    palettes = CAST_COLORS | {"granite": CAST_COLORS[family]}
    originals = {key:FAMILIES[key] for key in palettes if key in FAMILIES}
    FAMILIES.update(palettes)
    try:
        default = "granite" if family in {"red clay","scaled sandstone"} else family
        sections = [(obj,override[0] if override else default,design)
                    for obj,design,*override in pieces]
        bake_sculpt(atlas,name,sections,tile=tile)
    finally:
        for key in palettes:
            if key not in originals:
                del FAMILIES[key]
        FAMILIES.update(originals)


def volutes(x,y,z,nx,ny,nz):
    """Interlocking staggered scrolls with a raised band on the inside of each cut."""
    groove = np.zeros_like(x)
    rim = np.zeros_like(x)
    for row in range(8):
        cz = .30+row*.226
        for col in range(11):
            cx = -1.19+col*.238+.117*(row%2)+.022*math.sin(col*2.1+row)
            rx = .144+.022*math.sin(col*2.7-row*1.6)
            dx = (x-cx)/rx
            dz = (z-cz-.038*np.sin(5*x))/.132
            angle = (np.arctan2(dz,dx)+math.pi)/math.tau
            distance = np.hypot(dx,dz)
            signed = distance-.28-.62*angle
            taper = np.clip((1.10-distance)*8,0,1)
            groove = np.maximum(groove,np.clip((.14-abs(signed))*12,0,1)*taper)
            rim = np.maximum(rim,np.clip((.22-abs(signed+.235))*7,0,1)*taper)
    visible = np.clip((abs(ny)+.18*np.maximum(nz,0)-.10)*2.3,0,1)
    return groove*visible,rim*visible


def flow_rosettes(x,y,z,nx,ny,nz):
    spots, rim = rosettes(x,y,z,nx,ny,nz)
    cuts, relief = volutes(x,y,z,nx,ny,nz)
    # Keep the leopard flank and the carved shoulders legible at game scale.
    flank = np.clip((x+.31)*5.3,0,1)*np.clip((z-.69)*4.8,0,1)
    return spots*.79*flank + cuts*.69*(1-flank),rim*flank+relief*.79*(1-flank)


def scales(u,v):
    """Staggered overlapping dragon scales, with a bevel before each seam."""
    row = np.floor(v)
    side = abs(v%1-.5)*2
    phase = (u+(row%2)*.5)%1
    seam = .23+.66*side**1.75
    gap = abs((phase-seam+.5)%1-.5)
    groove = np.clip((.125-gap)*11,0,1)
    rim = np.clip((.21-abs(phase-seam+.176))*7,0,1)
    return groove,rim


def projected_scroll(mesh, sign, x, z, radius, depth, material):
    positions = []
    for i in range(22):
        t = i/21
        angle = (1.27*t+.13)*math.tau
        r = radius*(1-.83*t)
        sx = x+r*math.cos(angle)
        sz = z+r*.83*math.sin(angle)
        hit,point,normal,_ = mesh.ray_cast((sx,sign*2.5,sz),(0,-sign,0))
        if not hit:
            break
        width = depth*(.44+.56*math.sin(math.pi*t))
        positions.append((point+normal*width*.33,width,width*1.18))
    if len(positions)>=12:
        return sweep("Polished cast scroll rim",positions,material,6,normal=(0,sign,0))
    return None


def raised_scrolls(rig, body, mat, stations, *, depth):
    """Follow the casting surface and weight the shallow ridges with the anatomy."""
    parts = []
    for sign,_ in SIDES:
        for x,z,r in stations:
            scroll = projected_scroll(body,sign,x,z,r,depth,mat)
            if scroll is not None:
                parts.append(scroll)
    skin(merge("Raised scroll rims",parts),rig,body_weights)

def meander(a, center, u, v, bulge, material):
    """Mirror two squared fret bands across a plate and keep their corners sharp."""
    center,u,v = map(Vector,(center,u,v))
    normal = u.cross(v).normalized()
    fret = [(.07,.73),(.76,.73),(.76,-.59),(.16,-.59),(.16,.37),
            (.52,.37),(.52,-.24),(.35,-.24),(.35,.15)]
    bands = []
    for side in (-1,1):
        centers = []
        for x,y in fret:
            n = bulge*max(-.45,1-x*x*.72-y*y*.70)
            centers.append(center+u*(side*x)+v*y+normal*(n+.048))
        width = .032
        pts = []
        for i,p in enumerate(centers):
            back = (p-centers[max(0,i-1)]).normalized()
            onward = (centers[min(len(centers)-1,i+1)]-p).normalized()
            across = normal.cross(back+onward).normalized()
            pts.append([p+across*width+normal*.019,p-across*width+normal*.019,
                        p-across*width-normal*.018,p+across*width-normal*.018])
        bands.append(surface("Square raised thunder fret",pts,a[material]))
    return bands


def tiger_face(x,y,z,nx,ny,nz):
    phase = (z+.25*x+.052*np.sin(x*12))/.106
    line = abs((phase+.5)%1-.5)
    mask = np.clip((x+1.57)*7.5,0,1)*np.clip((abs(y)-.124)*8,0,1)
    stripe = np.clip((.154-line)*23,0,1)*mask
    return stripe,np.clip((.053-abs(line-.23))*23,0,1)*mask*.37

