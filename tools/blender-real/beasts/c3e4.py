"""Yinglong: a coiled sea dragon with filigreed bronze wings and four storm pearls."""
import math

import numpy as np

from mathutils import Vector

from common import cord, merge, mesh_object, simplify, skin, smooth_path, sphere, sweep
from kit import armor, guardian_rig, joint_chain, leg_names, rotation, transition
from materials import guardian_palette
from beasts.c3_cast import GREEN_BRONZE, bake_cast, scale_incisions
from beasts.c3_metalwork import LOCK_METAL, crowned_mane, lock_finish, remove_stock_ruff
from beasts.forms_ch3 import (LEAF, SIDES, WAVES, animal_head, animate_guardian, articulated_body,
                              bend_weights, blade, flame_lock, loft, mount)

STUDIO_SIZE=3.85
# Keep the near wing below the top of the battle camera at the normal spawn.
BATTLE_OFFSET=Vector((.42,2.24,0))
CAMERAS=[("concept",Vector((-.49,0,1.69))+BATTLE_OFFSET,-.80,.105,5.58),
         ("head",Vector((-1.10,0,2.59))+BATTLE_OFFSET,-.69,.075,1.87)]
LEGS={
    "Front.L":((-.81,.39,1.21),(-1.04,.68,.72),(-1.29,.82,.249),(-1.44,.88,.085)),
    "Front.R":((-.67,-.43,1.19),(-.54,-.76,.69),(-.48,-.93,.249),(-.66,-.96,.085)),
    "Hind.L":((.78,.40,.88),(.86,.69,.53),(1.11,.78,.234),(.97,.82,.085)),
    "Hind.R":((.72,-.39,.88),(.88,-.70,.47),(1.16,-.77,.232),(1.01,-.80,.085)),
}
CHAINS=[(leg_names(label),points) for label,points in LEGS.items()]
COIL=[(.65,.03,.85),(1.04,.09,.71),(1.49,.14,.51),(1.82,.28,.41),(1.92,.56,.38),
      (1.79,.91,.41),(1.44,1.07,.45),(.97,1.13,.45),(.56,1.03,.40),
      (.49,.77,.34),(.73,.57,.31),(1.13,.43,.37),(1.55,.31,.52),
      (1.91,.19,.79),(2.07,.13,1.12),(1.93,.12,1.44),(1.66,.16,1.61),
      (1.43,.13,1.55),(1.35,.06,1.34),(1.51,.023,1.18),(1.72,.035,1.25)]
COIL_NAMES=tuple("Coil.%02d"%i for i in range(1,len(COIL)))
NECK=[(-.52,0,1.00),(-.91,0,1.27),(-1.09,0,1.61),(-1.10,0,1.95),
      (-1.17,0,2.36),(-1.27,0,2.61)]
NECK_RADII=[(.54,.460),(.495,.455),(.391,.341),(.300,.270),(.251,.237),(.172,.164)]
WING_ROOT=(-.64,.47,1.58)
WING_ELBOW=(-.39,1.02,1.87)
WING_WRIST=(-.79,1.50,2.23)
# The two wings share one cast profile. The marked turns keep the arches in
# relief when the observer looks along the dragon's quarter rather than head-on.
WING_TIPS=[(-1.10,2.48,3.20),(-1.11,2.88,3.035),(-1.10,3.04,2.725),
           (-1.00,2.87,2.314),(-.84,2.55,1.922),(-.70,2.08,1.663)]


def wing_point(p, side):
    return Vector((p[0],side*p[1],p[2]))


HAZE=(
    ("Chest",(-.69,.411,1.08),(-.84,.62,1.41),(-.87,.73,1.68),.15),
    ("Neck",(-1.02,.282,1.82),(-.79,.43,2.17),(-.46,.52,2.43),.13),
    ("Spine",(.62,.25,1.0),(.98,.41,1.24),(1.40,.42,1.37),.149),
)
DETAILS=(
    ("Dragon bronze",(.32,.294,.209),.57,.59,"bronze",0),
    ("Gold wire",(.62,.443,.214),.38,.82,"metal",0),
    ("Gold saddle",(.47,.346,.185),.54,.69,"bronze",0),
    ("Deep sea jade",(.122,.307,.233),.45,.29,"jade",0),
    ("Worn jade",(.263,.418,.319),.48,.27,"jade",0),
    LOCK_METAL,
    ("Storm pearl",(.260,.65,.466),.22,.08,"jade",.90),
    ("Pearl engraving",(.49,.79,.58),.26,.11,"jade",.65),
)
FINISH=("Deep sea jade","Dark cast seams","Gold wire","Worn jade")
SCALE_PATCH_UV=((.06,.68),(.50,.92),(.94,.68),(.88,.24),(.50,.051),(.12,.24),(.50,.77),(.50,.40))


def skeleton(root):
    bones=[
        ("Spine",(.60,0,.82),(0,0,1.07),"Master"),
        ("Chest",(-.31,0,1.08),(-.84,0,1.50),"Spine"),
        ("Neck",(-.94,0,1.60),(-1.13,0,2.47),"Chest"),
        ("Head",(-1.29,0,2.56),(-1.91,0,2.58),"Neck"),
        ("Jaw",(-1.43,0,2.42),(-1.96,0,2.33),"Head"),
    ]
    for sign,side in SIDES:
        points=[wing_point(p,sign) for p in (WING_ROOT,WING_ELBOW,WING_WRIST)]
        bones.extend(joint_chain("Chest",["Wing."+side,"WingTip."+side],points))
    return guardian_rig(root,"Yinglong skeleton",bones+joint_chain("Spine",COIL_NAMES,COIL),CHAINS)


def thunder_pearl(a,toe,width):
    center=toe+Vector((-.124,0,.120))
    r=.172
    pieces=[sphere("Luminous water thunder pearl",center,(r,r,r),a["Storm pearl"],16,10)]
    for tilt in (-.58,.68):
        line=[]
        for i in range(24):
            t=math.tau*i/23
            v=Vector((r*math.cos(t),r*math.sin(t),.016*math.sin(4*t))).normalized()*r*1.012
            line.append(center+Vector((v.x,v.y*math.cos(tilt)-v.z*math.sin(tilt),
                                          v.y*math.sin(tilt)+v.z*math.cos(tilt))))
        pieces.append(cord("Spiralling water on pearl surface",line,.006,a["Pearl engraving"],5))
    for j in range(3):
        side=(j-1)*.085
        pieces.append(loft("Overhanging pearl grasp",
            [toe+Vector((.04,side,.053)),center+Vector((.09,side,.158)),
             center+Vector((-.026,side,.180)),center+Vector((-.14,side,.064))],
            [(.034,.034),(.030,.030),(.021,.018),(.001,.001)],a["Gold wire"],sides=7,steps=2))
    return pieces


def armor_scutes(rig,a):
    settings=[("Head",(-1.692,0,2.765),(0,-.218,0),(.173,0,.206),.078),
              ("Neck",(-1.403,0,2.177),(0,-.274,0),(.038,0,.239),.114),
              ("Chest",(-1.323,0,1.333),(0,-.452,0),(.105,0,.394),.142)]
    for s,side in SIDES:
        x,y,z=wing_point(WING_ROOT,s)
        settings.append(("Wing."+side,(x-.161,y+s*.143,z+.011),
                         (-s*.270,-.215,.048),(.037,-s*.079,.266),.114))
    for num,(joint,center,u,v,bulge) in enumerate(settings,1):
        center,u,v=map(Vector,(center,u,v))
        normal=u.cross(v).normalized()
        jade=center+normal*(bulge+.066)-v*.19
        additions=[sphere("Cabochon of polished sea jade",jade,(.085,.086,.088),
                          a["Worn jade"],14,9)]
        armor(rig,a,num,joint,center,u,v,LEAF,bulge,WAVES[:3],additions,finish=FINISH,
              detail=1 if num>=3 else .76,depth_scale=.78)


def dragon_body(rig,a):
    trunk=loft("Heavy dragon chest rising from a tightly coiled belly",
        [(-1.19,0,1.36),(-.93,0,1.21),(-.62,0,1.06),(-.19,0,.878),(.28,0,.827),(.67,.03,.843),(.99,.08,.730)],
        [(.285,.309),(.467,.516),(.525,.533),(.515,.455),(.464,.375),(.422,.357),(.303,.256)],
        a["Dragon bronze"],sides=33)
    body=articulated_body(rig,a,LEGS,trunk,"Dragon bronze","Gold wire",build="dragon",
                          beads=lambda toe,width: thunder_pearl(a,toe,width))
    neck=loft("High serpentine throat",NECK,NECK_RADII,a["Dragon bronze"],sides=34,steps=5)
    def neck_weights(v):
        t=transition(1.42,1.90,v.z)
        return {"Chest":1-t,"Neck":t}
    skin(neck,rig,neck_weights)
    details=[]
    for i in range(12):
        z=1.242+i*.102
        span=.449-(z-1.2)*.191
        band=[]
        for k in range(11):
            t=(k-5)/5
            zz=z+.059*abs(t)**1.8
            hit,pt,norm,_=neck.ray_cast((-2.3,span*t,zz),(1,0,0),distance=1.9)
            if hit and abs(norm.x)>.25:
                band.append((pt+norm*.014,.009+.011*(1-abs(t)),.017+.031*(1-abs(t))))
        if len(band)>3:
            details.append(loft("Fitted raised throat band",[p for p,_,_ in band],
                            [(w,d) for _,w,d in band],a["Gold saddle"],normal=(-1,0,0),sides=6,steps=1))
            details.append(cord("Gilded bevel at throat band",[p+Vector((-.011,0,-.026)) for p,_,_ in band],
                                .006,a["Gold wire"],5))
    skin(simplify(merge("Separate overlapping bronze throat keels",details),.53),rig,neck_weights)
    for surface,weights,bounds in ((body,lambda p: {"Chest":1-transition(-.67,.06,p.x),
                                                 "Spine":transition(-.67,.06,p.x)},
                                   (-1.06,1.04,.59,1.48)),
                                  (neck,neck_weights,(-1.44,-.69,1.46,2.51))):
        scale_mesh=raised_scales(surface,a,bounds)
        skin(scale_mesh,rig,weights)
    return body,neck


def raised_scales(surface,a,bounds):
    """Build overlapping convex scale lips aligned to the cast surface."""
    x0,x1,z0,z1=bounds
    vertices=[]
    faces=[]
    for sign,_ in SIDES:
        for row in range(round((z1-z0)/.093)+1):
            z=z0+row*.093
            for col in range(round((x1-x0)/.112)+1):
                x=x0+(col+.5*(row%2))*.112
                hit,p,n,_=surface.ray_cast((x,sign*1.55,z),(0,-sign,0),distance=1.55)
                if not hit or abs(n.y)<.63 or (x<-1 and z<1.5):
                    continue
                u=Vector((0,0,1)).cross(n).normalized()
                v=n.cross(u).normalized()
                center=len(vertices)
                for dx,dz in ((-.059,.030),(0,.048),(.059,.030),(.052,-.030),
                              (0,-.058),(-.052,-.030)):
                    vertices.append(p+u*dx+v*dz-n*.008)
                vertices.append(p-n*.006+v*.019)
                vertices.append(p+n*.027-v*.018)
                faces.extend((center+j,center+(j+1)%6,center+(6 if j<2 else 7))
                             for j in range(6))
                faces.extend(((center,center+6,center+7),(center+2,center+7,center+6)))
    loops=[SCALE_PATCH_UV[j%len(SCALE_PATCH_UV)] for face in faces for j in face]
    return mesh_object("Overlapping cast dragon scales",vertices,faces,a["Dulled metal"],loops)


def coils(rig,a):
    radii=[.33,.323,.28,.248,.226,.216,.206,.193,.174,.156,.144,.129,
           .122,.115,.104,.095,.090,.078,.065,.049,.006]
    path_sizes=[(r,r*(.92 if i<6 else 1.10)) for i,r in enumerate(radii)]
    tail=loft("Nearly ten metres of curved spine, rolled into a compact coil",
              COIL,path_sizes,a["Dragon bronze"],sides=21,steps=3)
    skin(tail,rig,bend_weights(COIL,COIL_NAMES))
    for i in range(1,len(COIL)-2):
        p=Vector(COIL[i])
        tangent=(Vector(COIL[i+1])-Vector(COIL[i-1])).normalized()
        side=tangent.cross(Vector((0,0,1))).normalized()
        z_axis=side.cross(tangent).normalized()
        r=radii[i]
        normal=z_axis
        crest=p+normal*r
        ornament=blade("Recurved raised spine tooth",[crest-tangent*.081,crest+tangent*.062+normal*.035,
            crest+tangent*.169+normal*(.061+r*.35),crest+tangent*.211+normal*(.057+r*.50)],
            [(.008,.016),(.034,.062),(.021,.033),(.001,.001)],a,"Gold saddle","Gold wire",normal)
        mount(rig,COIL_NAMES[i-1],"Separate coil spine vanes and scales",ornament,.41)
    tuft=[]
    start=Vector(COIL[-4])
    for i in range(8):
        t=i/7
        x=start.x+.12*t
        y=start.y+(t-.5)*.28
        z=start.z+.087*math.sin(t*math.pi)
        reach=.39+.105*math.cos(i*1.37)
        tuft.append(flame_lock("Layered jade flame of the water-dragon tail",
            [(x-.09,y,z),(x+.12,y-.034,z+.107),(x+.32,y-.071,z+.145),
             (x+reach,y-.081,z+.045)],.077+.014*math.sin(i*2.31),
            a,"Deep sea jade" if i%3 else "Gold saddle",(0,-1,.18),
            curl=-1 if i%3==1 else 1,radius=.089))
    mount(rig,COIL_NAMES[-4],"Carved curling tail plume",tuft,.435)
    return tail


def wing_geometry(rig,a):
    for sign,side in SIDES:
        base,elbow,wrist=[wing_point(p,sign) for p in (WING_ROOT,WING_ELBOW,WING_WRIST)]
        normal=Vector((-1,.20*sign,.07))
        arm=[base,base.lerp(elbow,.53)+Vector((-.07,0,.027)),elbow,
             elbow.lerp(wrist,.58)+Vector((.087,0,-.074)),wrist]
        arm_radii=[(.143,.143),(.122,.113),(.113,.095),(.094,.088),(.079,.077)]
        spar=[loft("Curved forged wing arm",arm,arm_radii,a["Dragon bronze"],normal=normal,sides=12)]
        spar+=blade("Long chased gilded bevel",[p+normal*.082 for p in arm],
                    [(.035,.044),(.037,.048),(.030,.039),(.022,.032),(.004,.008)],
                    a,"Gold saddle","Gold wire",normal)
        for p,radius in ((base,.121),(elbow,.118),(wrist,.101)):
            spar.append(sphere("Sculpted joint of the bronze wing",p,(radius,.78*radius,radius),
                               a["Gold saddle"],12,8))
        branch=[base.lerp(elbow,.22),base.lerp(elbow,.58)+Vector((-.11,0,.15)),
                elbow+Vector((-.21,.04*sign,.123)),elbow.lerp(wrist,.50),
                elbow.lerp(wrist,.71)+Vector((-.07,.024*sign,-.07))]
        spar+=blade("Returning cloud hook at the wing elbow",branch,
                    [(.024,.029),(.032,.039),(.028,.035),(.015,.021),(.001,.001)],
                    a,"Gold saddle","Gold wire",normal)
        mount(rig,"Wing."+side,"Hinged bronze wing arm "+side,spar,.51)

        ornaments=[sphere("Jade inlaid wrist boss",wrist+normal*.067,
                          (.073,.070,.073),a["Worn jade"],14,9)]
        rays=[]
        for i,target in enumerate(WING_TIPS):
            tip=wing_point(target,sign)
            origin=wrist.lerp(elbow,(i/5)**1.3*.46)
            lift=Vector((-.049,.071*sign,.256-.021*i))
            crest=origin.lerp(tip,.79)+lift
            lead=origin.lerp(tip,.34)+lift*.85
            reach=tip+Vector((.025,.070*sign,-.123))
            control=[origin,lead,crest,tip,reach]
            if i==0:
                control=[origin,wing_point((-.87,1.62,2.63),sign),
                         wing_point((-.98,1.88,3.015),sign),crest,tip,reach]
            radii=[(.058,.059),(.046,.051),(.039,.045),(.025,.034),(.013,.020),(.001,.001)]
            if i:
                radii.pop(2)
            prof=[(point,w,d) for point,(w,d) in zip(control,radii,strict=True)]
            path=smooth_path(prof,3)
            rays.append([Vector(p) for p,_,_ in path])
            ornaments.append(sweep("Hooked bronze arch spar",path,
                  a["Gold saddle"],sides=9,normal=normal,
                  ripple=lambda i,t:.11*math.cos(4*t)))
            ornaments.append(cord("Worn outer gilt crest",[
                 Vector(p)+normal*w*.78 for p,w,_ in path],.009,a["Gold wire"],5))
        for i,(above,below) in enumerate(zip(rays,rays[1:])):
            # Profile of the concave bridge continues into a rolled scroll at each end.
            upper=above[round((len(above)-1)*.78)]
            lower=below[round((len(below)-1)*.84)]
            middle=upper.lerp(lower,.50).lerp(wrist,.41)
            curl=[]
            for k in range(13):
                t=k/12
                bend=.46*math.sin(t*math.pi)**1.20
                curl.append(upper.lerp(lower,t).lerp(wrist,bend))
            ornaments.append(loft("Crescent arch between ribs",curl,
                 [(.022+.009*math.sin(k*math.pi/12),.021) for k in range(13)],
                 a["Gold saddle"],normal=normal,sides=8,steps=1))
            ornaments.append(cord("Polished contour of the crescent",[
                p+normal*.021 for p in curl],.009,a["Gold wire"],5))
            for end, direction in ((upper,1),(lower,-1)):
                center=end.lerp(middle,.39)
                pull=(wrist-center).normalized()
                across=normal.cross(pull).normalized()*direction
                points=[end.lerp(center,.22)]
                for j in range(18):
                    t=j/17
                    angle=t*math.tau*1.12
                    radius=(.105-i*.006)*(1-.80*t)
                    points.append(center-pull*math.cos(angle)*radius+across*math.sin(angle)*radius)
                ornaments.append(loft("Cast spiral ending the wing arch",points,
                    [(.017*(1-j/21),.018*(1-j/21)) for j in range(len(points))],
                    a["Gold wire"],normal=normal,sides=6,steps=1))
        mount(rig,"WingTip."+side,"Open scrollwork bronze wing "+side,ornaments,.485)


def yinglong_atlas(label,base,orm,normal):
    lock_finish(label,base,orm,normal)
    if label!="Dulled metal":
        return
    v,u=np.mgrid[0:1:complex(len(base)),0:1:complex(len(base))]
    radius=np.hypot((2*u-1)*.84,(2*v-1))
    stain=np.clip((radius-.73)*3.9,0,.93)
    crest=np.exp(-np.square((radius-.685)/.089))*np.clip((.88-v)*2,0,1)
    ground=np.array((.239,.353,.274))
    aged=np.array((.054,.145,.105))
    bright=np.array((.619,.497,.278))
    base[:]=ground+stain[...,None]*(aged-ground)+crest[...,None]*(bright-ground)*.66
    orm[:,:,0]=1-.25*stain
    orm[:,:,1]=.61+.16*stain-.20*crest
    orm[:,:,2]=.58-.21*stain+.18*crest


def scale_work(x,y,z,nx,ny,nz):
    return scale_incisions(x,y,z+.059*y,nx,ny,nz,pitch=.113,depth=.97)


def sculpt(rig):
    a=guardian_palette("Yinglong","bronze",size=1024,details=DETAILS,customize=yinglong_atlas)
    body,neck=dragon_body(rig,a)
    tail=coils(rig,a)
    head=animal_head(rig,a,(-1.309,0,2.657),(.98,1.29,.96),"dragon","Dragon bronze","Gold wire",
                     "Horn and talons","Gold saddle",ruff=1.18)
    remove_stock_ruff(rig)
    crowned_mane(rig,a,(-1.309,0,2.642),(1.07,1.44,1.07),
                 reach=.705,width=.084,rows=(8,6),ratio=.287)
    wing_geometry(rig,a)
    armor_scutes(rig,a)
    castings=[(body,GREEN_BRONZE,scale_work),(neck,GREEN_BRONZE,scale_work),
              (tail,GREEN_BRONZE,scale_work),(head,GREEN_BRONZE,scale_work)]
    return a,[obj for obj,_,_ in castings],lambda:bake_cast(a,"Yinglong",castings)


def animate(rig):
    def pose(*,x=0,z=0,head=0,chest=0,neck=0,jaw=0,wing=0,tail=0,feet=None):
        bones={"Master":rotation((0,1,0),0,(x,0,z)),
               "Chest":rotation((0,1,0),chest),"Neck":rotation((0,1,0),neck),
               "Head":rotation((0,0,1),head),"Jaw":rotation((0,1,0),jaw)}
        for s,side in SIDES:
            bones["Wing."+side]=rotation((1,0,0),s*wing)
            bones["WingTip."+side]=rotation((0,1,0),wing*.26)
        for i,bone in enumerate(COIL_NAMES):
            bones[bone]=rotation((0,0,1),tail*(.10+.24*math.sin(i*.59)))
        return bones,feet or {}
    animate_guardian(rig,pose,CHAINS,breath=pose(z=-.012,neck=2,wing=4,tail=6),
        gather=pose(x=.025,z=-.074,chest=-6,neck=7,wing=18,tail=-14),
        roar=pose(z=-.013,chest=8,neck=14,jaw=-34,wing=-10,tail=12),
        launch=pose(x=-.075,z=-.048,chest=9,neck=12,jaw=-18,wing=-13,tail=17),
        strike=pose(x=-.069,z=-.137,chest=-15,neck=-13,jaw=-35,wing=-21,tail=18),
        recoil=pose(x=.032,z=-.051,chest=4,neck=-7,head=-7,jaw=-8,wing=-8,tail=-8),
        bow=pose(z=-.24,chest=-13,neck=-19,head=8,wing=17,tail=11),
        down=pose(z=-.30,chest=-17,neck=-24,head=9,wing=22,tail=10))
    rig.location+=BATTLE_OFFSET
