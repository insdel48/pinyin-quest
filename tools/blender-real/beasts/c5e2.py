"""Qilin, a dragon-headed bronze deer with gilt scales and thunder at its hooves."""
import math

from mathutils import Vector

from common import bone_parent, cord, skin, smooth_path, sphere, sweep
from form import spiral_relief
from kit import armor, cast_union, rotation, violet_eye
from beasts.forms_ch5 import (animate_quadruped, casting, flame_lock, locks, loft, paired_legs,
                              palette, quadruped, scale_engraving, stance_body,
                              surface_bake, swatch, tapered)

STUDIO_SIZE=2.35
CAMERAS=[("concept",(.12,0,1.23),-.61,.08,3.66)]
HAZE=[("Neck",(-.81,.32,1.65),(-.63,.43,1.86),(-.44,.43,2.03),.055),
      ("Chest",(-.98,.32,1.14),(-.91,.41,1.30),(-.80,.49,1.54),.055)]
CAST="Gilt bronze scales with baked recesses"
DETAILS=[
    swatch(CAST,(.51,.337,.193),.52,.67,"bronze"),
    swatch("Honey bronze",(.34,.265,.173),.51,.73),
    swatch("Deep gilt bronze",(.204,.179,.146),.56,.62),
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
        jaw_parts+=locks("Trailing chin tendril",[(-1.51,sign*.063,1.731),(-1.51,sign*.080,1.650),
               (-1.56,sign*.095,1.578),(-1.55,sign*.105,1.501)],.037,
               (a["Deep gilt bronze"],a["Bronze cloud lip"]),normal=(0,sign,.08),curl=.037)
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
    """Cast a full-rooted curl with flared ribs and a tapered cutting edge."""
    thickness=(.79,.98,.78,.53,.32,.14,.023)
    width=(.88,1.00,.83,.64,.40,.22,.021)
    path=smooth_path([(p,size*d,size*w) for p,d,w in zip(points,thickness,width,strict=True)],2)
    bronze=a["Honey bronze"]
    curl=sweep(name,path,bronze,12,normal=normal,
               ripple=lambda i,t:.23*math.cos(4*t+.40*math.sin(i*.49))+.054*math.cos(8*t))
    ridge=[]
    outside=Vector(normal)
    for i,(p,depth,span) in enumerate(path):
        tangent=(Vector(path[min(i+1,len(path)-1)][0])-Vector(path[max(i-1,0)][0])).normalized()
        normal_at=(outside-tangent*tangent.dot(outside)).normalized()
        across=tangent.cross(normal_at)
        crown=Vector(p)+normal_at*depth*1.24+across*span*.11*math.sin(i*.26)
        ridge.append((crown,max(.001,depth*.11),max(.001,span*.082)))
    lip=sweep("Fine cast lip along the crest",ridge,bronze,5,normal=normal)
    return [curl,lip]


def mane(rig,a):
    groups={"Head":[],"Neck":[]}
    for sign in (-1,1):
        for tier,count in enumerate((10,12)):
            parts=[]
            for i in range(count):
                t=(i+.35*tier)/(count-.65)
                x=-1.225+.220*t+.126*tier
                y=.112+.104*math.sin(math.pi*t*.83)+.024*tier
                z=2.222-.510*t-.031*tier
                reach=.355+.176*math.sin(math.pi*t)+.089*math.cos(i*2.26+tier*.51)
                fall=.024+.155*t+.058*math.sin(i*2.05)
                hook=.087+.075*math.sin(i*1.87+tier*.71)**2
                sweep_up=i<2 or (i+tier)%3==1
                tip=hook if sweep_up else -hook
                points=[
                    (x,sign*y,z),
                    (x+.22*reach,sign*(y+.061),z+.059-.024*t),
                    (x+.51*reach,sign*(y+.120+.021*math.cos(i*1.49)),z+.033-fall*.43),
                    (x+.76*reach,sign*(y+.163+.023*math.sin(i*2.38)),z-.044-fall*.70),
                    (x+.97*reach,sign*(y+.143),z-.041-fall*.80+tip*.44),
                    (x+reach,sign*(y+.123),z-.040-fall*.71+tip*.97),
                    (x+reach-.045-.046*t,sign*(y+.093),z-.046-fall*.71+tip*1.32),
                ]
                parts+=carved_flame(a,"Layered S-shaped mane lock",points,
                    .062+.014*math.sin(math.pi*t)+.009*math.cos(i*2.9+tier),
                    (0,sign,.23))
            groups["Head" if tier==0 else "Neck"].extend(parts)

        for i in range(4):
            x=-1.187+.065*i
            y=sign*(.049+.052*i)
            z=2.141+.019*i
            height=.284+.056*math.sin(i*2.76+.37)
            reach=.286+.046*i
            groups["Head"]+=carved_flame(a,"Hooked lock at the crown",[
                (x,y,z),(x+.068,y+sign*.047,z+.36*height),
                (x+.155,y+sign*.086,z+.67*height),(x+.79*reach,y+sign*.122,z+.56*height),
                (x+.97*reach,y+sign*.117,z+.65*height),(x+reach,y+sign*.098,z+.89*height),
                (x+reach-.050,y+sign*.086,z+height)],.061-.005*i,(0,sign,.31))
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
    return [casting(rig,f"Layered carved {bone.lower()} mane",bone,parts,.48)
            for bone,parts in groups.items()]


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
        (.106,[(1.59,.024,1.71),(1.76,-.032,1.80),(1.89,-.071,1.93),(1.91,-.091,2.075),
               (1.85,-.095,2.184),(1.73,-.098,2.210),(1.66,-.083,2.135)]),
        (.091,[(1.70,.100,1.80),(1.91,.092,1.91),(2.012,.062,2.08),(2.018,.038,2.214),
               (1.96,.024,2.301),(1.853,.027,2.308),(1.796,.040,2.251)]),
        (.077,[(1.68,-.037,1.80),(1.74,-.110,1.91),(1.70,-.162,2.014),(1.59,-.187,2.063),
               (1.46,-.177,2.060),(1.403,-.149,2.005),(1.445,-.142,1.952)]),
        (.066,[(1.78,.116,1.97),(1.83,.152,2.091),(1.79,.143,2.224),(1.702,.111,2.286),
               (1.604,.078,2.316),(1.559,.060,2.383),(1.583,.041,2.419)]),
        (.067,[(1.82,-.024,2.007),(1.92,-.085,2.118),(1.957,-.103,2.260),(1.908,-.123,2.370),
               (1.811,-.106,2.423),(1.731,-.083,2.411),(1.690,-.056,2.365)]),
        (.064,[(1.69,-.034,1.775),(1.80,-.112,1.829),(1.91,-.159,1.892),(1.99,-.173,1.989),
               (2.001,-.165,2.078),(1.955,-.156,2.125),(1.907,-.151,2.109)]),
        (.057,[(1.86,.085,1.95),(1.984,.125,2.021),(2.068,.143,2.111),(2.088,.130,2.203),
               (2.042,.116,2.267),(1.983,.103,2.285),(1.946,.091,2.235)]),
        (.052,[(1.68,.048,1.793),(1.612,-.018,1.884),(1.522,-.084,1.926),(1.423,-.111,1.896),
               (1.370,-.103,1.843),(1.381,-.077,1.789),(1.424,-.065,1.783)]),
    ]
    parts=[]
    for width,points in profiles:
        parts+=carved_flame(a,"Tapering bronze flame tongue",points,width,(0,-1,.17))
    return casting(rig,"Layered S-curled tail flame","Tail.02",parts,.67)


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
        CAST,"Cast bronze toe",width=1.14,limit=10100,hoof_rims="Inlaid amber")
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

    _, body_meshes, bake_body=surface_bake(a,"Qilin",((.294,.240,.160),(.64,.503,.307),(.095,.185,.159),.48,.65),
                                         [(body,dragon_scales),(head,None)])
    _, relief_meshes, bake_relief=surface_bake(a,"Qilin flame bronze",
        ((.293,.214,.139),(.554,.357,.188),(.102,.185,.141),.53,.65),
        [(mesh,None) for mesh in (*mantle,finial)],tile=640)

    def bake_textures():
        bake_body()
        bake_relief()

    return a,body_meshes+relief_meshes,bake_textures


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
