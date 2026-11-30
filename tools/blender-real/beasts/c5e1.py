"""Fuzhu, white glacier jade and four silver-inlaid winter antlers."""
import math

from common import bone_parent, cord, sphere, skin, surface
from form import spiral_relief
from kit import DOME, armor, cast_union, violet_eye
from beasts.forms_ch5 import (animate_quadruped, casting, cloud_relief, emboss, flame_lock, frost_rosette, locks, loft,
                              jade_scrolls, paired_legs, palette, quadruped, stance_body,
                              relief_bake, surface_bake, swatch, tapered)

SCALE=.970
STUDIO_SIZE=2.3
CAMERAS=[("concept",(.077,0,1.242),-.66,.075,3.44)]
HAZE=[("Chest",(-1.05,.23,1.19),(-.94,.38,1.43),(-.77,.45,1.66),.066),
      ("Spine",(.11,.26,1.50),(.30,.38,1.68),(.67,.27,1.76),.052)]
ICE="Glacier jade with baked recesses"
DETAILS=[
    swatch(ICE,(.80,.84,.87),.34,.06,"jade"),
    swatch("Milk jade",(.91,.92,.91),.33,.10,"jade"),
    swatch("Pale grey jade",(.67,.69,.70),.36,.12,"jade"),
    swatch("Dark amethyst ice",(.23,.26,.39),.35,.29,"jade"),
    swatch("Purple ice fracture",(.11,.12,.20),.52,.10,"jade"),
    swatch("Antler silver",(.72,.76,.74),.29,.68),
    swatch("Winter bronze",(.49,.43,.32),.44,.66,"metal"),
    swatch("Fluted frost jade",(.79,.831,.85),.38,.08,"jade"),
    swatch("Frosted hoof",(.40,.54,.58),.34,.35,"jade"),
]
FINISH=("Dark amethyst ice","Purple ice fracture","Winter bronze","Antler silver")
LEGS=paired_legs(((-.69,.25,1.33),(-.61,.29,.78),(-.78,.31,.22),(-.85,.31,.069)),
                 ((.72,.23,1.34),(.57,.25,.83),(.91,.26,.44),(.94,.27,.069)))
TAIL=((.85,0,1.48),(1.22,.025,1.39),(1.68,.05,1.44))
SHIELD=[(-.98,.68),(-.73,.55),(-.47,.65),(0,.37),(.47,.65),(.73,.55),(.98,.68),
        (.91,.08),(.67,-.43),(.36,-.51),(0,-1),(-.36,-.51),(-.67,-.43),(-.91,.08)]
SCROLL=[(-.78,.28),(-.66,-.16),(-.47,-.32),(-.21,-.18),(-.23,.05),(-.47,.08),(-.49,-.10)]


def skeleton(root):
    return quadruped(root,"Four-antler winter deer",LEGS,(.64,0,1.37),(-.63,0,1.37),
                    (-.80,0,1.60),(-.99,0,1.99),
                    ((-1.10,0,1.91),(-1.39,0,1.85)),TAIL)


def face(rig,a):
    upper=loft("Long deer face, from nasal bridge to brow",
        [(-1.51,0,1.862),(-1.43,0,1.883),(-1.32,0,1.922),(-1.20,0,1.970),
         (-1.09,0,2.007),(-.96,0,2.011),(-.846,0,1.974)],
        [(.038,.061),(.066,.090),(.075,.100),(.118,.120),(.147,.165),(.133,.150),(.061,.073)],
        a[ICE],sides=26)
    cheek=[sphere("Carved cheekbone",(-1.10,s*.109,1.921),(.161,.088,.089),a[ICE],18,10)
           for s in (-1,1)]
    head=cast_union("Cervine wedge skull",[upper,*cheek],a[ICE],.008,3100)
    bone_parent(head,rig,"Head")
    casting(rig,"Light deer muzzle and paired nostrils","Head",[
        sphere("Tapered pale nose",(-1.477,0,1.887),(.048,.082,.033),a["Pale grey jade"],20,11),
        *[sphere("Recessed nostril",(-1.501,s*.042,1.896),(.019,.019,.010),
                 a["Purple ice fracture"],12,8) for s in (-1,1)]])
    casting(rig,"Shallow split lower lip and jaw","Jaw",[loft("Slim deer jaw",
        [(-1.474,0,1.831),(-1.375,0,1.824),(-1.25,0,1.846),(-1.10,0,1.890)],
        [(.019,.045),(.035,.069),(.046,.091),(.051,.101)],a["Milk jade"]),
        cord("Lip seam",[(-1.471,-.034,1.85),(-1.396,-.077,1.846),(-1.282,-.093,1.869)],
             .006,a["Pale grey jade"],6,3)])
    for sign in (-1,1):
        violet_eye(rig,a,(-1.208,sign*.135,1.994),sign,"Head","Milk jade","Pale grey jade",size=.80)
        casting(rig,"Long concave deer ear","Head",[loft("Tapered pinna",
            [(-.990,sign*.088,2.048),(-.957,sign*.185,2.085),(-.855,sign*.283,2.123),
             (-.736,sign*.323,2.180)],[(.048,.045),(.054,.075),(.030,.063),(.001,.002)],
             a["Milk jade"],normal=(-1,0,0),sides=14),
            loft("Recessed pinna", [(-1.011,sign*.145,2.067),(-.994,sign*.206,2.091),
                (-.903,sign*.275,2.124),(-.780,sign*.311,2.161)],
                [(.011,.022),(.019,.048),(.013,.032),(.001,.002)],a["Pale grey jade"],normal=(-1,0,0))])
        soft=[(-1.157,sign*.140,1.915),(-1.062,sign*.166,1.875),(-.963,sign*.188,1.859),
              (-.898,sign*.196,1.913)]
        casting(rig,"Jade cheek curl","Head",locks("Turned cheek",soft,.035,
                 (a["Milk jade"],a[ICE]),normal=(0,sign,0),curl=.032,degrees=134))

    casting(rig,"Long trailing strands under chin","Jaw",[
        part for i in range(3) for part in locks("Fine curled dewlap",
            [(-1.402+.025*i,.037*(i-1),1.802),(-1.406+.035*i,.044*(i-1),1.723),
             (-1.369+.03*i,.048*(i-1),1.650),(-1.375+.035*i,.052*(i-1),1.615+.019*i)],
            .025,(a["Milk jade"],a["Pale grey jade"]),normal=(0,-1,0),curl=.028+i*.004,
            turn=(1,0,0),degrees=120)])
    return head


def antlers(rig,a):
    for side in (-1,1):
        for rear in (False,True):
            x,y,z = (-.914,.146,2.078) if rear else (-1.086,.096,2.118)
            spread=(.58 if rear else .37)*(1.055 if side==1 else 1)
            reach=.75 if rear else .26
            lift=.40 if rear else .461
            def at(dx,dy,dz):
                return x+dx*reach,side*(y+dy*spread),z+dz*lift
            main=[at(0,0,0),at(-.13,.14,.23),at(.19,.39,.49),at(.49,.71,.61),
                  at(.78,.87,.79),at(1,1,.91)]
            branches=[
                [main[2],at(.18,.39,.65),at(.19,.34,.85),at(.32,.41,.97)],
                [main[3],at(.46,.69,.80),at(.51,.72,1.03)],
                [main[4],at(.82,.88,.94),at(.88,.85,1.12)],
                [main[1],at(-.29,.23,.37),at(-.24,.32,.64)],
            ]
            pieces=[tapered("Winter bronze antler",main,[.063,.056,.047,.034,.021,.003],a["Winter bronze"])]
            pieces.append(cord("Silver running inlay",[(xx-.004,yy-side*.027,zz+.019)
                          for xx,yy,zz in main[1:-1]],.008,a["Antler silver"],6,3))
            for branch in branches:
                pieces.append(tapered("Forked winter twig",branch,
                              [.026,.018,.003] if len(branch)==3 else [.029,.022,.015,.002],
                              a["Winter bronze"],sides=8))
                px,py,pz=branch[-1]
                for i in range(4):
                    angle=math.tau*i/4
                    pieces.append(sphere("White jade plum bud",
                        (px+.011*math.cos(angle),py+.011*math.sin(angle),pz+.008*(i%2)),
                        (.015,.014,.019),a["Milk jade"],8,6))
            for dz in (.020,.048,.079):
                center=(x-.012,y*side+side*.020,z+dz)
                pieces.append(cord("Three silver ferrule rings",
                    [(center[0]+.062*math.cos(t),center[1]+.058*math.sin(t),center[2])
                     for t in (math.tau*j/20 for j in range(21))],.008,a["Antler silver"],6))
            casting(rig,"Four independent antlers: "+("rear" if rear else "front"),"Head",pieces,.76)


def ruff(rig,a):
    for sign in (-1,1):
        frill=[]
        for i in range(5):
            t=i/4
            x=-1.050+.056*t
            y=sign*(.023+.136*t)
            z=1.855+.107*t
            frill.append(flame_lock("Nested curled chest mane",[(x+.045,y,z),
                (x-.023,y+sign*.033,z-.154),(x+.012,y+sign*.068,z-.279),
                (x+.108,y+sign*.086,z-.356+.083*t)],.055+.014*t,a["Fluted frost jade"],
                normal=(-1,sign*.30,0),curl=.038+.026*t,turn=(.44,sign*.42,.76),degrees=151))
        casting(rig,"Interlocked falling winter bib","Neck",frill,.52)

        for tier,count in enumerate((7,8)):
            pieces=[]
            for i in range(count):
                t=i/(count-1)
                x=-1.00+.15*t+.074*tier
                y=sign*(.122+.067*t+.040*tier)
                z=2.049-.66*t+.041*tier
                reach=.22+.195*math.sin(math.pi*t)+.067*tier+.036*math.cos(i*2.31)
                rise=.054*math.cos(i*2.11+tier)
                points=[(x,y,z),(x+.27*reach,y+sign*.10,z+.016+rise),
                        (x+.60*reach,y+sign*.143,z-.064+rise),
                        (x+.92*reach,y+sign*.135,z-.096+.58*rise)]
                pieces.append(flame_lock("Deeply fluted jade mane lobe",points,.065+.017*t,
                    a["Fluted frost jade"],normal=(0,sign,.18),
                    curl=.049+.055*math.sin(i*2.09+tier)**2,turn=(-.21,-sign*.17,1),
                    degrees=147+14*(i%3)))
            casting(rig,"Overlapping ice-jade ruff tier","Neck",pieces,.53)
        for leg,x,y,z in (("Front",-.69,.384,1.12),("Hind",.78,.393,1.13)):
            bone=leg+(".L" if sign==1 else ".R")
            casting(rig,"Swirls carved over the tendons",bone,[spiral_relief(
                "Jade bas relief",(x+.034*i,sign*(y-.02*i),z-.085*i),
                ((sign,0,0),(0,0,1)),.071-.013*i,.010,1.08,.009,a["Milk jade"])
                for i in range(3)])


def tail(rig,a):
    shaft=tapered("Jade tail root",[*TAIL,(1.81,.07,1.32)],[.134,.111,.067,.013],a[ICE],sides=18)
    skin(shaft,rig,lambda v: {"Tail.01":1-min(1,max(0,(v.x-1.03)/.31)),
                             "Tail.02":min(1,max(0,(v.x-1.03)/.31))})
    parts=[]
    for i in range(10):
        angle=math.tau*i/10
        y=.10*math.cos(angle)
        z=1.425+.116*math.sin(angle)
        end=1.83+.174*math.cos(angle+.71)+.052*math.cos(2.3*i)
        drop=.028+.285*(.5-.5*math.sin(angle))+.041*math.sin(i*1.6)
        arch=.028+.068*math.sin(angle+.47)
        parts.append(flame_lock("Overlapping jade tail lobe",
            [(1.17,y*.44,z),(1.43,y,z+arch),(end-.14,y*1.33,z-drop*.53),
             (end,y*1.52,z-drop)], .066+.017*math.sin(angle)**2,a["Fluted frost jade"],
            normal=(0,-1,.20),curl=.071+.031*math.sin(angle*1.7)**2,
            turn=(-.45,.27*math.sin(angle),1 if i%4 else -1),degrees=157+12*(i%3)))
    casting(rig,"Full tail with curling tips and undercut flutes","Tail.02",parts,.59)


def sculpt(rig):
    a=palette("Fuzhu winter jade",DETAILS,{ICE:("jade",3,4),"Dark amethyst ice":("obsidian",3,3),
                                        "Frosted hoof":("jade",4,3),"Fluted frost jade":("flame",5,2)})
    body=stance_body(rig,a,LEGS,(
        [(-.99,0,1.31),(-.75,0,1.36),(-.51,0,1.34),(-.23,0,1.38),(.07,0,1.43),
         (.41,0,1.43),(.68,0,1.39),(.86,0,1.37),(1.01,0,1.43)],
        [(.16,.16),(.335,.277),(.316,.265),(.246,.220),(.164,.178),(.237,.234),(.311,.295),
         (.252,.244),(.119,.102)]),(
        [(-.73,0,1.29),(-.793,0,1.48),(-.816,0,1.68),(-.902,0,1.85),(-.998,0,1.983)],
        [(.176,.195),(.226,.237),(.179,.180),(.137,.149),(.111,.115)]),ICE,"Frosted hoof",width=1.12,limit=9900)
    head=face(rig,a)
    antlers(rig,a)
    ruff(rig,a)
    tail(rig,a)
    for label,points in LEGS.items():
        x,y,_=points[-1]
        casting(rig,"Etched frost on silver hoof","FrontPaw."+label[-1] if label.startswith("Front")
                else "HindPaw."+label[-1],frost_rosette((x-.034,y+.030,.063),.032,a["Milk jade"]))
    armor(rig,a,1,"Head",(-1.137,0,2.054),(0,-.176,0),(.112,0,.084),SHIELD,.077,
          [[(-.53,.38),(-.13,.38),(-.13,-.32),(.25,-.32),(.25,.24),(.52,.24)]],
          finish=FINISH,detail=.67,fissure=True)
    armor(rig,a,2,"Chest",(-.938,0,1.288),(0,-.347,0),(-.103,0,.342),SHIELD,.136,
          [SCROLL,[(-x,y) for x,y in SCROLL],[(0,.39),(0,-.74)]],finish=FINISH,fissure=True)
    panels=[]
    for sign in (-1,1):
        path=[(-.32,.234,1.633),(-.13,.274,1.616),(.092,.302,1.607),
              (.33,.334,1.615),(.57,.340,1.648),(.83,.259,1.668)]
        brim=[(x,sign*y,z) for x,y,z in path]
        edge=[(x,sign*(y+.019),z-.089+.045*(i%2)) for i,(x,y,z) in enumerate(path)]
        panels+=[surface("Turned saddle skirt",[brim,edge],a["Dark amethyst ice"],closed=False,cap=False),
                 cord("Gilt hem along curved saddle armour",edge,.017,a["Winter bronze"],7,3)]
    armor(rig,a,3,"Spine",(.267,0,1.632),(.618,0,.010),(0,.335,0),DOME,.094,"cloud",panels,
          finish=FINISH,fissure=True)
    # Keep the head on its original bake; the extra atlas is for the body alone.
    _, meshes, old_bake=surface_bake(a,"Fuzhu",((.753,.789,.824),(.963,.981,.99),(.59,.644,.707),.37,.095),
                                   [(body,jade_scrolls),(head,jade_scrolls)])

    def jade_clouds(x,y,z,nx,ny,nz):
        groove,edge=cloud_relief(x,.97*y,z+.045*x,nx,ny,nz)
        return .53*groove,.64*edge

    jade=((.798,.834,.870),(.959,.981,.998),(.665,.715,.771),.40,.095)
    _, _, cast_jade=relief_bake(a,"Fuzhu white jade cloud relief",[(body,jade,jade_clouds)],tile=1024)

    def bake_textures():
        old_bake()
        emboss(body,jade_clouds,.0035)
        cast_jade()

    return a,meshes,bake_textures


def animate(rig):
    animate_quadruped(rig,LEGS,
        attack=dict(shift=(-.17,0,-.13),chest=-10,neck=-14,head=-8,jaw=-6,tail=-15,
                    feet={"Front.R":(-.32,0,.25)}),
        down=dict(shift=(.04,0,-.45),chest=-13,neck=-28,head=-17,jaw=-4,tail=-16,
                  feet={"Front.R":(-.12,0,.014),"Front.L":(-.11,0,.017)}))
