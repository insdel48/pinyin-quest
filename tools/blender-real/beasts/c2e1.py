"""Baize. Mutton-fat jade with long leonine whiskers, celadon horns and a floating brush tail."""
import math

import numpy as np

from common import cord
from form import fluted_ribbon
from kit import SHOULDER, armor, profile
from materials import guardian_palette
from beasts.relief_bake import Finish, bake_relief
from beasts.forms_ch2 import (CLOUDS, carved_lock, KITE, SIDES, ears, feline_face, fixture, horn, legs_from,
                             lock, move, rig_for, swatch, tail_lofts,
                             torso, trace)

STUDIO_SIZE=2.48
CAMERAS=[("concept",(.20,0,1.28),-.79,.031,3.76)]
HAZE=(("Chest",(-.83,.291,1.50),(-.76,.42,1.66),(-.55,.40,1.82),.060),
      ("Head",(-.98,.14,2.13),(-.88,.22,2.22),(-.78,.26,2.29),.049))
LEGS=legs_from(
    ((-.59,.309,1.38),(-.75,.332,.765),(-.60,.34,.144),(-.73,.34,.059)),
    ((.69,.269,1.27),(.48,.31,.78),(.91,.31,.174),(.83,.31,.06)),stagger=.109)
JOINTS=[(.72,0,1.29),(-.46,0,1.40),(-.72,0,1.56),(-.95,0,1.93),(-.99,0,1.844),(-1.28,0,1.71)]
TAIL=[(.97,0,1.39),(1.34,-.02,1.25),(1.66,-.06,1.38),(1.69,-.12,1.86)]
DETAILS=(
    swatch("Stone",(.826,.830,.739),.43,.032,"jade"),
    swatch("Highlight",(.937,.907,.817),.36,.036,"jade"),
    swatch("Pale celadon",(.640,.758,.602),.38,.085,"jade"),
    swatch("Recess",(.224,.282,.247),.66,.035),
    swatch("Horn jade",(.416,.654,.433),.32,.12,"jade"),
    swatch("Rim",(.483,.395,.228),.47,.63,"metal"),
    swatch("Claw",(.665,.637,.509),.44,.12,"jade"),
    swatch("Inlay",(.592,.524,.330),.39,.59,"metal"),
)
FINISH=("Celadon jade","Jade seam","Rim","Inlay")


def skeleton(root):
    return rig_for(root,"Baize jade skeleton",JOINTS,TAIL,LEGS)


def jade_glyphs(x,y,z,nx,ny,nz):
    clouds=[]
    for cx,cz,radius,turn in ((.57,1.45,.151,1),(.80,1.19,.116,-1),(.37,1.30,.094,1),
                              (-.66,.93,.117,-1),(-.65,.60,.088,1)):
        start=[(cx-radius*1.36,cz-radius*.34),(cx-radius*1.12,cz+radius*.16)]
        scroll=[(cx+radius*(1-t*.87)*math.cos(math.pi+turn*t*7.4),
                 cz+radius*(1-t*.87)*math.sin(math.pi+turn*t*7.4))
                for t in (i/27 for i in range(28))]
        clouds.append(start+scroll)
    side=np.clip((abs(ny)-.11)*3.4,0,1)
    crest=trace(x,z,clouds,.010,.015)*side
    shoulder=trace(x,z,clouds,.023,.011)*side
    return .0095*crest-.0038*np.maximum(0,shoulder-crest),.54*crest


def jade_face(x,y,z,nx,ny,nz):
    return np.zeros_like(x),np.zeros_like(x)


def head_details(rig,a):
    head=feline_face(rig,a,(-1.02,0,1.926),(.83,.80,.88),fangs=.031)
    ears(rig,a,(-.925,.146,2.039),(-.774,.327,2.239),width=.089)
    for sign,_ in SIDES:
        horn(rig,a,"Swept translucent celadon horn",
             [(-1.098,sign*.116,2.056),(-1.086,sign*.172,2.219),(-.951,sign*.237,2.337),
              (-.764,sign*.264,2.376),(-.627,sign*.268,2.432),(-.596,sign*.249,2.516),
              (-.638,sign*.230,2.579)],
             [(.066,.062),(.070,.059),(.059,.053),(.042,.043),(.026,.030),(.016,.017),(.001,.002)],
             material="Horn jade",ridge="Pale celadon",groove=.009)
    return head


def carved_hair(rig,a):
    colors=("Highlight","Stone","Stone","Highlight")
    for sign,_ in SIDES:
        mane=[]
        for i in range(13):
            t=i/12
            x=-1.006-.101*t
            y=sign*(.127+.108*math.sin(math.pi*t))
            z=2.144-.58*t+.030*math.cos(i*2.37)
            reach=.40+.20*math.sin(math.pi*t)+.052*math.cos(i*1.4)
            path=[(x,y,z),(x+.069,y+sign*.085,z+.038),
                  (x+reach*.45,y+sign*.142,z-.025),
                  (x+reach*.77,y+sign*.167,z-.072),
                  (x+reach,y+sign*.150,z+.014),
                  (x+reach-.079,y+sign*.126,z+.109+.031*math.sin(i*2.4))]
            mane+=carved_lock("Broad fluted white jade ruff",path,.060+.011*math.sin(math.pi*t),
                              a[colors[i%4]],(0,sign,.27))
        fixture("Flowing jade ruff",rig,"Neck",mane,ratio=.54)
        beard=[]
        for i in range(7):
            y=sign*(.018+i*.024)
            x=-1.227+i*.018
            z=1.755+i*.012
            beard.append(lock("Individual curling beard strand",
                [(x,y,z),(x-.07,y+sign*.026,z-.095),(x-.07,y+sign*.068,z-.18),
                 (x-.014,y+sign*.081,z-.255),(x+.048,y+sign*.099,z-.315)],
                .036+.005*(i%2),a[colors[i%4]],(-.68,sign*.6,.12),(1,0,.19),
                .059+.006*(i%3),130))
        fixture("Free-hanging carved beard",rig,"Jaw",beard,ratio=.44)
    plumes=[]
    arc=[(1.31,1.266),(1.52,1.205),(1.76,1.159),(1.96,1.222),(2.038,1.375),
         (2.004,1.499),(1.855,1.666),(1.784,1.841),(1.849,2.022),(2.006,2.148),
         (2.162,2.160),(2.249,2.057),(2.185,1.966)]
    sizes=[(.013,.020),(.033,.059),(.043,.078),(.045,.084),(.046,.089),
           (.046,.088),(.045,.082),(.042,.072),(.037,.066),(.033,.058),
           (.024,.043),(.015,.028),(.001,.002)]
    for i in range(9):
        azimuth=math.tau*i/9
        radial=math.sin(azimuth)
        lateral=math.cos(azimuth)
        points=[]
        for j,(x,z) in enumerate(arc):
            t=j/(len(arc)-1)
            spread=math.sin(math.pi*t*.82)**.66
            variation=.6+.4*math.sin(azimuth+1.49*t)
            # Rotate the curling tip gently between lanes, leaving air between their silhouettes.
            points.append((x+radial*(.025+.118*spread)+.043*variation*t**3,
                           -.11+lateral*(.036+.127*spread)+.041*t,
                           z+radial*.079*spread+.12*variation*t*t))
        plumes.append(fluted_ribbon("Gradually fanned S-curve jade tail lock",profile(points,sizes),
                      a[colors[i%4]],normal=(0,1,.21),sides=10,subdivisions=3))
    fixture("Interleaved curls of the jade tail",rig,"Tail.03",plumes,ratio=.49)

def plates(rig,a):
    armor(rig,a,1,"Head",(-1.191,0,2.071),(0,-.143,0),(.099,0,.089),KITE,.040,
          CLOUDS,finish=FINISH,detail=.56,fissure=True)
    armor(rig,a,2,"Chest",(-1.034,0,1.366),(0,-.352,0),(-.018,0,.280),KITE,.098,
          CLOUDS,finish=FINISH,detail=.75,fissure=True)
    # The two shoulder returns form one detachable yoke.
    shoulder=[]
    for sign,_ in SIDES:
        shoulder.append(armor_yoke_piece(rig,a,sign))
        shoulder.append(cord("Continuous yoke collar",[(-.70,sign*.385,1.65),
            (-.91,sign*.345,1.55),(-1.051,sign*.166,1.574),(-1.059,0,1.581)],
            .043,a["Celadon jade"],10,3))
    armor(rig,a,3,"Chest",(-.572,0,1.733),(.211,0,.032),(0,.375,0),SHOULDER,.047,
          CLOUDS,shoulder,finish=FINISH,detail=.68,fissure=True)


def armor_yoke_piece(rig,a,sign):
    # Use the kit's lofted relief without exporting an extra Armor node.
    from kit import shield
    result=shield(rig,a,"Jade yoke return","Chest",(-.607,sign*.373,1.572),
                  (-sign*.251,0,0),(.061,-sign*.113,.221),KITE,.068,CLOUDS,
                  finish=FINISH,detail=.67,fissure=True)
    matrix=result.matrix_world.copy()
    result.parent=None
    result.matrix_world=matrix
    return result


def sculpt(rig):
    a=guardian_palette("Baize jade","granite",details=DETAILS)
    body=torso(rig,a,LEGS,
        ([(-.899,0,1.37),(-.698,0,1.36),(-.47,0,1.404),(-.15,0,1.432),
          (.12,0,1.423),(.43,0,1.356),(.64,0,1.315),(.84,0,1.331),(1.01,0,1.382)],
         [(.191,.203),(.373,.373),(.399,.356),(.275,.257),(.203,.209),
          (.292,.265),(.341,.303),(.235,.252),(.088,.104)]),
        ([(-.61,0,1.26),(-.733,0,1.53),(-.82,0,1.77),(-.965,0,1.943)],
         [(.190,.227),(.263,.249),(.190,.165),(.112,.143)]),
        ((.196,.228,.108),(.231,.267,.105)),foot="Stone",foot_size=(.286,.295,.164),resolution=.0125,ankle_overlap=.36,tris=12500)
    head=head_details(rig,a)
    carved_hair(rig,a)
    tail_lofts(rig,a,TAIL,[(.083,.093),(.069,.076),(.059,.069),(.026,.031)])
    plates(rig,a)
    jade=Finish((.845,.851,.786),(.614,.711,.621),(.923,.936,.855),
                (.561,.741,.592),.44,.045,.08,groove_depth=.009,edge_height=.013)
    return a,[body,head],lambda:bake_relief(a,"Baize ivory jade",
        [(body,jade,jade_glyphs),(head,jade,jade_face)])


def animate(rig):
    move(rig,LEGS,attack=-.12,drop=.46,neck=19,jaw=16,tail=13,step=("Front.L",))
