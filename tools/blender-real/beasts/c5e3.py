"""Xuanwu, a domed obsidian tortoise encircled by a separately articulated bronze serpent."""
import math

import numpy as np

from bronze import line_distance

from mathutils import Vector

from common import cord, merge, skin, smooth_path, sphere, surface
from form import spiral_relief
from kit import SHOULDER, armor, joint_chain, violet_eye, rotation
from beasts.forms_ch5 import (animate_quadruped, casting, cloud_relief, emboss, loft, paired_legs, palette,
                              mineral_engraving, quadruped, scale_engraving, stance_body,
                              relief_bake, swatch, tapered)

STUDIO_SIZE=2.45
CAMERAS=[("concept",(-.08,0,1.235),-.52,.125,3.60)]
HAZE=[("Spine",(-.36,.70,1.26),(-.15,.82,1.54),(.10,.79,1.72),.11),
      ("Chest",(-.84,.64,1.11),(-.91,.73,1.32),(-.78,.75,1.49),.092),
      ("Snake.Head",(-1.04,.08,2.14),(-1.21,.15,2.22),(-1.42,.27,2.29),.066)]
STONE="Obsidian with baked recesses"
DETAILS=[
    swatch(STONE,(.178,.166,.183),.46,.23,"granite"),
    swatch("Glassy shell",( .094,.088,.123),.27,.26,"jade"),
    swatch("Shell facet dusk",(.119,.105,.146),.39,.23,"jade"),
    swatch("Gold in basalt",(.58,.451,.255),.48,.56,"metal"),
    swatch("Oxidized serpent scales",(.275,.329,.252),.51,.67,"metal"),
    swatch("Copper belly scutes",(.405,.323,.212),.47,.64,"metal"),
    swatch("Rust-red tongue",(.35,.117,.072),.50,.19),
    swatch("Weathered scute seam",(.186,.153,.224),.49,.22,"jade"),
    swatch("Blue obsidian plate",(.128,.141,.204),.43,.37,"jade"),
]
FINISH=("Blue obsidian plate","Glassy shell","Burnished edges","Gold in basalt")
LEGS=paired_legs(((-.87,.52,.93),(-.88,.71,.53),(-1.04,.80,.235),(-1.12,.83,.075)),
                 ((.91,.54,.90),(1.10,.72,.57),(1.12,.80,.25),(1.04,.82,.076)))
TAIL=((1.07,0,.70),(1.46,.035,.49),(1.70,.105,.63))

# The curve enters the shell at the rear, loops over the near rim, then rises in an S.
SNAKE=[
    (1.03,.28,.99),(1.238,-.18,1.144),(1.07,-.63,1.29),(.602,-.815,1.353),
    (-.017,-.796,1.395),(-.57,-.621,1.48),(-.826,-.235,1.605),(-.781,.267,1.69),
    (-.432,.60,1.745),(.066,.668,1.773),(.518,.52,1.815),(.748,.173,1.89),
    (.640,-.237,1.968),(.257,-.435,1.959),(-.153,-.407,1.912),(-.482,-.316,1.899),
    (-.636,-.084,1.997),(-.467,.104,2.179),(-.439,.114,2.392),(-.72,.037,2.43),
]
SNAKE_NAMES=[f"Snake.{i:02}" for i in range(1,len(SNAKE))]
STAR_OUTLINE=[(-.99,-.43),(-.84,.15),(-.63,.52),(-.31,.69),(0,.94),(.31,.69),
              (.63,.52),(.84,.15),(.99,-.43),(.58,-.51),(.25,-.37),(0,-.33),
              (-.25,-.37),(-.58,-.51)]
STAR_PATH=[(0,.64),(.095,.17),(.48,.00),(.11,-.055),(0,-.30),(-.11,-.055),
           (-.48,.00),(-.095,.17),(0,.64)]


def skeleton(root):
    joints=joint_chain("Spine",SNAKE_NAMES,SNAKE)
    joints += [
        ("Snake.Head",SNAKE[-1],(-1.11,.035,2.34),SNAKE_NAMES[-1]),
        ("Snake.Jaw",(-.81,.035,2.32),(-1.10,.035,2.245),"Snake.Head"),
    ]
    return quadruped(root,"Obsidian tortoise and coiled bronze serpent",LEGS,(.62,0,.85),
           (-.72,0,.90),(-.93,0,.88),(-1.23,0,.84),((-1.22,0,.77),(-1.53,0,.70)),TAIL,joints)


def shell(rig,a):
    def point(t,latitude,lift=0):
        c=math.cos(latitude)
        r=1+lift
        return Vector((.10+1.42*r*c*math.cos(t),.91*r*c*math.sin(t),
                       .77+.99*r*math.sin(latitude)-.052*math.cos(2*t)*c))
    dome=[]
    for n in range(24):
        latitude=-.04+n*1.60/23
        dome.append([point(j*math.tau/64,latitude,-.021) for j in range(64)])
    underside=[]
    for layer in ((-.18,.80),(-.12,.98),(.02,1.0)):
        lat, shrink=layer
        underside.append([Vector((.10,0,.70)).lerp(point(j*math.tau/64,lat),shrink)
                          for j in range(64)])
    scales=[surface("Continuous domed obsidian carapace",dome,a["Glassy shell"])]
    pieces=[surface("Thick lower plastron",underside,a[STONE])]
    for angle,colors in ((.023,("Shell facet dusk","Gold in basalt")),):
        pieces.append(loft("Rim of the black mountain",[point(j*math.tau/64,angle) for j in range(65)],
                      [(.037,.046)]*65,a[colors[0]],normal=(0,0,1),steps=1,sides=10))
        pieces.append(cord("Mineral line along shell edge",[point(j*math.tau/64,angle,.036) for j in range(65)],
                      .010,a[colors[1]],6))
    bands=[(.08,.56,9),(.56,1.06,7),(1.06,1.54,5)]
    for band,(lo,hi,count) in enumerate(bands):
        for i in range(count):
            center=math.tau*(i+.5*(band%2))/count
            w=.503*math.tau/count
            # Hexagonal growth boundaries are shared across each azimuthal belt.
            middle=(lo+hi)*.5
            coords=[(center-w,middle),(center-w*.64,lo-.023),(center+w*.64,lo-.023),
                    (center+w,middle),(center+w*.64,hi+.022),(center-w*.64,hi+.022)]
            rings=[]
            for ratio,lift in ((.18,.067),(.43,.085),(.73,.056),(.91,.040),(1,-.005)):
                rings.append([point(center+(t-center)*ratio,middle+(l-middle)*ratio,lift)
                              for t,l in coords])
            scute=surface("Separate faceted obsidian scute",rings,
                    a["Glassy shell" if (i+band)%4 else "Shell facet dusk"])
            scales.append(scute)
            if band < 2:
                brow=[rings[2][j] for j in (1,2,3,4)]
                pieces.append(cord("Worn bevel marking a separate shell scute",brow,.012,
                                   a["Weathered scute seam"],6))
            pieces.append(cord("Warm fault across black facet",[rings[0][i%6],rings[1][(i+1)%6],
                             rings[2][(i+1)%6],rings[3][(i+2)%6]],.004,a["Gold in basalt"],5))
    casting(rig,"Mineral seams and thick obsidian rim","Spine",pieces)
    return casting(rig,"Black obsidian shell with ridged scutes","Spine",scales)


def tortoise(rig,a):
    body=stance_body(rig,a,LEGS,(
        [(-1.11,0,.73),(-.82,0,.75),(-.43,0,.78),(0,0,.781),(.45,0,.78),(.92,0,.73),(1.16,0,.73)],
        [(.16,.35),(.37,.53),(.41,.65),(.42,.72),(.40,.67),(.31,.54),(.13,.31)]),(
        [(-.71,0,.77),(-.98,0,.83),(-1.20,0,.94),(-1.41,0,.971)],
        [(.35,.39),(.304,.320),(.261,.248),(.201,.209)]),STONE,"Horn and talons",
        anatomy="tortoise",voxel=.014,limit=10600,width=1.08,neck_blend=(.70,.92),leg_blend=(.56,.95))
    base=loft("Squared beaked turtle skull",[(-1.63,0,.853),(-1.55,0,.925),(-1.42,0,.965),
        (-1.23,0,.965),(-1.12,0,.903)],[(.052,.097),(.119,.162),(.155,.233),(.155,.210),(.08,.15)],
        a[STONE],sides=30)
    beak=loft("Hooked horn beak",[(-1.661,0,.785),(-1.632,0,.836),(-1.572,0,.881),
        (-1.43,0,.859),(-1.364,0,.852)],[(.013,.038),(.064,.123),(.076,.155),(.063,.172),
        (.047,.144)],a["Dulled metal"],sides=22)
    def skull_point(x,y,z):
        return -1.19+(x+1.19)*1.23,y*1.22,.975+(z-.975)*1.24+.041

    def lift(obj):
        for vertex in obj.data.vertices:
            x,y,z=vertex.co
            vertex.co=skull_point(x,y,z+.104+.08*max(0,-1.22-x))
        obj.data.update()
        return obj
    head=casting(rig,"Tortoise skull and upper beak","Head",[lift(base),lift(beak)])
    casting(rig,"Tortoise chin and dark mouth line","Jaw",[lift(loft("Heavy hinging mandible",
        [(-1.59,0,.770),(-1.49,0,.717),(-1.34,0,.743),(-1.20,0,.787)],
        [(.024,.08),(.073,.152),(.096,.166),(.092,.142)],a[STONE],sides=24))])
    for sign in (-1,1):
        violet_eye(rig,a,skull_point(-1.498,sign*.165,1.135),sign,"Head","Dulled metal","Mouth interior",size=1.02)
        parts=[sphere("Nostril in beak",skull_point(-1.611,sign*.065,1.043),(.024,.029,.011),a["Mouth interior"],10,7)]
        for x,y,z,r in ((-1.346,.213,1.025,.081),(-1.230,.211,.968,.057),(-1.234,.197,1.073,.046)):
            parts.append(spiral_relief("Raised rim of the carved turtle cheek",skull_point(x,sign*y,z),
                    ((sign,0,0),(0,0,1)),r*1.15,.009,1.12,.015,a["Verdigris repoussé"]))
        eyebrow=[skull_point(x,sign*y,z) for x,y,z in (
            (-1.55,.12,1.15),(-1.48,.166,1.168),(-1.418,.204,1.160),(-1.349,.203,1.143))]
        parts.append(cord("Cut stratum along the turtle brow",eyebrow,.012,a["Shell facet dusk"],7,3))
        casting(rig,"Tortoise cheek inlay","Head",parts)
        for family,(x,y,z) in (("Front",(-.94,.848,.53)),("Hind",(1.07,.79,.54))):
            side=".L" if sign==1 else ".R"
            casting(rig,"Weathered scales and cheek-like leg scroll",family+side,[
                spiral_relief("Leg scroll",(x,sign*y,z),((sign,0,0),(0,0,1)),.127,.012,1.21,.017,
                              a["Verdigris repoussé"]),
                *[cord("Layered stone joint folds",[(x-.13,sign*(y-.048),z+.062*i),(x-.02,sign*y,z+.064*i),
                    (x+.15,sign*(y-.054),z+.06*i)],.019,a[STONE],7,3) for i in range(1,5)]])
    tail=tapered("Stout tapering tortoise tail",[*TAIL,(1.82,.13,.71)],[.15,.107,.053,.001],
                 a[STONE],sides=19)
    skin(tail,rig,lambda v: {"Tail.01":1-min(1,max(0,(v.x-1.32)/.27)),
                            "Tail.02":min(1,max(0,(v.x-1.32)/.27))})
    return body,head


def serpent(rig,a):
    radii=[.049,.085,.136,.168,.191,.192,.187,.181,.175,.174,.172,.170,.167,.164,.155,.148,.134,.121,.106,.101]
    path=smooth_path([(Vector(p),r,r*.82) for p,r in zip(SNAKE,radii,strict=True)],5)
    bronze=a["Oxidized serpent scales"]
    tangents=[]
    rings=[]
    up=Vector((0,0,1))
    sides=36
    for i,(p,w,d) in enumerate(path):
        tangent=(Vector(path[min(i+1,len(path)-1)][0])-Vector(path[max(i-1,0)][0])).normalized()
        # Transport the cross-section normal so the climbing turns do not suddenly twist.
        up=(up-tangent*up.dot(tangent)).normalized()
        projected=Vector((0,0,1))-tangent*tangent.z
        if projected.length > .3 and up.dot(projected) > 0:
            up=up.lerp(projected.normalized(),.12).normalized()
        p=Vector(p)
        across=tangent.cross(up)
        tangents.append((p,w,d,up.copy(),across))
        row=[]
        for j in range(sides):
            angle=math.tau*j/sides
            # Stagger the high points of adjacent rows around the tube.
            grain=1+.013*math.cos(7*angle+math.pi*(i%2))*math.cos(math.pi*i/2)**2
            row.append(p+grain*(w*math.cos(angle)*up+d*math.sin(angle)*across))
        rings.append(row)
    body=surface("Deforming continuous bronze serpent",rings,bronze)
    lengths=[0]
    for j in range(1,len(path)):
        lengths.append(lengths[-1]+(Vector(path[j][0])-Vector(path[j-1][0])).length)
    layer=body.data.uv_layers.active
    for poly in body.data.polygons:
        for loop in poly.loop_indices:
            layer.data[loop].uv.y=lengths[body.data.loops[loop].vertex_index//sides]/lengths[-1]

    def weights(v):
        station=min(range(len(path)),key=lambda i:(v-tangents[i][0]).length_squared)
        t=station/5-.5
        first=max(0,min(len(SNAKE_NAMES)-1,math.floor(t)))
        second=max(0,min(len(SNAKE_NAMES)-1,math.floor(t)+1))
        mix=t%1
        if first==second:
            return {SNAKE_NAMES[first]:1}
        return {SNAKE_NAMES[first]:1-mix,SNAKE_NAMES[second]:mix}
    skin(body,rig,weights)
    pieces=[]
    for start in range(12,len(path)-6,17):
        def point(j,angle):
            p,w,d,normal,across=tangents[start+j]
            return p+normal*(w+.011)*math.cos(angle)+across*(d+.011)*math.sin(angle)
        # The two raised edges and repeated angular scrolls form a single gilt ferrule.
        for j in (0,3):
            rail=[point(j,math.tau*k/20) for k in range(21)]
            pieces.append(cord("Gilt edge of a serpent collar",rail,.007,a["Gold in basalt"],5))
        for j in range(7):
            angle=j*math.tau/7
            scroll=[point(k,angle+t) for k,t in ((0,.04),(2,.04),(2,.69),(1,.69),(1,.30))]
            pieces.append(cord("Square-key inlay around the collar",scroll,.008,a["Burnished edges"],5))
    skin(merge("Serpent inlay follows the entire curve",pieces),rig,weights)
    x,y,z=SNAKE[-1]
    face=loft("Triangular serpent skull and flattened snout",
         [(-1.106,y,2.339),(-1.048,y,2.360),(-.946,y,2.394),(-.825,y,2.418),(-.705,y,2.423),
          (-.65,y,2.418)],[(.042,.063),(.061,.084),(.072,.094),(.089,.112),(.076,.100),(.062,.078)],
         a["Copper belly scutes"],sides=24)
    head=[face]
    jaw=[loft("Lower serpent jaw",[(-1.094,y,2.271),(-.998,y,2.234),(-.893,y,2.262),(-.780,y,2.349)],
                  [(.026,.051),(.037,.072),(.038,.085),(.052,.089)],a["Oxidized serpent scales"],sides=19),
         sphere("Hollow serpent mouth",(-.958,y,2.290),(.116,.073,.021),a["Mouth interior"],20,10)]
    for sign in (-1,1):
        outward=y+sign*.085
        violet_eye(rig,a,(-.950,outward+sign*.017,2.402),sign,"Snake.Head","Burnished edges","Mouth interior",size=.59)
        head += [cord("Gilded sweeping serpent brow",[
                    (-1.028,outward-sign*.020,2.402),(-.947,outward+sign*.028,2.443),
                    (-.85,outward+sign*.043,2.486),(-.776,outward+sign*.023,2.469),
                    (-.746,outward+sign*.013,2.495)],.018,a["Gold in basalt"],6,3),
                 tapered("Short hinged serpent fang",[(-1.039,outward,2.311),(-1.046,outward,2.273),
                  (-1.028,outward,2.250)],[.017,.012,.0015],a["Horn and talons"]),
                 sphere("Serpent nostril",(-1.081,y+sign*.049,2.367),(.013,.013,.007),a["Mouth interior"],10,8),
                 spiral_relief("Temple scroll",(-.835,outward+sign*.035,2.386),
                     ((sign,0,0),(0,0,1)),.054,.009,1.25,.008,a["Verdigris repoussé"])]
        jaw.append(tapered("Forked serpent tongue",[(-1.034,y,2.278),(-1.174,y,2.248),
                   (-1.267,y+sign*.018,2.254),(-1.355,y+sign*.055,2.228)],
                   [.020,.012,.006,.001],a["Rust-red tongue"],sides=8))
    casting(rig,"Serpent wedge head and fangs","Snake.Head",head)
    casting(rig,"Open serpent jaw and forked tongue","Snake.Jaw",jaw)


def sculpt(rig):
    a=palette("Xuanwu obsidian and bronze",DETAILS,{
        STONE:("obsidian",4,3),"Glassy shell":("obsidian",3,2),"Shell facet dusk":("obsidian",2,3),
        "Oxidized serpent scales":("serpent",16,63),"Blue obsidian plate":("obsidian",2,2)},size=1792)
    body,head=tortoise(rig,a)
    carapace=shell(rig,a)
    serpent(rig,a)
    stars=[STAR_PATH,[(-.68,-.13),(-.54,.23),(-.29,.36)],[(.28,.37),(.54,.24),(.70,-.15)],
           [(-.54,.16),(-.60,.23),(-.54,.30),(-.48,.23),(-.54,.16)],
           [(.54,.17),(.48,.24),(.54,.31),(.60,.24),(.54,.17)],
           [(-.58,-.36),(-.34,-.46),(-.15,-.42)],[(.14,-.42),(.34,-.46),(.57,-.36)]]
    armor(rig,a,1,"Spine",(-.962,0,1.40),(0,-.666,0),(.217,0,.266),STAR_OUTLINE,.126,
          stars,finish=FINISH,detail=.81,fissure=True)
    for index,sign,side in ((2,1,"L"),(3,-1,"R")):
        armor(rig,a,index,"Front."+side,(-.844,sign*.732,1.018),(-sign*.364,0,0),
              (.06,-sign*.16,.277),SHOULDER,.133,stars,finish=FINISH,detail=.81,fissure=True)
    def turtle_casting(x,y,z,nx,ny,nz):
        grooves,edges=scale_engraving(x,y,z,nx,ny,nz,size=.103,strength=.62)
        scroll,rim=cloud_relief(x,y,z,nx,ny,nz)
        return np.maximum(grooves,.93*scroll),np.maximum(edges,.89*rim)

    def skull_engraving(x,y,z,nx,ny,nz):
        grooves,edges=scale_engraving(x,y,z,nx,ny,nz,size=.064,strength=.75)
        vein,light=mineral_engraving(x,y,z,nx,ny,nz)
        cheek=np.clip(abs(ny)*1.32,0,1)
        p=np.mod((x+.14*z)/.208,1)
        q=np.mod(z/.183,1)
        distance=line_distance(p,q,[(.07,.17),(.72,.13),(.83,.39),(.69,.72),
                                    (.27,.81),(.18,.54),(.34,.31),(.59,.41),(.55,.58)])
        inlay=np.exp(-(distance/.054)**2)
        bevel=np.exp(-((distance-.091)/.043)**2)
        return .7*vein+.61*grooves+.72*cheek*inlay,.47*light+.68*edges+.83*cheek*bevel

    def shell_engraving(x,y,z,nx,ny,nz):
        angle=np.arctan2(y/.91,(x-.1)/1.42)
        u=np.mod(angle*9/math.tau,1)
        v=np.mod((z+.036*np.sin(angle*13))/.188,1)
        distance=line_distance(u,v,[(.08,.18),(.24,.39),(.47,.29),(.63,.55),(.94,.66)])
        groove,lip=mineral_engraving(x,y,z,nx,ny,nz)
        return .70*groove+.62*np.exp(-(distance/.073)**2),lip+.91*np.exp(-((distance-.095)/.042)**2)

    bronze=((.214,.201,.158),(.47,.407,.266),(.078,.140,.104),.53,.56)
    obsidian=((.083,.077,.112),(.298,.275,.351),(.048,.040,.067),.39,.19)
    emboss(body,turtle_casting,.007)
    return relief_bake(a,"Xuanwu cast relief",[
        (body,bronze,turtle_casting),(head,bronze,skull_engraving),(carapace,obsidian,shell_engraving),
    ])


def animate(rig):
    def coil(effort):
        bends={bone:rotation((0,0,1) if i<10 else (0,1,0),
                  effort*((-1)**(i//3))*(.8 if i<15 else 5.5)) for i,bone in enumerate(SNAKE_NAMES)}
        bends["Snake.Head"]=rotation((0,1,0),effort*12)
        bends["Snake.Jaw"]=rotation((0,1,0),-max(0,effort)*28)
        return bends
    animate_quadruped(rig,LEGS,
        attack=dict(shift=(-.15,0,-.081),chest=-7,neck=-9,head=4,jaw=-4,tail=-12,effort=1,
                    feet={"Front.R":(-.25,.04,.18)}),
        down=dict(shift=(.055,0,-.29),chest=-8,neck=-12,head=-6,jaw=-5,tail=-5,effort=-1,
                  feet={"Front.R":(-.10,.04,.015),"Front.L":(-.12,-.018,.018)}),
        roar=dict(chest=8,neck=10,head=9,jaw=-19,tail=-9,effort=.8),special=coil)
