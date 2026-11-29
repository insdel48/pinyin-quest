"""Submerged guardian carving tools. Positions use Blender's left-facing game axes."""
import math

import numpy as np
from mathutils import Vector

from common import bone_parent, cord, merge, mesh_object, simplify, skin, smooth_path, sphere, sweep
from form import curl_tip, jointed_limb, spiral_relief
from kit import animate_clips, cast_union, carved_blade, leg_names, profile, transition, violet_eye

SIDES = ((1, "L"), (-1, "R"))
LEAF = [(-.93,.48),(-.71,.79),(-.38,.69),(0,.88),(.38,.69),(.71,.79),
        (.93,.48),(.85,-.04),(.65,-.52),(.31,-.73),(0,-1),(-.31,-.73),(-.65,-.52),(-.85,-.04)]
WAVES = [
    [(-.76,.18),(-.53,.43),(-.26,.47),(-.13,.33),(-.22,.16),(-.38,.18),(-.34,.29)],
    [(.67,.22),(.46,.43),(.15,.47),(.03,.26),(.18,.09),(.37,.14),(.32,.25)],
    [(-.66,-.15),(-.35,-.10),(-.12,-.22),(.06,-.49),(.25,-.49),(.35,-.31),(.24,-.22),(.15,-.29)],
    [(-.36,-.39),(-.20,-.52),(0,-.76),(.15,-.65),(.49,-.51),(.67,-.29)],
]


def loft(name, points, sizes, material, *, normal=(0,1,0), sides=22, steps=3):
    return sweep(name, smooth_path(profile(points,sizes),steps), material,sides,normal=normal)


def blade(name, points, sizes, atlas, material, edge, normal):
    return carved_blade(name,profile(points,sizes),atlas,material,edge,normal,sides=8)


def mount(rig, joint, name, pieces, ratio=1):
    return bone_parent(simplify(merge(name,pieces),ratio),rig,joint)


def flame_lock(name, points, width, a, material, normal, *, curl=1, radius=.09):
    """A broad carved flame with several grooves in the same solid cross section."""
    controls=profile(points,[(width*.42,width*.64),(width*.49,width),
                             (width*.42,width*.91),(width*.22,width*.54)])
    # Use a smooth trunk and a separately sampled taper so a narrow tip
    # does not kink or fold over at its transition into the returning curl.
    trunk=smooth_path(controls,4)
    path=curl_tip(trunk,(-.21,0,curl),radius=radius,degrees=173,steps=9)
    return sweep(name,path,a[material],sides=14,normal=normal,
                 ripple=lambda i,t:.115*math.cos(6*t)+.04*math.cos(10*t+.085*i))


def wave_relief(x,y,z,nx,ny,nz,*,pitch=.17,depth=1):
    """Alternating incised scallops, parallel chase marks and polished lower lips."""
    row=(z+.037*np.sin(7*x)+.033*np.cos(8*y))/(pitch*.70)
    band=np.floor(row)
    u=(x+.29*y)/pitch+.5*(band%2)
    center=abs(u-np.floor(u)-.5)*2
    arc=.22+.47*center**2
    delta=row-band-arc
    cut=np.clip(1-abs(delta)*7.3,0,1)
    inset=np.clip(1-abs(delta+.14)*15,0,1)
    lip=np.clip(1-abs(delta-.175)*8,0,1)
    return np.clip(depth*(cut*.91+inset*.68),0,1),np.clip(depth*lip,0,1)


def animal_head(rig, a, origin, scale, kind, hide, edge, horn, mane, *, ruff=1):
    """Sculpt a broad fish-dragon, wedge-shaped canid or elongated dragon cranium."""
    ox,oy,oz=origin
    sx,sy,sz=scale
    def p(x,y,z):
        return (ox+sx*x,oy+sy*y,oz+sz*z)

    wolf=kind=="wolf"
    fish=kind=="fish"
    turtle=kind=="turtle"
    nose_x=-.70 if fish else -.72
    muzzle_z=-.115 if wolf else -.095
    skull_rows=[
        (nose_x,muzzle_z,.068,.088 if wolf else .171),
        (-.60,muzzle_z+.017,.083,.113 if wolf else .183),
        (-.45,-.036,.123,.150 if wolf else .217),
        (-.30,.034,.188,.207 if wolf else .246),
        (-.12,.053,.232,.236),(.07,.046,.209,.221),(.23,.005,.135,.153),
    ]
    if fish:
        skull_rows=[(x,z+.032*(1-i/6),h*(1.30 if i<3 else 1.0),w*1.19)
                    for i,(x,z,h,w) in enumerate(skull_rows)]
    elif turtle:
        skull_rows=[(x,z+.075*(1-i/7),h*(1.18 if i<5 else 1.0),w*1.06)
                    for i,(x,z,h,w) in enumerate(skull_rows)]
    parts=[loft("Sloping nasal bridge and dragon skull",[p(x,0,z) for x,z,_,_ in skull_rows],
                [(h*sz,w*sy) for _,_,h,w in skull_rows],a[hide],normal=(0,0,1),sides=29)]
    for s,_ in SIDES:
        parts.append(sphere("Sculpted jaw hinge",p(-.18,s*.178,-.045),(.194*sx,.096*sy,.121*sz),
                            a[hide],18,11,rotation=(0,.27,s*.18)))
    head=cast_union("Carved "+kind+" cranium",parts,a[hide],.012*min(scale),3650)
    bone_parent(head,rig,"Head")
    trim=[]
    if wolf:
        trim.append(sphere("Tapered canid nose",p(nose_x-.014,0,muzzle_z+.018),
                           (.049*sx,.099*sy,.041*sz),a[hide],16,10))
    else:
        for sign,_ in SIDES:
            # Two sculpted nasal lobes join the muzzle at the bridge.
            trim.append(sphere("Flared nostril plane",p(nose_x,sign*.092,muzzle_z+.060),
                      (.056*sx,.106*sy,.056*sz),a[hide],16,11,rotation=(0,-.27,sign*.23)))
            points=[p(nose_x+.029,sign*.030,muzzle_z+.057),p(nose_x-.044,sign*.064,muzzle_z+.091),
                    p(nose_x-.056,sign*.128,muzzle_z+.088),p(nose_x-.030,sign*.173,muzzle_z+.056),
                    p(nose_x+.028,sign*.180,muzzle_z+.022)]
            trim.append(cord("Worn upper rim at the flared nostril",points,.013*sz,a[edge],6,2))
    jaw_height=.050 if wolf else (-.032 if fish else 0)
    jaw=[loft("Hinged lower mandible",
              [p(x,0,z+jaw_height) for x,z in ((-.65,-.246),(-.55,-.250),(-.39,-.247),(-.22,-.209),(-.08,-.144))],
              [(h*sz,w*sy) for h,w in ((.025,.089),(.055,.133),(.063,.153),(.084,.175),(.074,.126))],
              a[hide],normal=(0,0,1),sides=22),
         sphere("Mouth shadow above the dentary",p(-.44,0,-.201),(.233*sx,.148*sy,.040*sz),
                a["Mouth interior"],20,11)]
    for s,side in SIDES:
        trim.append(sphere("Deep nostril",p(nose_x-(.057 if fish else .044),s*(.063 if wolf else (.129 if fish else .119)),muzzle_z+(.073 if not wolf else .028)),
                           ((.032 if fish else .024)*sx,.035*sy,.023*sz),a["Mouth interior"],13,8))
        eye_y=.242 if wolf else (.281 if fish else .265)
        violet_eye(rig,a,p(-.355,s*eye_y,.080),s,"Head",edge,"Mouth interior",size=.91*min(scale))
        normal=(0,s,.18)
        brow=[p(-.48,s*.135,.059),p(-.386,s*(eye_y+.025),.134),p(-.28,s*.267,.174),
              p(-.12,s*.304,.235),p(-.034,s*.297,.335)]
        trim+=blade("Swept orbital ridge",brow,[(sz*t,sz*w) for t,w in
                    ((.003,.010),(.027,.047),(.044,.062),(.032,.054),(.002,.003))],a,hide,edge,normal)
        trim+=blade("Zygomatic crest and trailing gill",
                    [p(-.50,s*.146,-.089),p(-.33,s*.240,-.052),p(-.18,s*.274,-.065),
                     p(-.068,s*.303,-.122),p(.095,s*.326,-.087)],
                    [(sz*t,sz*w) for t,w in ((.006,.010),(.025,.038),(.033,.052),(.023,.037),(.001,.002))],
                    a,hide,edge,normal)
        for i in range(4):
            x=-.566+i*.090
            y=s*((.100 if wolf else .141)+i*.012)
            size=((.145 if fish else .113) if i==0 else .041)*sz
            trim.append(loft("Exposed upper canine", [p(x,y,-.157),p(x-.015,y,-.177),
                          Vector(p(x+.022,y,-.159))+Vector((0,0,-size))],
                          [(.028*sz,.024*sz),(.019*sz,.016*sz),(.001,.001)],a[horn],sides=8,steps=2))
            if i<3:
                jaw.append(loft("Lower tooth",[p(x+.037,y*.93,-.235),p(x+.017,y*.93,-.191)],
                                [(.018*sz,.017*sz),(.001,.001)],a[horn],sides=7,steps=1))
        if wolf:
            trim+=blade("Pointed canid ear",[p(.01,s*.17,.18),p(.07,s*.24,.276),
                        p(.13,s*.27,.388),p(.104,s*.29,.488)],
                        [(sz*t,sz*w) for t,w in ((.024,.045),(.049,.090),(.026,.067),(.002,.004))],
                        a,hide,edge,normal)
        else:
            whisker=[p(-.582,s*.141,-.131),p(-.48,s*.265,-.114),p(-.30,s*.359,-.151),
                     p(-.12,s*.459,-.207),p(-.043,s*.480,-.257)]
            curls=curl_tip(profile(whisker,[(sz*t,sz*t) for t in (.022,.017,.015,.012,.009)]),
                           (0,-s*.3,1),radius=.082*sz,degrees=182,steps=5)
            trim.append(sweep("Curled maxillary barbel",curls,a[horn],8,normal=normal))
        horn_points=[p(-.10,s*.143,.181),p(-.032,s*.226,.365),p(.087,s*.260,.457),
                     p(.136,s*.283,.551),p(.062,s*.296,.657 if fish else .717)]
        if fish:
            horn_points.extend([p(-.042,s*.30,.708),p(-.151,s*.30,.671)])
        elif wolf:
            horn_points=[p(-.14,s*.147,.18),p(-.047,s*.193,.391),p(.124,s*.25,.486),
                         p(.249,s*.28,.551),p(.31,s*.29,.695),p(.414,s*.30,.771)]
        elif turtle:
            horn_points[-1]=p(.173,s*.33,.648)
            horn_points.append(p(.294,s*.326,.764))
        else:
            horn_points[-1]=p(.207,s*.314,.759)
        horn_radii=[(.071,.078),(.061,.068),(.045,.045),(.031,.032)]
        horn_radii += [(.021,.021)]*(len(horn_points)-5)
        trim+=blade("Swept ridged crown horn",horn_points,
                    [(sz*t,sz*w) for t,w in (*horn_radii,(.001,.001))],a,horn,edge,normal)
        if kind=="dragon":
            trim+=blade("Forked antler point",
                        [p(.03,s*.236,.366),p(.152,s*.301,.432),p(.236,s*.313,.561)],
                        [(sz*t,sz*w) for t,w in ((.035,.032),(.024,.022),(.001,.001))],
                        a,horn,edge,normal)
        if not wolf:
            for i in range(3):
                r=.063-.011*i
                center=p(-.448+i*.104,s*(.166+i*.025),.138+i*.039)
                trim.append(spiral_relief("Fine scroll carved above the nostril",center,
                    ((-s,0,.20),(0,s*.44,.90)),r,.010,1.18,.008*sz,a[edge]))
            trim+=blade("Sculpted flared muzzle rim",
                [p(-.723,s*.075,-.126),p(-.689,s*.185,-.137),p(-.53,s*.213,-.152),
                 p(-.38,s*.249,-.121),p(-.305,s*.268,-.159)],
                [(.004,.009),(.037*sz,.033*sz),(.021*sz,.028*sz),(.021*sz,.022*sz),(.001,.001)],
                a,hide,edge,normal)
        for j in range(3):
            trim.append(cord("Nasal bridge incision",
                [p(-.57+.08*j,s*.029,muzzle_z+.116+.04*j),
                 p(-.56+.085*j,s*.102,muzzle_z+.078+.036*j),
                 p(-.54+.085*j,s*.129,muzzle_z+.055+.026*j)],.006*sz,a[edge],5))
        locks=[]
        for tier,count in enumerate((8,6)):
            for i in range(count):
                t=i/(count-1)
                root=p(-.26+.19*t+.13*tier,s*(.173+.044*tier+.061*math.sin(t*math.pi)),
                       .277-.550*t+.065*tier)
                reach=sx*ruff*(.32+.14*math.sin(t*math.pi)+.082*tier+.039*math.cos(i*2.6))
                x,y,z=root
                spread=s*sy*(.089+.071*math.sin(t*math.pi))
                crest=sz*(.094+.039*math.cos(i*2.2)-.082*t)
                points=[root,(x+.22*reach,y+.74*spread,z+.057*sz),
                        (x+.59*reach,y+spread,z-.028*sz+.28*crest),
                        (x+reach,y+.81*spread,z+crest)]
                width=sz*(.076+.016*math.cos(i*1.53)+.006*tier)
                locks.append(flame_lock("Fluted flame curl of the cheek and crown",points,width,
                             a,mane if (i+tier)%4 else hide,normal,
                             curl=-.9 if i in (0,count-1) else 1, radius=sz*(.072+.018*math.cos(i*2))))
        mount(rig,"Head","Close layered flame mane "+side,locks,.345 if kind=="dragon" else .40)
    for i in range(4):
        y=(i-1.5)*.076
        jaw+=blade("Separate curled chin whisk",
                   [p(-.52,y,-.250),p(-.467,y*1.08,-.337),p(-.353,y*1.27,-.451 if fish else -.422),
                    p(-.260,y*1.31,-.438 if fish else -.397),p(-.262,y*1.42,-.352)],
                   [(sz*t,sz*w) for t,w in ((.016,.019),(.022,.032),(.019,.030),(.011,.015),(.001,.001))],
                   a,mane,edge,(0,-1,.1))
    mount(rig,"Head","Nares, orbital planes, horns and whiskers",trim,.56 if kind=="dragon" else .70)
    mount(rig,"Jaw","Articulated carved lower jaw",jaw,.72)
    return head


def articulated_body(rig,a,legs,body,hide,claw,*,build="wolf",beads=None):
    widths={"wolf":(.184,.212), "turtle":(.265,.281), "dragon":(.296,.282)}
    upper,haunch=widths[build]
    heavy=build!="wolf"
    parts=[body]
    for label,points in legs.items():
        hip,knee,ankle,toe=map(Vector,points)
        front=label.startswith("Front.")
        width=upper if front else haunch
        sections=[(0,0,.79,.92),(0,.22,1,1.24),(0,.48,.86,1.02),(0,.76,.61,.75),
                  (0,.94,.56,.65),(1,.065,.66,.68),(1,.24,.61,.79),(1,.50,.50,.56),
                  (1,.79,.40,.43),(1,.96,.59,.59),(2,.30,.63,.57),(2,.71,.59,.44)]
        parts.append(jointed_limb("Muscle bellies, raised carpus and tapered tendons",
                                  points,[(i,t,w*width,d*width) for i,t,w,d in sections],a[hide]))
        parts.append(sphere("Rounded shoulder or haunch",hip.lerp(knee,.25),
                            (width*1.05,width*.90,width*1.34),a[hide],16,10))
        paw_width=width*(.93 if heavy else .80)
        pad=toe+Vector((paw_width*.30,0,.005))
        foot=[sphere("Carved heel and metacarpal pad",pad,(paw_width*.77,paw_width*.88,toe.z),
                     a[hide],15,8)]
        for i in range(4):
            t=(i-1.5)/1.5
            x=toe.x-paw_width*(.45+.18*(1-abs(t)))
            y=toe.y+t*paw_width*.82
            length=paw_width*(.84 if heavy else .95)
            knuckle=[(pad.x+.035,toe.y+t*paw_width*.51,toe.z*.94),
                     (toe.x+.016,toe.y+t*paw_width*.67,toe.z*1.23),
                     (x+.027,y,toe.z*1.22),(x-length*.42,y+t*.019,toe.z*.71)]
            foot.append(loft("Individually carved toe and webbing",knuckle,
                [(paw_width*.27,toe.z*.59),(paw_width*.26,toe.z*.86),
                 (paw_width*.235,toe.z*.82),(paw_width*.18,toe.z*.54)],a[hide],sides=9,steps=2))
            foot.append(loft("Separated hooked claw",[(x-.022,y,toe.z*1.44),
                (x-length*.56,y+t*.023,toe.z*.78),(x-length,y+t*.026,.003)],
                [(paw_width*.24,toe.z*.57),(paw_width*.17,toe.z*.45),(.001,.001)],
                a[claw],sides=7,steps=2))
        if beads is not None:
            foot.extend(beads(toe,paw_width))
        mount(rig,leg_names(label)[2],"Four carved claws "+label,foot,.66 if beads else .75)
    body=cast_union("Continuous rib cage, hips and jointed limbs",parts,a[hide],
                    .020 if heavy else .015,8950 if build=="dragon" else 10600)
    def weights(v):
        label,points=min(legs.items(),key=lambda pair:
                        (v.x-pair[1][0][0])**2+(v.y-pair[1][0][1])**2)
        hip,knee,ankle,_=points
        thigh,shin,paw=leg_names(label)
        front=1-transition(-.67,.06,v.x)
        limb=(1-transition(knee[2]+.07,hip[2]+.08,v.z))*transition(.1,abs(hip[1])*.87,abs(v.y))
        if build=="dragon":
            # The belly reaches down between the short splayed legs. Use a
            # local leg envelope so lifting a knee cannot pull the belly down.
            lower_leg=v.z<knee[2]
            high,low=(knee,ankle) if lower_leg else (hip,knee)
            t=transition(low[2],high[2],v.z)
            center_x=low[0]+(high[0]-low[0])*t
            center_y=abs(low[1]+(high[1]-low[1])*t)
            limb*=1-transition(.16,.32,abs(v.x-center_x))
            limb*=transition(center_y-.25,center_y-.08,abs(v.y))
        lower=1-transition(knee[2]-.09,knee[2]+.11,v.z)
        foot=1-transition(ankle[2]-.018,ankle[2]+.08,v.z)
        return {"Chest":front*(1-limb),"Spine":(1-front)*(1-limb),
                thigh:limb*(1-lower),shin:limb*lower*(1-foot),paw:limb*lower*foot}
    return skin(body,rig,weights)


def staggered_marks(x,y,z,nx,ny,nz,*,pitch=.15,step=.10):
    """Order the incision field in nested scallops instead of random colour patches."""
    v=z/step
    row=np.floor(v)
    u=(x+.12*np.sin(y*4))/pitch+.5*(row%2)
    span=abs(u-np.floor(u)-.5)*2
    line=.26+.46*span**2
    return np.clip(1-abs(v-row-line)*15,0,1)*.8,np.clip(1-abs(v-row-line-.12)*12,0,1)*.55


def plated_ring(center,u,v,outline,height,material,name):
    center,u,v=map(Vector,(center,u,v))
    n=u.cross(v).normalized()
    rings=[
        [center+u*x*frac+v*y*frac+n*offset for x,y in outline]
        for frac,offset in ((.99,-.025),(1,0),(.94,height*.29),(.54,height*.84),(.07,height))
    ]
    ends=len(outline)
    faces=[tuple(range(ends-1,-1,-1))]
    for j in range(len(rings)-1):
        for i in range(ends):
            a=j*ends+i
            b=j*ends+(i+1)%ends
            faces.append((a,b,b+ends,a+ends))
    faces.append(tuple(range((len(rings)-1)*ends,len(rings)*ends)))
    uvs=[((x*frac+1)*.5,(y*frac+1)*.5)
         for frac in (.99,1,.94,.54,.07) for x,y in outline]
    return mesh_object(name,[p for ring in rings for p in ring],faces,material,
                       [uvs[i] for face in faces for i in face])


def bend_weights(points,names):
    centers=[Vector(p).lerp(Vector(q),.5) for p,q in zip(points,points[1:])]
    def weights(v):
        closest=sorted(((v-p).length_squared,i) for i,p in enumerate(centers))[:2]
        return {names[i]:1/(.02+d)**2 for d,i in closest}
    return weights


def animate_guardian(rig, pose, legs, *, breath, gather, roar, launch, strike, recoil, bow, down):
    rest=pose()
    animate_clips(rig,{
        "Idle":{0:rest,16:breath,31:rest,45:recoil,60:rest},
        "Roar":{0:rest,6:gather,12:roar,21:roar,27:breath,32:rest},
        "Attack":{0:rest,4:gather,7:launch,10:strike,15:recoil,20:rest},
        "Hit":{0:rest,3:recoil,7:gather,10:rest},
        "Defeat":{0:rest,8:recoil,15:gather,23:bow,31:down,36:down},
    },legs)

