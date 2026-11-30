"""Qilin, a dragon-headed bronze deer with gilt scales and thunder at its hooves."""
import math

import numpy as np

from common import bone_parent, cord, skin, smooth_path, sphere, sweep
from form import spiral_relief
from kit import armor, cast_union, rotation, violet_eye
from beasts.forms_ch5 import (animate_quadruped, casting, emboss, flame_lock, locks, loft, paired_legs,
                              palette, quadruped, relief_bake, scale_engraving, stance_body,
                              swatch, tapered)

STUDIO_SIZE=2.35
CAMERAS=[("concept",(.12,0,1.23),-.61,.08,3.66)]
HAZE=[("Neck",(-.81,.32,1.65),(-.63,.43,1.86),(-.44,.43,2.03),.055),
      ("Chest",(-.98,.32,1.14),(-.91,.41,1.30),(-.80,.49,1.54),.055)]
CAST="Gilt bronze scales with baked recesses"
DETAILS=[
    swatch(CAST,(.51,.337,.193),.52,.67,"bronze"),
    swatch("Honey bronze",(.34,.265,.173),.51,.73),
    swatch("Bronze cloud lip",(.53,.397,.228),.40,.75),
    swatch("Inlaid amber",(.58,.465,.285),.41,.72),
    swatch("Corroded scale plate",(.192,.271,.219),.54,.57,"bronze"),
    swatch("Weathered flame crest",(.408,.303,.185),.48,.69,"metal"),
    swatch("Tail-root bronze scales",(.306,.259,.186),.53,.64,"metal"),
    swatch("Cast bronze toe",(.46,.352,.235),.44,.69,"bronze"),
    swatch("Gold static",(.91,.58,.21),.43,.31,"glow",.77),
    swatch("Violet static",(.48,.22,.75),.36,.29,"glow",.85),
]
FINISH=("Corroded scale plate","Dark cast seams","Bronze cloud lip","Inlaid amber")
LEGS=paired_legs(((-.66,.291,1.32),(-.57,.33,.80),(-.75,.34,.24),(-.81,.34,.074)),
                 ((.76,.273,1.37),(.63,.278,.86),(1.03,.30,.46),(1.08,.31,.074)))
TAIL=((.96,0,1.50),(1.32,0,1.49),(1.62,.035,1.71))
TRUNK=(
    [(-1.00,0,1.29),(-.79,0,1.35),(-.54,0,1.36),(-.23,0,1.39),(.08,0,1.40),
     (.39,0,1.425),(.67,0,1.41),(.91,0,1.39),(1.09,0,1.47)],
    [(.23,.225),(.371,.343),(.352,.329),(.287,.282),(.226,.246),(.303,.297),(.358,.33),
     (.267,.278),(.118,.126)])
CLOUD=[(-.77,-.51),(-.77,.39),(-.50,.39),(-.50,.62),(.18,.62),(.18,-.26),
       (-.48,-.26),(-.48,.12),(-.12,.12)]
PLATE=[(-1,-.58),(-1,.57),(-.82,.57),(-.71,.82),(.43,.82),(.61,.60),(.88,.60),
       (.88,-.38),(.62,-.38),(.48,-.66),(.02,-.98),(-.40,-.77),(-.75,-.77)]
NECK_SHIELD=[(-.90,-.59),(-.90,.27),(-.72,.38),(-.72,.68),(-.44,.88),(.18,.88),(.18,.62),
             (.68,.62),(.93,.41),(.93,-.27),(.61,-.27),(.61,-.62),(.22,-.82),(-.55,-.82)]


def skeleton(root):
    return quadruped(root,"Qilin with hooked thunder horn",LEGS,(.72,0,1.395),(-.66,0,1.36),
          (-.78,0,1.54),(-1.03,0,1.92),((-1.14,0,1.82),(-1.49,0,1.77)),TAIL,
          (("Cloud.L",(-.54,.34,1.66),(-.23,.42,1.91),"Chest"),
           ("Cloud.R",(-.54,-.34,1.66),(-.23,-.42,1.91),"Chest")))


def dragon_head(rig,a):
    bronze=a["Honey bronze"]
    dark=a["Mouth interior"]
    upper=loft("Dragon muzzle and cranial wedge",
         [(-1.66,0,1.847),(-1.58,0,1.892),(-1.45,0,1.902),(-1.30,0,1.960),
          (-1.17,0,1.985),(-1.03,0,1.985),(-.88,0,1.940)],
         [(.043,.102),(.083,.139),(.096,.147),(.152,.177),(.172,.205),(.146,.175),(.09,.112)],
         bronze,sides=30)
    forms=[upper]
    jaw_parts=[loft("Hinged lower dragon jaw",
        [(-1.60,0,1.764),(-1.46,0,1.742),(-1.32,0,1.747),(-1.13,0,1.799)],
        [(.033,.104),(.051,.123),(.072,.146),(.092,.159)],bronze),
        sphere("Mouth shadow",(-1.441,0,1.791),(.175,.132,.029),dark,19,9)]
    for sign in (-1,1):
        forms += [sphere("Dragons' upper lip",(-1.51,sign*.092,1.841),(.139,.098,.053),bronze,22,12),
                  sphere("Orbital wall",(-1.260,sign*.133,1.933),(.190,.101,.111),bronze,22,12)]
        soul=[sphere("Cut nostril",(-1.624,sign*.074,1.894),(.022,.042,.015),dark,14,8),
              cord("Rolled bridge over nose",[(-1.635,sign*.105,1.909),(-1.585,sign*.131,1.948),
                    (-1.46,sign*.139,1.976),(-1.39,sign*.116,2.001)],.019,a["Inlaid amber"],7,3)]
        soul+=locks("Curled bronze whisker",[(-1.60,sign*.118,1.833),(-1.50,sign*.202,1.826),
             (-1.32,sign*.241,1.870),(-1.20,sign*.265,1.899)],.036,
             (a["Corroded scale plate"],a["Bronze cloud lip"]),normal=(0,sign,0),
             curl=.054,turn=(0,0,1))
        soul+=locks("Dragon flared pointed ear",[(-1.14,sign*.139,2.027),(-1.03,sign*.225,2.067),
                   (-.95,sign*.270,2.121),(-.86,sign*.312,2.18)],.059,
                   (bronze,a["Inlaid amber"]),normal=(0,sign,.22),curl=.021,degrees=53)
        for index in range(3):
            ox=.054*index
            oz=.045*index
            soul+=locks("Short gilt flare along dragon cheek",[
                (-1.46+ox,sign*(.151+.008*index),1.883+oz),
                (-1.32+ox,sign*(.194+.016*index),1.901+oz),
                (-1.22+ox,sign*(.226+.017*index),1.873+oz),
                (-1.141+ox,sign*(.221+.016*index),1.913+oz)],.029,
                (a["Corroded scale plate"],a["Bronze cloud lip"]),normal=(0,sign,.08),
                curl=.032+.006*index,turn=(0,0,1),degrees=119)
        soul.append(tapered("Visible gilded canine",[(-1.511,sign*.127,1.833),
               (-1.547,sign*.141,1.758),(-1.515,sign*.141,1.727)],
               [.035,.022,.001],a["Inlaid amber"]))
        casting(rig,"Dragon nostril, ear rim, tusk and whisker","Head",soul)
    head=cast_union("Dragon skull with raised snout and cheekbones",forms,bronze,.009,3900)
    bone_parent(head,rig,"Head")
    casting(rig,"Dragon mandible and two curling barbels","Jaw",jaw_parts)
    for sign in (-1,1):
        violet_eye(rig,a,(-1.365,sign*.195,1.992),sign,"Head","Bronze cloud lip","Mouth interior",size=1.05)
        cheek=spiral_relief("Gilt cheek whorl",(-1.178,sign*.239,1.913),((sign,0,0),(0,0,1)),
                            .105,.014,1.22,.015,a["Corroded scale plate"])
        bone_parent(cheek,rig,"Head")
    horn=[(-1.374,0,2.067),(-1.437,0,2.155),(-1.479,0,2.251),
          (-1.486,0,2.355),(-1.464,.012,2.479),(-1.408,.026,2.546)]
    casting(rig,"Single curved thunder horn","Head",[
        tapered("Segmented horn",horn,[.119,.099,.074,.052,.026,.002],a["Honey bronze"],sides=24,steps=5),
        cord("Gilt horn inlay",[(-1.454,-.061,2.136),(-1.490,-.061,2.205),(-1.524,-.045,2.279),
                    (-1.506,-.032,2.375),(-1.477,-.018,2.470),horn[-1]],.008,a["Inlaid amber"],7,3)])
    for i,(x,y,z) in enumerate(horn[:-2]):
        radius=(.111,.091,.071,.049)[i]
        ring=[(x+radius*.74*math.cos(t),y+radius*math.sin(t),z+.035+.019*math.cos(t))
              for t in (math.tau*k/20 for k in range(21))]
        bone_parent(cord("Cast horn collar",ring,.008,a["Inlaid amber"],6),rig,"Head")

    return head


def carved_flame(a, name, points, size, normal):
    """Round the cast root and taper the hooked end to a narrow, fluted point."""
    thickness=(.74,.97,.80,.54,.33,.14,.022)
    width=(.78,1,.87,.66,.43,.21,.022)
    path=smooth_path([(p,size*d,size*w) for p,d,w in zip(points,thickness,width,strict=True)],3)
    return sweep(name,path,a["Honey bronze"],16,normal=normal,
                 ripple=lambda i,t:.24*math.cos(4*t+.42*math.sin(i*.40))+.06*math.sin(8*t+.41*i))


def polished_tips(points):
    """Put the brightest wear at the hooks, leaving the cast valleys dark."""
    def finish(x,y,z,nx,ny,nz):
        sheen=np.zeros_like(x)
        for px,py,pz,radius in points:
            distance=(x-px)**2+(y-py)**2+(z-pz)**2
            np.maximum(sheen,np.exp(-distance/radius**2),out=sheen)
        return 0,.87*sheen
    return finish


def mane(rig,a):
    groups={bone:([],[]) for bone in ("Head","Neck","Jaw")}

    def add(bone,points,size,normal):
        pieces,tips=groups[bone]
        pieces.append(carved_flame(a,"Tapered mane curl",points,size,normal))
        tips.append((*points[5],.071 if bone!="Jaw" else .035))

    for sign in (-1,1):
        # Spread the roots down the skull and neck. Stagger the exposed tips in
        # height and depth so the side view shows individual hooks in each tier.
        for tier in range(3):
            for index in range(6):
                t=index/5
                x=-1.226+.20*t+.094*tier
                y=.118+.046*t+.060*tier
                z=2.273-.483*t-.041*tier+.017*math.sin(index*1.94+tier)
                reach=.31+.168*math.sin(math.pi*t)+.089*tier+.066*math.cos(index*2.7+tier)
                rise=.078+.104*math.sin(index*1.92+tier)**2
                dip=.035+.065*t+.032*math.sin(index*2.8+tier)
                outward=.051+.025*math.cos(index*1.4+tier)
                points=[
                    (x,sign*y,z),
                    (x+.19*reach,sign*(y+.039),z+.060-.030*t),
                    (x+.45*reach,sign*(y+.077),z+.052-dip),
                    (x+.72*reach,sign*(y+.094),z-.018-dip),
                    (x+.96*reach,sign*(y+.078+outward),z-.009-dip+rise*.40),
                    (x+reach,sign*(y+.064+outward),z+rise*.84-dip*.68),
                    (x+reach-.070-.028*tier,sign*(y+.067+outward),z+rise-dip*.27),
                ]
                add("Head" if tier==0 or index<2 else "Neck",points,
                    .044+.013*math.sin(math.pi*t)+.005*tier,(0,sign,.24))
        for i in range(3):
            x,y,z=-1.191+.069*i,sign*(.058+.049*i),2.205+.031*i
            add("Head",[(x,y,z),(x+.058,y+sign*.04,z+.089),
                (x+.124,y+sign*.123,z+.135),(x+.204,y+sign*.140,z+.095),
                (x+.303,y+sign*.130,z+.10),(x+.351,y+sign*.114,z+.164),
                (x+.308,y+sign*.109,z+.225-.021*i)],.045-.004*i,(0,sign,.36))

        for i in range(4):
            x=-1.146+.039*i
            y=sign*(.225+.014*i)
            z=1.926-.081*i
            add("Neck",[(x,y,z),(x+.021,y+sign*.050,z-.043),
                (x+.094,y+sign*.083,z-.083),(x+.159,y+sign*.099,z-.069),
                (x+.192,y+sign*.105,z-.021),(x+.160,y+sign*.115,z+.024),
                (x+.110,y+sign*.120,z+.018)],.032+.003*(i%2),(0,sign,.13))
        for i,length in enumerate((.164,.115,.141,.092)):
            x,y,z=-1.55+.089*i,sign*(.050+.036*i),1.748+.011*i
            add("Jaw",[(x,y,z),(x-.026,y+sign*.025,z-.39*length),
                (x-.039,y+sign*.041,z-.78*length),(x-.010,y+sign*.059,z-length),
                (x+.039,y+sign*.071,z-.98*length),(x+.055,y+sign*.076,z-.77*length),
                (x+.036,y+sign*.079,z-.64*length)],.025+.006*(i%2),(-.42,sign,.20))

        side="L" if sign==1 else "R"
        clouds=[]
        for i in range(5):
            x=-.58+.066*i
            y=sign*(.32+.029*i)
            z=1.63+.031*i
            clouds.append(flame_lock("Recurved crest over the shoulder",
                [(x,y,z),(x+.07,y+sign*.063,z+.053),(x+.16,y+sign*.104,z+.107),
                 (x+.228,y+sign*.089,z+.123)],.086-i*.009,a["Weathered flame crest"],
                normal=(0,sign,.35),curl=.058+.008*(i%3),turn=(-.30,-sign*.16,1),degrees=151))
        casting(rig,"Five gilded cloud crests on shoulder","Cloud."+side,clouds,.62)
    return [(casting(rig,f"Layered carved {bone.lower()} mane",bone,pieces,.405),polished_tips(tips))
            for bone,(pieces,tips) in groups.items()]


def flank_relief(rig,a):
    for sign in (-1,1):
        casting(rig,"Three cast cloud scrolls on the haunch","Spine",[
            spiral_relief("Quiet gilt relief on curved haunch",(.67+.066*i,sign*(.328-.025*i),1.48-.101*i),
                          ((sign,0,0),(0,0,1)),.092-.019*i,.009,1.24,.011,
                          a["Bronze cloud lip"] if i==0 else a["Corroded scale plate"])
            for i in range(3)])


def tail(rig,a):
    shaft=tapered("Rising scaled tail",[*TAIL,(1.76,.089,1.91)],[.132,.105,.071,.038],
                  a["Tail-root bronze scales"],sides=20)
    skin(shaft,rig,lambda v: {"Tail.01":1-min(1,max(0,(v.x-1.10)/.39)),
                             "Tail.02":min(1,max(0,(v.x-1.10)/.39))})
    profiles=[
        (.082,[(1.60,.022,1.71),(1.76,-.034,1.81),(1.89,-.084,1.96),(1.94,-.112,2.086),
               (1.87,-.118,2.201),(1.74,-.120,2.224),(1.67,-.113,2.137)]),
        (.067,[(1.68,.110,1.76),(1.89,.114,1.88),(2.020,.102,2.04),(2.064,.105,2.20),
               (2.010,.099,2.301),(1.901,.093,2.334),(1.828,.086,2.270)]),
        (.062,[(1.68,-.099,1.80),(1.748,-.147,1.94),(1.687,-.183,2.050),(1.563,-.191,2.079),
               (1.450,-.185,2.049),(1.406,-.177,1.992),(1.451,-.159,1.934)]),
        (.053,[(1.77,.126,1.95),(1.826,.164,2.087),(1.778,.174,2.216),(1.655,.159,2.274),
               (1.538,.145,2.301),(1.499,.126,2.369),(1.543,.108,2.420)]),
        (.056,[(1.817,-.034,2.004),(1.941,-.065,2.117),(1.974,-.083,2.266),(1.904,-.082,2.390),
               (1.798,-.071,2.434),(1.712,-.063,2.408),(1.677,-.051,2.355)]),
        (.054,[(1.69,-.012,1.775),(1.80,-.085,1.826),(1.918,-.178,1.883),(2.031,-.195,1.990),
               (2.072,-.193,2.090),(2.031,-.181,2.153),(1.959,-.169,2.147)]),
        (.046,[(1.86,.059,1.943),(1.982,.131,2.010),(2.097,.185,2.079),(2.150,.207,2.175),
               (2.119,.196,2.252),(2.063,.176,2.291),(1.998,.151,2.279)]),
        (.044,[(1.68,.023,1.773),(1.61,-.027,1.843),(1.508,-.089,1.881),(1.416,-.113,1.860),
               (1.373,-.110,1.800),(1.398,-.096,1.753),(1.447,-.082,1.745)]),
    ]
    pieces=[carved_flame(a,"Separate gilded tail hook",points,width,(0,-1,.17))
            for width,points in profiles]
    tips=[(*points[5],.071) for _,points in profiles]
    return casting(rig,"Eight gilded flame curls","Tail.02",pieces,.51),polished_tips(tips)


def sparks(rig,a):
    for label,points in LEGS.items():
        x,y,_=points[-1]
        parts=[]
        for tier in range(3):
            rings=[]
            for j in range(11):
                t=(j/10)*math.tau*.74+tier*1.38
                r=.113+.013*(j%2)+tier*.004
                rings.append((x+.045+r*math.cos(t),y+r*.85*math.sin(t),.162+.035*tier+.018*(j%2)))
            parts.append(cord("Forked gold and purple foot lightning",rings,.006,
                         a["Gold static" if tier%2 else "Violet static"],5))
            p=rings[5]
            parts.append(cord("Lightning branch",[p,(p[0]-.034,p[1]-.013,p[2]+.030),
                         (p[0]-.038,p[1]+.012,p[2]+.048)],.004,a["Gold static"],5))
        bone="FrontPaw." if label.startswith("Front") else "HindPaw."
        casting(rig,"Gilt thunder arcs at the fetlock",bone+label[-1],parts)


def sculpt(rig):
    a=palette("Qilin inlaid bronze",DETAILS,{"Weathered flame crest":("flame",6,2),
        "Tail-root bronze scales":("scale",9,12)})
    body=stance_body(rig,a,LEGS,TRUNK,(
        [(-.66,0,1.27),(-.79,0,1.48),(-.817,0,1.66),(-.92,0,1.84),(-1.03,0,1.97)],
        [(.238,.242),(.275,.269),(.244,.213),(.166,.152),(.124,.122)]),
        CAST,"Cast bronze toe",width=1.28,limit=10500,hoof_rims="Inlaid amber")
    head=dragon_head(rig,a)
    mantle=mane(rig,a)
    flank_relief(rig,a)
    finial=tail(rig,a)
    sparks(rig,a)
    armor(rig,a,1,"Neck",(-.988,-.229,1.707),(.223,0,-.053),(-.156,-.014,.308),NECK_SHIELD,.090,
          [CLOUD,[(-x,-y) for x,y in CLOUD]],finish=FINISH,fissure=True)
    armor(rig,a,2,"Chest",(-.976,0,1.269),(0,-.337,0),(-.093,0,.322),PLATE,.165,
          [CLOUD,[(-x,y) for x,y in CLOUD],[(0,.50),(0,-.73)]],finish=FINISH,fissure=True)
    armor(rig,a,3,"Front.R",(-.607,-.455,1.394),(.286,0,-.015),(-.054,0,.296),PLATE,.102,
          [CLOUD,[(-x,-y) for x,y in CLOUD]],finish=FINISH,fissure=True)
    def dragon_scales(x,y,z,nx,ny,nz):
        return scale_engraving(x,y,z,nx,ny,nz,size=.071,strength=1.18)

    emboss(body,dragon_scales,.004)
    gold=((.359,.274,.167),(.65,.487,.275),(.127,.170,.130),.48,.65)
    purple_gold=((.285,.198,.227),(.701,.497,.271),(.108,.078,.135),.52,.64)
    tail_gold=((.413,.301,.155),(.745,.562,.311),(.162,.096,.084),.49,.68)
    tail_mesh,tail_wear=finial
    return relief_bake(a,"Qilin engraved bronze",[
        (body,gold,dragon_scales),(head,gold,None),
        *((mesh,purple_gold,wear) for mesh,wear in mantle),
        (tail_mesh,tail_gold,tail_wear),
    ],tile=672)


def animate(rig):
    def shoulders(effort):
        return {f"Cloud.{s}":rotation((1,0,0),sign*effort*19) for s,sign in (("L",1),("R",-1))}
    animate_quadruped(rig,LEGS,
        attack=dict(shift=(-.20,0,-.13),chest=-13,neck=-24,head=-13,jaw=-18,tail=-16,effort=1,
                    feet={"Front.R":(-.35,0,.20)}),
        down=dict(shift=(.035,0,-.52),chest=-16,neck=-26,head=-22,jaw=-4,tail=-16,effort=-1,
                  feet={"Front.R":(-.12,0,.031),"Front.L":(-.10,0,.023)}),
        roar=dict(shift=(.03,0,-.01),chest=9,neck=19,head=11,jaw=-27,tail=-11,effort=.8),
        special=shoulders)
