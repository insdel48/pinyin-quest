"""Bifang, a one-legged crane sculpted in burnt clay and dark-gold bronze."""
import math

import numpy as np
from mathutils import Vector

from common import bone_parent, cord, merge, simplify, skin, smooth_path, sphere, sweep
from form import curl_tip, feather_row, fluted_ribbon, jointed_limb, lock_bundle
from kit import (animate_clips, armor, cast_union, guardian_rig, profile, rotation,
                 transition, violet_eye)
from materials import guardian_palette
from sculpt_bake import bake_sculpt
from bake import normal_from_height

LEG = ((.04,0,.97),(.123,0,.53),(.035,0,.114),(-.19,0,.064))
CHAINS = [(("Leg","Shin","Talon"), LEG)]
SCALE = .99
STUDIO_SIZE = 2.32
CAMERAS = [
    ("three-quarter",(.10,0,1.20),-.59,.085,3.52),
    ("side",(.15,0,1.14),0,.035,3.57),
    ("head",(-.645,0,1.99),-.36,.04,1.84),
    ("concept",(.145,0,1.205),-.49,.039,3.19),
]
HAZE = (
    ("Chest",(-.31,.21,1.15),(-.25,.29,1.33),(-.06,.35,1.52),.073),
    ("Tail.01",(.55,.17,1.04),(.73,.24,1.24),(.91,.32,1.39),.083),
)
ARMOR = ("Iron slip","Carved clay seam","Sooted vermilion","Red clay rim")
FIRE_PLATE = [(-.96,-.37),(-.99,.17),(-.79,.62),(-.53,.84),(-.24,.75),(.08,.95),
              (.30,.75),(.64,.61),(.96,.19),(.99,-.43),(.63,-.62),(.26,-.75),
              (-.17,-.76),(-.52,-.91),(-.81,-.62)]
FIRE_LINES = [
    [(-.79,-.16),(-.69,.22),(-.48,.29),(-.44,.61),(-.22,.47),(-.19,.20),
     (.04,.26),(.15,.52),(.29,.27),(.49,.17),(.74,-.24),(.61,-.35),
     (.47,-.27),(.26,-.44),(.08,-.46),(-.17,-.26),(-.43,-.37),(-.59,-.25)],
    [(-.64,-.07),(-.47,.10),(-.28,.06),(-.28,.24),(-.10,.09),(.08,.02),
     (.20,-.18),(.37,-.05),(.51,-.19),(.36,-.29),(.19,-.34)],
    [(-.76,.43),(-.63,.43),(-.56,.52),(-.57,.66)],
]


WINGS = {
    "L": ((-.25,.16,1.435),(-.73,.54,1.58),(-1.06,.67,.83)),
    "R": ((-.17,-.16,1.405),(.40,-.62,1.21),(1.04,-.77,.54)),
}
DETAILS = (
    ("Cold kiln shadow",(.139,.129,.133),.70,.08,"ceramic",0),
    ("Deep red kiln edge",(.363,.151,.103),.64,.09,"ceramic",0),
    ("Blackened beaten bronze",(.36,.225,.115),.60,.67,"metal",0),
    ("Thin bronze highlight",(.52,.349,.169),.47,.79,"metal",0),
    ("Smoke stained clay",(.225,.183,.172),.72,.055,"ceramic",0),
)


def skeleton(root):
    bones = [
        ("Chest",(.148,0,1.067),(-.30,0,1.37),"Master"),
        ("Neck",(-.32,0,1.36),(-.39,0,1.79),"Chest"),
        ("Head",(-.365,0,2.002),(-.588,0,2.080),"Neck"),
        ("Jaw",(-.498,0,2.049),(-1.167,0,1.943),"Head"),
        ("Tail.01",(.352,0,1.001),(.749,0,1.300),"Chest"),
        ("Tail.02",(.749,0,1.300),(1.22,0,1.625),"Tail.01"),
    ]
    for side,(shoulder,elbow,end) in WINGS.items():
        bones.extend([
            (f"Wing.{side}",shoulder,elbow,"Chest"),
            (f"WingTip.{side}",elbow,end,f"Wing.{side}"),
        ])
    return guardian_rig(root,"Bifang Skeleton",bones,CHAINS)


def incisions(x,y,z,nx,ny,nz):
    rows = 23*z + 1.45*np.sin(15*x) + .66*np.cos(19*y)
    curve = np.sin(rows)
    profile = np.clip((1.37-z)*5, .19, .83)
    return np.exp(-np.square(curve/.18))*profile, np.exp(-np.square((curve-.30)/.11))*profile


def torso(rig,a):
    clay = a["Kiln black"]
    breast = sweep("Pear shaped breast pitched thirty-five degrees", smooth_path(profile([
        (-.419,0,1.365),(-.278,0,1.38),(-.146,0,1.283),(.047,0,1.147),
        (.22,0,1.026),(.395,0,.931),(.486,0,.913)],
        [(.086,.100),(.213,.219),(.261,.239),(.244,.231),(.165,.178),(.095,.105),(.031,.046)]),4),
        clay,32,normal=(0,0,1))
    neck=sweep("Long upright S-shaped crane neck", smooth_path(profile([
        (-.191,0,1.285),(-.318,0,1.43),(-.438,0,1.565),(-.469,0,1.699),
        (-.405,0,1.832),(-.340,0,1.951),(-.389,0,2.029),(-.507,0,2.072)],
        [(.123,.131),(.109,.125),(.087,.098),(.068,.080),(.057,.070),
         (.057,.066),(.074,.079),(.062,.061)]),5),clay,29,normal=(0,1,0))
    body=cast_union("Intact fired-clay breast and S-neck", [breast,neck],clay,.012,8100)

    def weights(v):
        flex=transition(1.39,1.68,v.z)
        head=transition(1.89,2.02,v.z)
        return {"Chest":1-flex,"Neck":flex*(1-head),"Head":flex*head}

    skin(body,rig,weights)
    for sign in (1,-1):
        scales=[]
        for row,count in enumerate((7,8,8,7,6)):
            for i in range(count):
                x=-.36+i*.092+.039*row
                z=1.389-row*.078-.061*i
                hit,point,normal,_=body.ray_cast((x,1.2*sign,z),(0,-sign,0))
                if not hit:
                    continue
                paths=profile([point+Vector((-.041,0,.052))-normal*.016,
                    point+normal*.025,point+Vector((.078,0,-.105))+normal*.029],
                    [(.005,.008),(.019,.045),(.001,.002)])
                material=("Kiln black","Smoke stained clay","Deep red kiln edge")[(row+i*3)%3]
                scales.append(fluted_ribbon("Overlapping breast contour feather",paths,a[material],
                                           normal=(0,sign,.31),sides=9))
        skin(simplify(merge("Breast cloaked in tapered feather relief",scales),.66),rig,weights)
    neck_relief=[]
    for sign in (1,-1):
        path=[(-.31,sign*.084,1.397),(-.382,sign*.098,1.496),(-.467,sign*.082,1.603),
              (-.487,sign*.069,1.709),(-.454,sign*.066,1.786),(-.391,sign*.064,1.884),
              (-.358,sign*.048,1.950)]
        neck_relief+=lock_bundle("Carved vermilion flame rising along neck",profile(path,
            [(.005,.028),(.012,.026),(.013,.022),(.010,.019),(.007,.015),(.004,.010),(.001,.001)]),
            [a["Iron slip"],a["Deep red kiln edge"]],normal=(0,sign,.1),subdivisions=3)
    skin(merge("Long red incised throat outlines",neck_relief),rig,weights)
    mantle=[]
    for side in (-1,1):
        roots=[(-.228+.059*i,side*(.078+.010*i),1.519-.037*i) for i in range(6)]
        tips=[(-.034+.065*i,side*(.174+.014*i),1.433-.043*i) for i in range(6)]
        mantle+=feather_row("Dark shoulder saddle coverts",roots,tips,
                     lambda i:a["Cold kiln shadow" if i%3!=1 else "Iron slip"],
                     normal=(0,side,.85),half_width=.050,camber=.025)
    skin(simplify(merge("Overlapping shoulder mantle",mantle),.58),rig,weights)
    return body


def head(rig,a):
    clay=a["Kiln black"]
    crown=sweep("Narrow fine crane skull",smooth_path(profile([
        (-.666,0,2.068),(-.576,0,2.085),(-.478,0,2.098),(-.366,0,2.079),
        (-.290,0,2.057),(-.259,0,2.051)],
        [(.034,.050),(.060,.083),(.084,.098),(.074,.085),(.044,.055),(.007,.009)]),4),
        clay,29,normal=(0,0,1))
    bone_parent(crown,rig,"Head")
    for joint,offset,start_shapes in (
        ("Head",0,[(.035,.053),(.030,.048),(.019,.029),(.008,.012),(.0007,.001)]),
        ("Jaw",-.018,[(.017,.045),(.012,.041),(.007,.025),(.0035,.009),(.0007,.001)]),
    ):
        start=Vector((-.551,0,2.073+offset))
        end=Vector((-1.361 if joint=="Head" else -1.319,0,1.958+offset*.30))
        centers=[start.lerp(end,t) for t in (0,.16,.43,.78,1)]
        cast=sweep("Straight tapered dark bronze crane bill",profile(centers,start_shapes),
                   a["Blackened beaten bronze"],20,normal=(0,0,1))
        parts=[cast]
        for sign in (-1,1):
            points=[center+Vector((0,sign*width*.79,-height*.56)) for center,(height,width) in
                    zip(centers,start_shapes,strict=True)]
            parts.append(sweep("Worn linear bronze bill edge",profile(points,
                [(.003,.003),(.003,.003),(.0027,.0027),(.0016,.0016),(.0005,.0005)]),
                a["Thin bronze highlight"],7,normal=(0,0,1)))
        bone_parent(merge("Fine split bronze bill "+joint,parts),rig,joint)
    crest=[]
    for sign in (-1,1):
        violet_eye(rig,a,(-.575,sign*.078,2.106),sign,"Head","Deep red kiln edge","Mouth interior",size=.57)
        for i in range(7):
            t=i/6
            x=-.489+.13*t
            y=sign*(.060-.020*t)
            z=2.125-.185*t
            reach=.21-.064*t+.055*math.cos(i*2.31)
            tip_rise=.051+.027*math.sin(i*1.63)
            coords=[(x,y,z),(x+.059,y+sign*.037,z+.027),
                    (x+reach*.55,y+sign*(.068+.019*t),z-.019),
                    (x+reach*.88,y+sign*(.083+.026*t),z-.046)]
            controls=profile(coords,[(.003,.004),(.016,.027),(.018,.030),(.010,.022)])
            crest+=lock_bundle("Sinuous cheek flame feathers",
                curl_tip(controls,(0,-sign*.08,1),radius=tip_rise,degrees=143+(i*15)%43,steps=7),
                [a["Iron slip"],a["Cold kiln shadow"]],normal=(0,sign,.15),subdivisions=2)
    for i in range(10):
        t=i/9
        y=(t-.5)*.147
        x=-.603+.239*t
        reach=.19+.066*math.sin(i*2.26)**2+.151*t
        lift=.033+.091*math.sin(math.pi*t)**2
        z=2.117+.031*math.sin(math.pi*t)
        path=[(x,y,z),(x+.078,y-.01,z+.049),(x+reach*.62,y-.02,z+.055+lift*.34),
              (x+reach,y-.023,z+.046+lift)]
        controls=profile(path,[(.002,.005),(.014,.027),(.019,.037),(.011,.025)])
        crest+=lock_bundle("Hooked strands of layered flame crown",
            curl_tip(controls,(0,.12,.98),radius=.033+.041*math.sin(math.pi*t)**2,
                     degrees=150+(i*13)%63,steps=7),
            [a["Iron slip"],a["Deep red kiln edge"]],normal=(0,-1,.27),subdivisions=2)
    bone_parent(simplify(merge("Multi-layer crown of fire-shaped crest",crest),.48),rig,"Head")
    return crown


def wings(rig,a):
    for side,(shoulder,elbow,end) in WINGS.items():
        near=side=="R"
        sign=-1 if near else 1
        wing=f"Wing.{side}"
        tip=f"WingTip.{side}"
        width_normal=(0,sign,.30)
        shell=fluted_ribbon("Continuous clay wing concealed under feathers",profile(
             [shoulder,elbow,(.65,-.71,.951) if near else (-.90,.61,1.28),end],
             [(.036,.063),(.042,.085),(.041,.061),(.007,.019)]),
             a["Cold kiln shadow"],normal=width_normal,sides=19)
        parts=[shell]
        for row,count in enumerate((12,11,8)):
            roots=[]
            tips=[]
            for i in range(count):
                t=i/(count-1)
                wave=.021*math.sin(3.19*i+row)
                if near:
                    roots.append((-.203+.79*t+.057*row,-.245-.426*t-.054*row,1.391-.318*t-.082*row))
                    tips.append((.055+1.063*t+.024*row+.027*math.sin(i*2.44),
                                 -.42-.45*t-.037*row,
                                 1.064-.508*t**1.36-.075*row+wave))
                else:
                    roots.append((-.315-.547*t+.027*row,.205+.382*t+.023*row,
                                 1.453+.13*math.sin(t*2.55)-.074*row))
                    tips.append((-.516-.522*t+.025*row+.019*math.sin(i*2.71),
                                 .371+.30*t+.043*row,
                                 1.048-.415*t**1.38-.091*row+wave))
            def finish(i):
                if row==0:
                    return a["Iron slip" if i%3==0 else "Cold kiln shadow"]
                return a[("Deep red kiln edge","Kiln black","Iron slip","Smoke stained clay")[(i+row)%4]]
            parts+=feather_row("Long individual ceramic flight feathers",roots,tips,finish,normal=width_normal,
                               half_width=.053-.006*row,camber=.043,bend=(.043*sign,0,-.036))

        for row in range(2):
            roots=[]
            tips=[]
            for i in range(8):
                t=i/7
                if near:
                    point=Vector((-.216+.75*t-.025*row,-.287-.396*t-.061*row,1.423-.313*t-.07*row))
                    shift=Vector((.211,-.095,-.195))
                else:
                    point=Vector((-.373-.499*t+.047*row,.250+.367*t+.037*row,1.467-.092*t-.114*row))
                    shift=Vector((-.070,.068,-.23))
                roots.append(point)
                tips.append(point+shift*(.66+.38*t))
            parts+=feather_row("Shingled contour feathers",roots,tips,
                               lambda i:a["Iron slip" if (row+i)%3==1 else "Smoke stained clay"],
                               normal=width_normal,half_width=.049,camber=.069)
        spread=simplify(merge("Separate layered flight vanes "+side,parts),.59)
        start=Vector(shoulder)
        stop=Vector(elbow)
        axis=(stop-start).normalized()
        span=(stop-start).length
        def weights(v):
            weight=transition(.29,1.50,(Vector(v)-start).dot(axis)/span)
            return {wing:1-weight,tip:weight}
        skin(spread,rig,weights)
        if near:
            center=(.230,-.539,1.333)
            u=(.405,-.265,-.209)
            v=(.084,.109,.165)
        else:
            center=(-.719,.472,1.436)
            u=(-.226,.158,-.177)
            v=(-.084,-.095,-.193)
        armor(rig,a,2 if side=="L" else 3,wing,center,u,v,FIRE_PLATE,.033,FIRE_LINES,
              finish=ARMOR,detail=.55,depth_scale=.70)
    armor(rig,a,1,"Chest",(-.326,0,1.307),(0,-.220,0),(-.081,0,.249),
          FIRE_PLATE,.070,FIRE_LINES,finish=ARMOR,detail=.53,depth_scale=.71)


def plume(rig,a):
    # Each path is hand posed to sweep above or below its neighbours before its curl.
    guides=(
        ((.82,.064,1.31),(1.06,.085,1.66),(1.34,.106,1.764),(1.47,.123,1.892),(.0,.09,1),.141,178),
        ((.85,-.08,1.28),(1.11,-.100,1.45),(1.42,-.098,1.519),(1.59,-.084,1.579),(0,.12,1),.150,169),
        ((.78,-.15,1.219),(1.05,-.17,1.416),(1.23,-.175,1.590),(1.29,-.174,1.732),(-1,.07,.0),.104,160),
        ((.73,.18,1.21),(1.095,.21,1.38),(1.36,.246,1.333),(1.53,.255,1.354),(0,.12,1),.123,174),
        ((.61,.23,1.26),(.88,.27,1.463),(1.01,.278,1.521),(1.08,.286,1.659),(-1,0,.14),.107,170),
        ((.54,.18,1.21),(.668,.21,1.366),(.701,.222,1.482),(.715,.236,1.562),(1,.14,0),.086,168),
        ((.82,-.23,1.158),(1.01,-.258,1.159),(1.176,-.257,1.034),(1.321,-.243,1.062),(0,-.07,1),.126,187),
        ((.69,-.22,1.168),(.879,-.26,1.240),(1.05,-.265,1.310),(1.134,-.261,1.392),(-.2,-.14,1),.100,180),
        ((.58,.259,1.08),(.756,.286,1.106),(.866,.331,1.164),(.92,.345,1.255),(1,0,0),.071,185),
        ((.84,-.29,1.032),(1.015,-.301,1.003),(1.154,-.307,1.011),(1.25,-.300,1.076),(0,.1,1),.074,180),
        ((.58,-.273,1.051),(.732,-.333,1.084),(.830,-.337,1.156),(.893,-.341,1.237),(-1,0,0),.063,185),
    )
    pieces=[]
    for index,(first,second,third,last,direction,radius,degrees) in enumerate(guides):
        birth=(.323+.020*(index%3),first[1]*.38,.928+.014*(index%5))
        shoulder=(.556+.014*(index%4),first[1]*.80,1.070+.029*(index%4))
        thickness=.027 if index<4 else .021
        width=.110 if index<4 else .081
        sections=profile([birth,shoulder,first,second,third,last],[(.003,.008),(.020,width*.65),
                    (thickness,width),(thickness*.87,width*.86),(thickness*.64,width*.73),
                    (thickness*.61,width*.65)])
        strands=[a["Deep red kiln edge"],a["Cold kiln shadow"],a["Iron slip"]]
        pieces+=lock_bundle("Trailing ribbon group ending in a spiral",
            curl_tip(sections,direction,radius=radius,degrees=degrees,steps=8),
            strands,normal=(0,-1,.18),subdivisions=2)
    tail=simplify(merge("Fanned long plume with curling fire tips",pieces),.39)
    skin(tail,rig,lambda v: {"Tail.01":1-transition(.585,1.02,v.x),
                            "Tail.02":transition(.585,1.02,v.x)})


def foot(rig,a):
    gold=a["Blackened beaten bronze"]
    rim=a["Thin bronze highlight"]
    p0,p1,p2,_=map(Vector,LEG)
    upper=jointed_limb("Sculpted bronze crane upper leg",LEG,[
        (0,0,.050,.058),(0,.20,.058,.066),(0,.52,.036,.045),(0,.83,.035,.045),(0,.99,.050,.054)],
        gold)
    lower=jointed_limb("Fine bronze tarsus with flared ends",LEG,[
        (1,0,.047,.049),(1,.14,.043,.041),(1,.38,.028,.029),(1,.73,.027,.029),
        (1,.91,.034,.038),(1,1,.039,.043),(2,.16,.039,.043)],gold)
    bone_parent(upper,rig,"Leg")
    ornaments=[lower,sphere("Bronze hock knuckle",p1,(.052,.046,.067),gold,20,11)]
    for t in (.12,.22,.40,.58,.73,.89,.97):
        center=p1.lerp(p2,t)
        width=.030+(.011 if t<.23 or t>.85 else 0)
        ornaments.append(cord("Fine worn tarsal scute edge",[center+Vector((width*math.cos(theta),width*math.sin(theta),0))
                for theta in (math.tau*i/18 for i in range(19))],.0036,rim,6))
    bone_parent(merge("Hinged bronze hock and scuted tarsus",ornaments),rig,"Shin")

    parts=[sphere("Cast bronze foot hub",(.025,0,.077),(.075,.073,.075),gold,20,12)]
    for lateral,reach in ((-.097,.225),(0,.298),(.096,.244),(.049,-.168)):
        pts=[(.030,lateral*.13,.078),(-reach*.34,lateral*.54,.056),
             (-reach*.61,lateral,.041),(-reach*.85,lateral*1.20,.042),(-reach,lateral*1.27,.006)]
        parts.append(fluted_ribbon("Individual dark-gold bronze claw",profile(pts,
                                       [(.023,.037),(.029,.035),(.021,.026),
                                        (.019,.022),(.002,.003)]),gold,normal=(0,0,1)))
        for fraction in (.40,.65,.82):
            center=Vector(pts[0]).lerp(Vector(pts[3]),fraction)
            center.z+=.011
            parts.append(cord("Foot scale lip",[center+Vector((0,-.017,.004)),
                           center+Vector((-.008,0,.014)),center+Vector((0,.017,.005))],.0038,rim,6,2))
    bone_parent(simplify(merge("Grounded split bronze talons",parts),.81),rig,"Talon")


def fired_vane_finish(name, base, orm, normal):
    """Kiln soot pools at feather roots and thin red slip follows the raised barbs."""
    swatches={"Kiln black","Cold kiln shadow","Deep red kiln edge","Iron slip","Smoke stained clay"}
    if name not in swatches:
        return
    size=base.shape[0]
    v,u=np.mgrid[0:1:complex(size),0:1:complex(size)]
    plume=np.sin(math.tau*(u*3.6+.23*np.sin(v*13)+v*.78))
    tips=np.clip((v-.29)*1.72,0,.92)
    border=np.clip((abs(plume)-.76)*4.3,0,1)
    flame=border*tips*np.clip(np.sin(v*math.pi)*1.9,0,1)
    grit=np.random.default_rng(792).random(v.shape)
    base *= (.67+.38*v+.11*plume+.085*grit)[...,None]
    base += flame[...,None]*np.array([.130,.038,.012])
    orm[:,:,0] *= 1-.24*(1-v)**2-.13*(1-border)*tips
    orm[:,:,1] = np.clip(orm[:,:,1]+.072*(1-v)-.11*flame,0,1)
    normal[:] = normal*.39+normal_from_height(.072*plume+.08*flame+.018*grit,2.7)*.61
    np.clip(base,0,1,out=base)


def sculpt(rig):
    a=guardian_palette("Bifang","ceramic",details=DETAILS,customize=fired_vane_finish)
    body=torso(rig,a)
    crown=head(rig,a)
    wings(rig,a)
    plume(rig,a)
    foot(rig,a)
    sections=[(body,"ceramic",incisions),(crown,"ceramic",None)]
    return a, [body,crown], lambda: bake_sculpt(a,"Bifang",sections)


def animate(rig):
    pitch=(0,1,0)
    def pose(shift=(0,0,0), chest=0, neck=0, head=0, beak=0, wing=0, sweep=0, tail=0, step=None):
        p={"Master":rotation(pitch,0,shift),"Chest":rotation(pitch,chest),
           "Neck":rotation(pitch,neck),"Head":rotation(pitch,head),"Jaw":rotation(pitch,beak),
           "Tail.01":rotation(pitch,tail),"Tail.02":rotation(pitch,tail*.62)}
        for sign,side in ((1,"L"),(-1,"R")):
            p[f"Wing.{side}"]=rotation((1,0,.32),sign*wing)
            p[f"WingTip.{side}"]=rotation((1,0,-.24),sign*sweep)
        return p, {"Leg":step} if step else {}

    stand=pose()
    squat=pose(shift=(.06,0,-.17), chest=-11, neck=-18, head=13, wing=13, sweep=13, tail=-14)
    hold=pose(shift=(-.085,0,-.018), chest=9, neck=12, head=5, beak=-25, wing=42, sweep=18, tail=9)
    lift=pose(shift=(-.06,0,.23), chest=9, neck=15, head=5, beak=-9, wing=58, sweep=12, tail=8,
              step=(-.06,0,.29))
    dive=pose(shift=(-.25,0,.43), chest=-19, neck=-25, head=-14, beak=-29,
              wing=-35, sweep=-17, tail=-22, step=(-.20,0,.56))
    fall=pose(shift=(-.16,0,.18), chest=-10, neck=-8, head=-6, wing=28,
              sweep=15, tail=-18, step=(-.10,0,.26))
    bow=pose(shift=(.037,0,-.26), chest=-12, neck=-38, head=-19, wing=-20, sweep=-9, tail=-13)
    animate_clips(rig,{
        "Idle":{0:stand,18:pose(shift=(0,0,-.021),chest=3,neck=5,wing=4,tail=4),33:stand,
                48:pose(shift=(0,0,-.012),chest=-2,neck=-4,wing=-3,tail=-5),60:stand},
        "Roar":{0:stand,6:squat,15:hold,22:pose(shift=(-.065,0,-.032),chest=12,neck=15,
                 head=7,beak=-29,wing=48,sweep=22,tail=11),27:hold,32:stand},
        "Attack":{0:stand,4:squat,6:lift,10:dive,13:fall,16:squat,20:stand},
        "Hit":{0:stand,3:pose(shift=(.13,0,-.095),chest=10,neck=24,head=-15,
                             beak=-9,wing=20,sweep=9,tail=-13),6:squat,10:stand},
        "Defeat":{0:stand,10:squat,20:bow,31:bow,36:bow},
    },CHAINS)
