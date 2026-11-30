"""Bi'an: a sandstone tiger with a sinuous scaled back and dark bronze spines."""
import math
import numpy as np

from mathutils import Vector
from kit import DOME, armor, shield
from materials import guardian_palette
from beasts import forms_ch4 as form
from beasts import forms_ch4_detail as detail

SCALE = .96
STUDIO_SIZE = 2.52
LEGS = {
    "Front.L": ((-.65,.35,1.35),(-.63,.37,.72),(-.85,.40,.174),(-.95,.40,.068)),
    "Front.R": ((-.78,-.36,1.36),(-.68,-.39,.73),(-.91,-.41,.174),(-1.00,-.41,.068)),
    "Hind.L": ((.85,.54,1.24),(.53,.53,.73),(.86,.59,.17),(.75,.59,.068)),
    "Hind.R": ((1.03,-.17,1.28),(.83,-.20,.78),(1.38,-.25,.19),(1.28,-.25,.068)),
}
TRUNK = (
    [(-1.04,0,1.34),(-.79,0,1.39),(-.55,.008,1.42),(-.23,.041,1.43),
     (.12,.075,1.40),(.48,.14,1.35),(.82,.185,1.30),(1.10,.196,1.29),(1.28,.22,1.32)],
    [(.245,.31),(.504,.504),(.558,.493),(.487,.441),(.412,.380),(.359,.351),
     (.452,.370),(.385,.308),(.10,.118)],
)
NECK = ( [(-.79,0,1.26),(-.89,0,1.53),(-1.04,0,1.79),(-1.147,0,2.012)],
         [(.324,.312),(.391,.326),(.310,.282),(.160,.182)] )
TAIL = [(1.10,.22,1.36),(1.48,.25,1.37),(1.86,.28,1.45),
        (2.20,.32,1.66),(2.40,.40,1.99),(2.31,.55,2.18),(2.01,.61,2.22)]
TAIL_SIZE = [(.173,.184),(.154,.171),(.123,.139),(.094,.110),(.070,.083),(.046,.058),(.014,.021)]
FINISH = ("Seal sandstone","Recess","Old bronze trim","Sand seal relief")
MASK = ("Black bronze","Iron black","Old bronze trim","Old bronze trim")
CAMERAS = [
    ("concept",(.27,.11,1.24),-.85,.076,3.71),
    ("head",(-1.19,0,1.99),-.75,.074,1.67),
    ("side",(.42,.08,1.23),-.15,.051,4.43),
]
HAZE = (
    ("Chest",(-.84,.32,1.38),(-.64,.40,1.52),(-.58,.52,1.67),.076),
    ("Spine",(.41,.33,1.42),(.63,.46,1.52),(.88,.49,1.59),.061),
)


def skeleton(root):
    return form.skeleton(root,"Bi'an",LEGS,(-.83,0,1.53),(-1.11,0,1.91),(-1.14,0,1.81),
                         form.tail_bones([TAIL]))


def dragon_marks(x,y,z,nx,ny,nz):
    cuts,lip = form.volutes(x,y,z,nx,ny,nz)
    seam,scales = form.scales((x+.028*np.sin(z*10))/.136,
                              (z+.24*abs(y)+.075*np.sin(3.8*x))/.123)
    transition = np.clip((x+.32)*2.9,0,1)*np.clip((z-.28)*3.2,0,1)
    return cuts*.76*(1-transition)+seam*.94*transition,lip*(1-transition)+scales*transition


def tail_marks(x,y,z,nx,ny,nz):
    nearest = np.full_like(x,np.inf)
    travel = np.zeros_like(x)
    angle = np.zeros_like(x)
    distance = 0
    for start,end in zip(TAIL,TAIL[1:]):
        dx,dy,dz = [end[i]-start[i] for i in range(3)]
        length = math.hypot(dx,dz)
        t = np.clip(((x-start[0])*dx+(z-start[2])*dz)/length**2,0,1)
        ox,oz = x-start[0]-t*dx,z-start[2]-t*dz
        separation = ox**2+oz**2
        closer = separation<nearest
        angle = np.where(closer,np.arctan2(y-start[1]-t*dy,(-dz*ox+dx*oz)/length),angle)
        travel = np.where(closer,distance+t*length,travel)
        nearest = np.minimum(nearest,separation)
        distance += length
    return form.scales(travel/.119,angle*8/math.tau)

def spine_blades(rig,a):
    positions = [(-.60,.019,1.921),(-.37,.042,1.906),(-.13,.065,1.856),(.11,.083,1.790),
                 (.34,.12,1.725),(.57,.148,1.725),(.81,.172,1.688),(1.04,.206,1.620),
                 (1.27,.239,1.537),(1.50,.251,1.53),(1.72,.27,1.57),(1.93,.29,1.65),
                 (2.14,.32,1.79),(2.29,.37,1.97),(2.31,.45,2.16)]
    for i,(x,y,z) in enumerate(positions):
        h = .26-.012*i if i < 12 else .106
        backward = .16 if i < 12 else .12
        if i > 12:
            backward *= -.61
        mat = a["Black bronze"]
        point = (x,y,z-.026)
        blade = form.shape("Sloping cast dorsal blade",
            [point,(x+.023,y,z+h*.38),(x+.073,y,z+h*.78),(x+backward,y,z+h)],
            [(.057,.079),(.042,.080),(.022,.056),(.001,.001)],mat,sides=10,steps=3,flutes=.10)
        ridge = form.cord("Gilded spine edge",
            [(x-.044,y-.008,z),(x-.027,y-.013,z+.44*h),
             (x+.038,y-.008,z+.86*h),(x+backward,y,z+h)],.009,a["Old bronze trim"],6,3)
        if i < 8:
            form.attach(rig,"Chest" if i < 2 else "Spine",f"Bronze scute {i+1}",[blade,ridge])
        else:
            span = min(5,(i-8)*6//7)
            form.attach(rig,f"Tail.01.{span+1}",f"Bronze scute {i+1}",[blade,ridge])


def tail_crest(rig,a):
    crest = []
    for i in range(6):
        q = i/5
        x,y,z = 2.27-.10*q,.55+.12*q,2.12+.075*q
        points = [(x+.01,y,z-.039),(x-.10,y-.047,z+.042),
                  (x-.26,y-.13+.075*q,z+.081-.12*q),
                  (x-.38-.055*q,y-.14,z+.124-.15*q),
                  (x-.42-.073*q,y-.15,z+.190-.18*q),
                  (x-.35-.078*q,y-.13,z+.239-.20*q)]
        crest.append(form.flame_lock("Layered dragon tail flame",points,
            [(.031,.058),(.047,.094),(.047,.098),(.034,.077),(.022,.043),(.002,.003)],
            a["Black bronze" if i%2 else "Old bronze trim"],normal=(0,-1,.24)))
    form.attach(rig,"Tail.01.6","Parted bronze tail pennant",crest,.72)

def gate_mask(a, sign):
    """A raised animal head sits inside the engraved bronze shoulder mount."""
    c = Vector((-.784,sign*.688,1.504))
    u = Vector((-.83,-sign*.55,0))
    normal = Vector((-.53,sign*.85,.03))
    v = Vector((0,0,1))
    pieces = []
    for direction in (-1,1):
        eye = c + u*.062*direction + v*.039
        pieces.append(form.sphere("Deep pupil socket",eye,(.042,.029,.025),a["Iron black"],12,8))
        brow = [c+u*(direction*x)+v*z+normal*d for x,z,d in
                ((0,.07,.04),(.058,.101,.02),(.102,.080,.02),(.127,.032,0))]
        pieces.append(form.cord("Raised bronze animal brow",brow,.019,a["Black bronze"],6,2))
        jowl = c+u*.051*direction-v*.028+normal*.024
        pieces.append(form.sphere("Rounded mask muzzle",jowl,(.061,.048,.036),a["Black bronze"],12,8))
    pieces.append(form.sphere("Bronze mask nose",c+normal*.076+v*.023,
                              (.054,.038,.026),a["Old bronze trim"],13,8))
    mouth = [c+u*x+v*z+normal*d for x,z,d in ((-.073,-.074,.010),(0,-.092,.035),(.073,-.074,.010))]
    pieces.append(form.cord("Carved mask mouth",mouth,.021,a["Iron black"],7,2))
    return pieces


def casting_finish(name,base,orm,normal):
    detail.chased_finish(name,base,orm,normal)
    if name in {"Scale bronze sandstone","Scale lip"}:
        # Shallow scutes catch the light through their modeled lips.
        base[:] = base.mean(axis=(0,1))*.91+base*.09
        normal[:] = np.array((.5,.5,1.0))*.82+normal*.18


def sculpt(rig):
    a = guardian_palette("Bi'an","sandstone",details=(
        ("Mane recess",(.279,.193,.113),.73,.18,"metal",0),
        ("Mane base",(.437,.310,.177),.64,.26,"metal",0),
        ("Mane crest",(.587,.444,.258),.53,.35,"metal",0),
        ("Mouth interior",(.077,.037,.029),.83,.03,"leather",0),
        ("Tiger cheek stone",(.545,.400,.242),.75,.08,"sandstone",0),
        ("Seal sandstone",(.365,.261,.148),.61,.30,"metal",0),
        ("Sand seal relief",(.518,.392,.225),.52,.49,"metal",0),
        ("Black bronze",(.255,.221,.174),.50,.79,"bronze",0),
        ("Old bronze trim",(.454,.349,.201),.48,.64,"metal",0),
        ("Iron black",(.147,.100,.073),.70,.35,"bronze",0),
        ("Scale bronze sandstone",(.411,.288,.151),.70,.16,"sandstone",0),
        ("Scale lip",(.512,.373,.191),.65,.20,"sandstone",0),
        ("Stone fang",(.81,.70,.52),.53,.05,"sandstone",0),
    ),customize=casting_finish)
    body = form.quadruped(rig,LEGS,TRUNK,NECK,a["Body"],a["Black bronze"],strong=1.62)
    face = form.feline(rig,a,(-1.25,0,1.997),(1.16,1.22,1.04),"Body","Tiger cheek stone",
                       "Iron black","Stone fang",ear_height=.087,gape=.066)
    detail.curled_mane(rig,a,(-1.23,2.28),reach=.84,spread=.54,flowing_crown=True)
    detail.scale_relief(rig,body,a)
    tail = form.tail_skin(rig,0,TAIL,TAIL_SIZE,a["Body"],facets=.04)
    spine_blades(rig,a)
    tail_crest(rig,a)
    chest = (-1.09,0,1.414)
    u,v = (0,-.406,0),(-.072,0,.378)
    armor(rig,a,1,"Chest",chest,u,v,form.SQUARE,.162,[],
          detail.square_fret(a,chest,u,v,.162,"Sand seal relief",paired=True),finish=FINISH,detail=.81)
    for i,(sign,side) in enumerate(form.SIDES,2):
        x = -.78 if sign == 1 else -.82
        wrist = (x-.057,sign*.435,.457)
        u,v = (-sign*.184,-.169,.009),(.028,-sign*.081,.277)
        armor(rig,a,i,"FrontShin."+side,wrist,u,v,form.SQUARE,.120,[],
              detail.square_fret(a,wrist,u,v,.120,"Sand seal relief",paired=False),finish=FINISH,detail=.78)
        shield(rig,a,"Forged tiger mask "+side,"Front."+side,(-.73,sign*.585,1.50),
               (-sign*.216,-.106,0),(-.039,-sign*.073,.219),DOME,.097,"mask",
               gate_mask(a,sign),finish=MASK,detail=.76,depth_scale=.82)
    stone = ((.335,.246,.150),(.528,.407,.262),(.109,.081,.048),.72,.18)
    return a,[body,face,tail],lambda: detail.cast_relief_bake(a,"Bi'an",
        [(body,dragon_marks,stone),(face,form.tiger_face,stone),(tail,tail_marks,stone)])


def animate(rig):
    form.animate_guardian(rig,LEGS,[len(TAIL)-1],drop=.57)
