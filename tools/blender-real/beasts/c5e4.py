"""Taotie, a monumental Shang–Zhou bronze casting with a hinged character furnace."""
import math

from mathutils import Vector

from bronze import engravings
from common import bone_parent, cord, skin, smooth_path, sphere, surface, sweep
from form import spiral_relief
from kit import armor, cast_union, rotation, violet_eye
from beasts.forms_ch5 import (animate_quadruped, casting, emboss, flame_lock, locks, loft, paired_legs,
                              palette, quadruped, stance_body, relief_bake, swatch, tapered)

STUDIO_SIZE=3.0
CAMERAS=[("concept",(-.015,0,1.49),-.85,.077,4.17)]
HAZE=[
    ("Chest",(-1.34,.30,1.49),(-1.34,.38,1.24),(-1.31,.30,1.05),.114),
    ("Chest",(-1.27,.37,1.77),(-1.22,.46,1.91),(-1.10,.55,2.07),.11),
    ("Spine",(.15,.27,1.93),(.36,.46,2.09),(.50,.49,2.30),.064),
]
BODY="Ritual bronze with baked recesses"
DETAILS=[
    swatch(BODY,(.19,.209,.183),.66,.50,"metal"),
    swatch("Blue-green burial bronze",(.185,.220,.182),.60,.51,"metal"),
    swatch("Deep casting recess",(.107,.153,.125),.55,.48,"bronze"),
    swatch("Antique cast gold",(.495,.363,.211),.47,.70,"metal"),
    swatch("Hammered gold rim",(.592,.443,.247),.40,.73,"metal"),
    swatch("Rim oxidation",(.316,.204,.107),.63,.60,"metal"),
    swatch("Fluted bronze locks",(.287,.228,.158),.57,.62,"metal"),
    swatch("Fire-worn bronze lips",(.376,.294,.198),.51,.64,"metal"),
    swatch("Furnace clay shadow",(.081,.037,.097),.77,.05,"ceramic"),
    swatch("Banked violet furnace",(.29,.053,.49),.56,.19,"glow",1.3),
    swatch("Burning violet script",(.48,.127,.72),.46,.25,"glow",2.25),
    swatch("Banded massive horn",(.335,.297,.215),.56,.65,"metal"),
]
FINISH=("Blue-green burial bronze","Deep casting recess","Hammered gold rim","Antique cast gold")
LEGS=paired_legs(((-.76,.53,1.49),(-.80,.65,.83),(-.96,.73,.34),(-1.04,.74,.103)),
                 ((.90,.49,1.38),(.77,.64,.83),(1.12,.70,.37),(1.13,.70,.103)))
TAIL=((1.10,0,1.53),(1.49,.012,1.62),(1.81,.087,1.94))
SEAL=[(-.98,-.40),(-.94,.47),(-.62,.76),(-.31,.80),(0,.91),(.31,.80),(.62,.76),
      (.94,.47),(.98,-.40),(.67,-.57),(.32,-.65),(0,-.89),(-.32,-.65),(-.67,-.57)]
PAULDRON=[(-.97,-.51),(-.96,.21),(-.75,.62),(-.45,.84),(-.08,.94),(.34,.94),
          (.76,.70),(.98,.38),(.97,-.45),(.75,-.62),(.50,-.52),(.21,-.57),
          (-.27,-.75),(-.58,-.71),(-.74,-.57)]
KEY=[(-.82,-.17),(-.79,.35),(-.48,.51),(-.12,.36),(-.16,-.25),(-.58,-.27),
     (-.57,.12),(-.34,.16)]
RUNE=[(-.64,.55),(-.37,.66),(-.16,.48),(-.14,.03),(-.44,-.04),(-.43,-.35),(-.66,-.52)]


def skeleton(root):
    return quadruped(root,"Taotie monumental casting",LEGS,(.72,0,1.46),(-.62,0,1.49),
          (-.78,0,1.78),(-1.07,0,2.06),((-1.15,0,1.93),(-1.65,0,1.85)),TAIL,
          (("FurnaceDoor",(-1.474,.333,1.30),(-1.474,.333,1.69),"Chest"),))


def skull(rig,a):
    metal=a[BODY]
    forms=[loft("Bull-lion forehead and short nasal bridge",
        [(-1.77,0,2.050),(-1.69,0,2.094),(-1.56,0,2.131),(-1.40,0,2.188),
         (-1.25,0,2.231),(-1.05,0,2.24),(-.88,0,2.15)],
        [(.059,.119),(.120,.202),(.143,.257),(.193,.310),(.229,.343),(.215,.316),(.111,.197)],
        metal,sides=32)]
    mandible=[loft("Huge hinged mandible",
        [(-1.69,0,1.791),(-1.58,0,1.774),(-1.38,0,1.795),(-1.18,0,1.874),(-1.04,0,1.938)],
        [(.049,.104),(.078,.183),(.109,.240),(.120,.261),(.089,.174)],metal,sides=26),
        sphere("Dark mouth of the beast",(-1.475,0,1.893),(.209,.200,.071),a["Mouth interior"],24,11)]
    for sign in (-1,1):
        forms += [sphere("Wrinkled bronze muzzle pad",(-1.600,sign*.137,2.006),
                   (.152,.139,.090),metal,21,11),
                  sphere("High jaw hinge and cheekbone",(-1.27,sign*.212,2.015),
                   (.236,.147,.160),metal,20,11)]
        facial=[sphere("Heavy bull nostril",(-1.744,sign*.103,2.084),(.038,.064,.027),
                a["Mouth interior"],18,10),
                cord("Muzzle rolled rim",[(-1.73,sign*.066,2.106),(-1.691,sign*.145,2.128),
                    (-1.614,sign*.200,2.104),(-1.633,sign*.198,2.059)],.023,
                    a["Rim oxidation"],8,3),
                tapered("Long curved upper canine",[(-1.600,sign*.203,1.977),(-1.621,sign*.227,1.898),
                  (-1.618,sign*.218,1.824),(-1.568,sign*.215,1.786)],
                  [.055,.042,.025,.002],a["Antique cast gold"]),
                cord("Bronze muzzle wrinkle above the lip",[(-1.709,sign*.117,2.044),
                    (-1.667,sign*.181,2.033),(-1.617,sign*.236,2.066),
                    (-1.574,sign*.258,2.093)],.020,a["Verdigris repoussé"],7,3),
                spiral_relief("Cast cheek scroll",(-1.232,sign*.355,2.015),
                              ((sign,0,0),(0,0,1)),.142,.017,1.36,.020,a["Verdigris repoussé"])]
        for index in range(3):
            x=-1.49+.056*index
            y=sign*(.22+.019*index)
            facial.append(tapered("Rows of small teeth",[(x,y,1.969),(x-.009,y,1.923),
                 (x+.011,y,1.898)],[.028,.020,.002],a["Antique cast gold"],sides=8,steps=2))
        facial+=locks("Sculpted frown with inward raised eyebrow",[
            (-1.56,sign*.159,2.156),(-1.475,sign*.258,2.192),(-1.343,sign*.312,2.225),
            (-1.238,sign*.315,2.259)],.065,(a["Verdigris repoussé"],a["Hammered gold rim"]),
            normal=(0,sign,.29),curl=.047,turn=(0,0,1),degrees=122)
        for index in range(3):
            x=-1.40+.071*index
            y=sign*(.229+.045*index)
            z=2.028-.066*index
            facial.append(flame_lock("Short fluted scroll curling under the cheek",[
                (x,y,z),(x+.064,y+sign*.046,z-.027),
                (x+.146,y+sign*.081,z-.061),(x+.185,y+sign*.098,z-.024)],
                .043,a["Fire-worn bronze lips"],normal=(0,sign,.14),
                curl=.039+.007*index,turn=(-.17,0,1),degrees=140))
        casting(rig,"Patinated orbital ridges, nostrils and canines","Head",facial,.51)
        for i in range(5):
            x=-1.688+.044*i
            y=sign*(.027+.035*i)
            length=.258-.018*i
            mandible.append(flame_lock("Spread curls beneath the bronze chin",[
                (x+.054,y,1.805),(x-.005,y+sign*.018,1.72),
                (x-.026,y+sign*.035,1.805-.76*length),
                (x+.014,y+sign*(.085+.018*(i%2)),1.805-length)],
                .049-.004*i,a["Fire-worn bronze lips" if i%3==0 else "Fluted bronze locks"],
                normal=(-.68,sign*.72,.14),curl=.055-.005*i,
                turn=(.25,sign*.43,1),degrees=150+10*(i%2)))
    head=cast_union("Taotie skeletal bronze face",forms,metal,.010,4440)
    bone_parent(head,rig,"Head")
    casting(rig,"Hinged jaw with cast beard","Jaw",mandible,.45)
    for sign in (-1,1):
        violet_eye(rig,a,(-1.474,sign*.277,2.162),sign,"Head","Verdigris repoussé","Mouth interior",size=1.56)

    return head


def horns_and_mane(rig,a):
    crest=[]
    for i,y in enumerate((-.073,.031,.111)):
        crest+=locks("Three worked flame crests between the horns",[
            (-1.233,y,2.351),(-1.20,y+.013,2.440),(-1.101,y+.028,2.522+.017*i),
            (-.973,y+.024,2.579+.010*i)],.067,
            (a["Deep casting recess"],a["Antique cast gold"]),normal=(0,-1,.19),
            curl=.047+.010*i,turn=(0,0,1),degrees=156)
    casting(rig,"Layered flame crest between horn bases","Head",crest,.29)
    for sign in (-1,1):
        points=[(-1.17,sign*.232,2.34),(-1.045,sign*.447,2.435),(-1.06,sign*.715,2.495),
                (-1.125,sign*.848,2.640),(-1.20,sign*.832,2.816),(-1.29,sign*.720,2.938),
                (-1.38,sign*.566,2.946),(-1.445,sign*.465,2.875),(-1.433,sign*.444,2.79),
                (-1.35,sign*.461,2.775)]
        if sign == 1:
            points=[(-1.18-.64*(x+1.18),y,z) for x,y,z in points]
        radii=[.177,.186,.163,.141,.114,.092,.068,.047,.026,.002]
        path=smooth_path([(p,r,r*.77) for p,r in zip(points,radii)],4)
        parts=[sweep("Deeply scooped upward-curled ram horn",path,a["Banded massive horn"],
                     24,normal=(1,0,0),ripple=lambda i,t:.058*math.cos(8*t+.16*i))]
        for i in range(3,len(path)-3,3):
            p,w,d=path[i]
            p=Vector(p)
            direction=(Vector(path[i+1][0])-Vector(path[i-1][0])).normalized()
            across=(Vector((1,0,0))-direction*direction.x).normalized()
            other=direction.cross(across)
            ridge=[p+across*(w*1.034)*math.cos(t)+other*(d*1.054)*math.sin(t)+
                   direction*.004*math.cos(t*3) for t in (math.tau*j/16 for j in range(17))]
            parts.append(cord("Embossed band around ringed horn",ridge,.0061,a["Rim oxidation"],5))
        casting(rig,"Monumental banded bronze horn","Head",parts,.46)
        for tier,count in enumerate((8,10)):
            locks_row=[]
            for i in range(count):
                t=i/(count-1)
                x=-1.205+.31*t+.048*tier
                y=sign*(.201+.092*t+.085*tier)
                z=2.41-.568*t+.037*tier
                reach=.41+.132*math.sin(t*math.pi)+.105*math.sin(i*2.19+tier)
                arch=.074+.075*math.cos(i*1.96+tier)
                material="Fire-worn bronze lips" if (i+tier)%3==0 else "Fluted bronze locks"
                locks_row.append(flame_lock("Deep flutes along the swept Taotie mane",
                    [(x,y,z),(x+.24*reach,y+sign*.103,z+.52*arch),
                    (x+.64*reach,y+sign*(.143+.017*math.cos(i*1.8)),z+arch-.034),
                    (x+.98*reach,y+sign*.179,z+.70*arch-.033-.089*t)],.076+.025*math.sin(math.pi*t),
                    a[material],normal=(0,sign,.23),curl=.059+.074*math.sin(i*1.48+tier)**2,
                    turn=(-.42,-sign*.18,1 if i%4 else -.7),degrees=163+14*(i%3)))
            casting(rig,"Layered bronze mane","Head" if tier==0 else "Neck",locks_row,.37)


def halberds(rig,a):
    def blade(start, elbow, point, edge, sign):
        x,y,z=start
        parts=[loft("Faceted crescent halberd",
                    [start,(x+.074,y+sign*.035,z+.20),elbow,point],
                    [(.082,.151),(.067,.137),(.049,.093),(.001,.002)],
                    a["Blue-green burial bronze"],normal=(0,sign,.12),sides=8,facets=.17)]
        parts.append(cord("Honed gilt halberd edge",[edge,Vector(elbow)+Vector((-.069,sign*.024,.049)),point],
                          .012,a["Hammered gold rim"],6,4))
        return parts
    for sign in (-1,1):
        pieces=[]
        for i in range(3):
            x=-.73+.22*i
            y=sign*(.44+.056*math.sin(i+1))
            z=1.89+.086*(2-i)
            pieces+=blade((x,y,z),(x+.19,y+sign*.045,z+.45-.064*i),
                (x+.43,y+sign*.048,z+.66-.086*i),(x-.052,y+sign*.021,z+.071),sign)
        casting(rig,"Three angular bronze shoulder halberds","Chest",pieces,.86)
    parts=[]
    for i in range(6):
        x=-.30+.24*i
        z=2.01-.040*i+.038*math.sin(i*.82)
        parts+=blade((x,0,z),(x+.09,.013,z+.31-.014*i),
            (x+.251,.018,z+.45-.035*i),(x-.086,-.006,z+.11),-1)
    for sign in (-1,1):
        for i in range(3):
            x=-.26+.37*i
            y=sign*(.127+.043*i)
            z=2.072-.075*i
            parts.append(flame_lock("Bronze scroll turned against the spinal spear",
                [(x,y,z),(x+.066,y+sign*.035,z+.005),
                 (x+.181,y+sign*.047,z+.043),(x+.257,y+sign*.021,z+.081)],
                .047-.006*i,a["Fluted bronze locks"],normal=(0,sign,.43),
                curl=.047-.009*i,turn=(-.15,0,1),degrees=147))
    casting(rig,"Curled scrolls around the six dorsal spear roots","Spine",parts,.67)


def furnace(rig,a):
    depth=.45
    center=Vector((-1.285,0,1.36))
    outline=[(-.36,-.34),(-.423,-.12),(-.419,.21),(-.289,.355),(0,.392),(.289,.355),
             (.419,.21),(.423,-.12),(.36,-.34),(.17,-.412),(0,-.432),(-.17,-.412)]
    def ring(x,ratio):
        return [center+Vector((x,ratio*u,ratio*v)) for u,v in outline]
    front=ring(-.19,1)
    inner=ring(-.179,.87)
    bowl=[surface("Recessed furnace bowl",[ring(-.14-depth*.10,.96),ring(-.032,.82),ring(.052,.56)],
                        a["Furnace clay shadow"],cap=False),
          sphere("Black back wall of furnace",(-1.308,0,1.36),(.051,.309,.315),
                 a["Furnace clay shadow"],24,12),
          surface("Thick cast chest furnace bevel",[ring(.065,1.04),front,inner,ring(-.01,.74)],
                  a["Blue-green burial bronze"],cap=False),
          cord("Furnace lip in old bronze",[*front,front[0]],.031,a["Hammered gold rim"],9,2),
          cord("Hot inner edge inside furnace",[*inner,inner[0]],.013,a["Banked violet furnace"],7,2)]
    patterns=[
        [(-1,-.6),(1,-.6),(.82,.7),(-.8,.8),(-1,-.6)],
        [(-.9,.83),(.82,.83),(.35,.26),(-.45,.27),(-.58,-.82),(.76,-.63)],
        [(-.87,.6),(.80,.25),(.22,-.57),(-.73,-.7)],
        [(-.1,.88),(-.12,-.86),(-.82,-.39),(.8,.44)],
        [(-.74,.48),(.68,.52),(.74,-.15),(-.65,-.12),(-.72,-.69),(.85,-.8)],
    ]
    for row in range(8):
        for col in range(7):
            u=(col-3)*.089+.016*math.sin(row+col)
            v=(row-3.4)*.075
            if (u/.36)**2+(v/.38)**2 > .93 or (row*2+col)%9==0:
                continue
            span=.020+.007*math.sin(row*3+col)
            x=-1.454+.032*math.sin(row*1.8+col)
            shape=patterns[(3*col+row)%len(patterns)]
            bowl.append(cord("Broken bronze-script ember",[(x+.006*j,u+dy*span,1.36+v+dz*span*1.18)
                     for j,(dy,dz) in enumerate(shape)],.0036,a["Burning violet script" if col%3==1
                     else "Banked violet furnace"],5))
    for i in range(7):
        t=i*math.tau/7
        x=-1.46+.022*math.sin(t)
        u=-.087+.18*math.cos(t)
        z=1.29+.115*math.sin(t)
        smoke=[(x,u,z),(x-.020,u+.05,z+.071),(x-.012,u+.075,z+.154),(x+.033,u+.027,z+.212)]
        bowl+=locks("Dim violet fire rolling through scripts",smoke,.025+.013*math.sin(t)**2,
               (a["Banked violet furnace"],a["Burning violet script"]),normal=(-1,0,0),
               curl=.049,turn=(0,-1,.35),degrees=133)
    for z in (1.11,1.35,1.60):
        bowl.append(tapered("Vertical furnace door hinge",
                    [(-1.47,.335,z-.039),(-1.47,.335,z),(-1.47,.335,z+.044)],
                    [.037,.041,.033],a["Antique cast gold"],normal=(0,1,0),sides=14))
    casting(rig,"Recessed violet furnace and hinge barrels","Chest",bowl,.49)

    # The mask covers one half of the opening in the rest pose and swings on its own bone.
    door_center=(-1.54,.129,1.354)
    mask=[]
    for sign in (-1,1):
        y=door_center[1]+sign*.095
        mask += [sphere("Raised eye on furnace mask",(-1.630,y,1.45),(.043,.063,.031),
                    a["Antique cast gold"],14,7),
                 cord("Beast-mask eyebrow",[(-1.63,y-sign*.046,1.47),(-1.652,y,1.493),
                      (-1.638,y+sign*.052,1.524)],.016,a["Hammered gold rim"],7,3),
                 tapered("Mask canine",[(-1.647,y,1.295),(-1.665,y,1.236),(-1.640,y,1.208)],
                         [.027,.014,.0015],a["Hammered gold rim"],sides=8)]
        mask.append(flame_lock("Relief scroll beneath the furnace-mask eye",[
            (-1.654,y-sign*.038,1.431),(-1.668,y+sign*.027,1.407),
            (-1.656,y+sign*.064,1.375),(-1.661,y+sign*.063,1.334)],
            .026,a["Antique cast gold"],normal=(-1,0,0),curl=.024,turn=(0,-sign,.8),degrees=149))
        mask.append(cord("Carved comma nostril",[
            (-1.735,.104+sign*.039,1.369),(-1.735,.104+sign*.051,1.357),
            (-1.723,.104+sign*.061,1.357)],.008,a["Deep casting recess"],6,2))
    mask.extend([sphere("Cast mask nose",(-1.668,.104,1.368),(.071,.089,.055),a["Antique cast gold"],19,10),
                 sphere("Recess of furnace mask mouth",(-1.624,.104,1.265),(.052,.104,.054),
                        a["Furnace clay shadow"],19,10),
                 cord("Lower lip of open furnace-mask mouth",[(-1.653,-.003,1.27),
                       (-1.667,.037,1.216),(-1.68,.106,1.204),(-1.667,.172,1.216),
                       (-1.652,.206,1.27)],.022,a["Antique cast gold"],8,3)])
    armor(rig,a,2,"FurnaceDoor",door_center,(0,-.222,.02),(-.039,0,.307),SEAL,.045,
          [KEY,[(-x,y) for x,y in RUNE]],mask,finish=FINISH,detail=.84,fissure=True)


def tail_and_relief(rig,a):
    shaft=tapered("Short muscular raised tail",[*TAIL,(1.97,.092,1.99)],[.168,.133,.089,.026],
                 a["Blue-green burial bronze"],sides=20)
    skin(shaft,rig,lambda v: {"Tail.01":1-min(1,max(0,(v.x-1.30)/.34)),
                             "Tail.02":min(1,max(0,(v.x-1.30)/.34))})
    parts=[]
    tail_profiles=[
        ([(1.64,.01,1.68),(1.95,-.03,1.88),(2.04,-.074,2.16),(1.95,-.12,2.29)],.131,.153,(-1,.05,.12)),
        ([(1.60,-.06,1.71),(1.89,-.118,1.94),(1.88,-.167,2.17),(1.78,-.172,2.24)],.103,.127,(-.84,0,-.34)),
        ([(1.79,.097,1.81),(2.05,.095,1.98),(2.18,.070,2.15),(2.17,.041,2.25)],.095,.105,(-1,-.23,.14)),
        ([(1.88,.137,1.97),(1.99,.146,2.16),(1.99,.142,2.32),(1.93,.129,2.41)],.075,.091,(.46,0,.12)),
        ([(1.82,-.084,1.83),(2.053,-.137,1.90),(2.16,-.16,2.019),(2.145,-.17,2.088)],.084,.076,(-1,-.24,.14)),
        ([(1.57,-.014,1.68),(1.71,-.083,1.79),(1.86,-.123,1.869),(1.971,-.141,1.952)],.068,.082,(0,-.22,-1)),
        ([(1.93,.069,2.04),(1.85,.021,2.218),(1.76,-.034,2.33),(1.77,-.071,2.38)],.074,.097,(.40,0,.24)),
    ]
    for i,(points,width,radius,turn) in enumerate(tail_profiles):
        material="Fire-worn bronze lips" if i in (0,2,4) else "Fluted bronze locks"
        parts.append(flame_lock("Fluted volute from bronze tail crown",points,width,a[material],
                    normal=(0,-1,.18),curl=radius,turn=turn,degrees=154+19*(i%3)))
    casting(rig,"Large interlocked curled tail flames","Tail.02",parts,.61)
    for sign,side in ((1,"L"),(-1,"R")):
        for bone,x,y,z in (("Front."+side,-.79,.908,1.02),("Hind."+side,.90,.875,1.15)):
            pieces=[]
            for i in range(2):
                px=x+.061*i
                py=sign*(y-.028*i)
                pz=z-.114*i
                pieces.append(spiral_relief("Bronze spiral on pauldron muscle",
                    (px,py,pz),((sign,0,0),(0,0,1)),.100-.017*i,.010,1.22,.012,
                    a["Verdigris repoussé"]))
            casting(rig,"Bas-relief muscle scrollwork",bone,pieces,.45)


def sculpt(rig):
    a=palette("Taotie bronze and violet furnace",DETAILS,{
        "Fluted bronze locks":("flame",7,2),"Fire-worn bronze lips":("flame",6,2),
        "Banded massive horn":("band",15,17),
        "Blue-green burial bronze":("obsidian",3,4)})
    body=stance_body(rig,a,LEGS,(
        [(-1.27,0,1.34),(-1.00,0,1.44),(-.67,0,1.525),(-.31,0,1.56),(.15,0,1.58),
         (.49,0,1.535),(.85,0,1.45),(1.15,0,1.39),(1.27,0,1.45)],
        [(.38,.41),(.606,.65),(.644,.69),(.590,.651),(.498,.573),(.486,.567),(.49,.573),(.352,.414),(.19,.26)]),(
        [(-.72,0,1.42),(-.82,0,1.67),(-.91,0,1.89),(-1.06,0,2.10)],
        [(.45,.49),(.48,.489),(.391,.419),(.251,.257)]),
        BODY,"Hammered gold rim",anatomy="colossus",width=1.13,limit=10100,voxel=.018,
        neck_blend=(1.51,2.0),leg_blend=(.94,1.52))
    head=skull(rig,a)
    horns_and_mane(rig,a)
    halberds(rig,a)
    tail_and_relief(rig,a)
    armor(rig,a,1,"Head",(-1.442,0,2.253),(0,-.301,0),(.194,0,.112),SEAL,.095,
          [KEY,[(-x,-y) for x,y in KEY]],finish=FINISH,detail=.91,fissure=True)
    furnace(rig,a)
    for index,sign,side in ((3,1,"L"),(4,-1,"R")):
        armor(rig,a,index,"Front."+side,(-.70,sign*.707,1.61),(-sign*.375,0,0),
              (.048,-sign*.226,.388),PAULDRON,.171,[KEY,[(.19,.51),(.73,.51),(.73,.12),(.40,.12),(.40,.33)]],
              finish=FINISH,detail=1.07,depth_scale=1.12,fissure=True)
    armor(rig,a,5,"Spine",(.208,0,1.998),(.766,0,-.078),(0,.515,0),SEAL,.111,
          [KEY,[(-x,-y) for x,y in KEY],[(-.46,.53),(.44,.48)]],finish=FINISH,detail=1.11,fissure=True)
    def burial_key(x,y,z,nx,ny,nz):
        groove,lip=engravings(x*.86,y*.92,z*.91,nx,ny,nz)
        return 1.37*groove,1.19*lip

    def facial_key(x,y,z,nx,ny,nz):
        groove,lip=burial_key(x,y,z,nx,ny,nz)
        return groove*.49,lip*.38

    emboss(body,burial_key,.010)
    bronze=((.223,.208,.171),(.53,.438,.293),(.065,.127,.102),.57,.64)
    return relief_bake(a,"Taotie engraved bronze",[
        (body,bronze,burial_key),(head,bronze,facial_key),
    ],tile=1024)


def animate(rig):
    def door(effort):
        return {"FurnaceDoor":rotation((0,0,1),-52*max(0,effort)-12*min(0,effort))}
    animate_quadruped(rig,LEGS,
        attack=dict(shift=(-.23,0,-.175),chest=-16,neck=-12,head=-13,jaw=-32,tail=-11,effort=1,
                    feet={"Front.R":(-.35,0,.22),"Front.L":(-.31,0,.18)}),
        down=dict(shift=(.052,0,-.54),chest=-14,neck=-31,head=-23,jaw=-4,tail=-15,effort=-.4,
                  feet={"Front.R":(-.16,0,.021),"Front.L":(-.14,0,.024)}),
        roar=dict(shift=(.035,0,-.011),chest=9,neck=16,head=14,jaw=-35,tail=-9,effort=.85),
        special=door)
