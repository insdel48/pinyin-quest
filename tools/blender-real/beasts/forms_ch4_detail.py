"""Curled locks, chased bronze and raised relief for the three revised guardians."""
import math

import numpy as np
from mathutils import Vector

from common import merge, skin
from form import curl_tip
from materials import FAMILIES
from sculpt_bake import bake_sculpt
from beasts import forms_ch4 as form


def hooked_lock(name, points, profile, material, normal, *, radius, bend, angle=155):
    sections = curl_tip(form.profile(points,profile),bend,radius=radius,degrees=angle,steps=7)
    return form.sweep(name,form.smooth_path(sections,2),material,10,normal=normal,
        ripple=lambda i,t:.19*math.cos(5*t-.25*math.sin(i*.25))+.062*math.cos(10*t))


def curled_mane(rig,a,poll,*,reach,spread,horse=False):
    """Lay short hooked surface curls across longer locks rooted along the poll."""
    x,z = poll
    tint = [a[key] for key in ("Mane base","Mane crest","Mane recess")]
    for sign,side in form.SIDES:
        mane = []
        for layer,count in enumerate((10,7)):
            for i in range(count):
                t = (i+.33*layer)/count
                phase = i*2.31+layer*.98
                length = reach*(.80+.18*math.sin(math.pi*t)+.13*math.sin(phase))*(1-.25*layer)
                # Upper locks flow back over the crest; lower ones cascade along the neck.
                origin = Vector((x+.17*t+.14*layer,sign*spread*(.25+.38*t+.13*layer),
                                 z-.69*t+.033*layer))
                expansion = sign*spread*(.39-.05*layer)
                sag = .10+.23*t+.033*math.cos(phase)
                arch = .11+.075*math.sin(phase)
                points = [origin,origin+Vector((length*.21,expansion*.55,arch)),
                    origin+Vector((length*.50,expansion*.88,arch*.53-.025)),
                    origin+Vector((length*.77,expansion,sag*-.57)),
                    origin+Vector((length*.91,expansion*.94,-sag*.55-.021))]
                width = (.090-.020*layer)*(.90+.10*math.cos(phase))
                profile = [(.022,width*.52),(.059,width),(.054,width*.95),
                           (.038,width*.73),(.021,width*.45)]
                upward = i%4!=3 or layer==0
                bend = (-.23,-sign*.32,1 if upward else -1)
                mane.append(hooked_lock("Overlapping hooked mane lock",points,profile,
                    tint[(i+layer)%3],(0,sign,.15),radius=.069+.035*(1-t)+.014*math.cos(phase),
                    bend=bend,angle=168+19*math.sin(phase)))
        form.attach(rig,"Neck",f"Layered hooked mane {side}",mane,.62)
        if not horse:
            beard = []
            for i in range(4):
                root = Vector((x-.11+.078*i,sign*(.25+.027*i),z-.42-.064*i))
                points = [root,root+Vector((.076,sign*.082,-.036)),
                          root+Vector((.137,sign*.111,-.097)),
                          root+Vector((.207,sign*.094,-.116))]
                beard.append(hooked_lock("Hooked cheek flame",points,
                    [(.022,.045),(.045,.066),(.037,.055),(.020,.033)],tint[i%3],
                    (0,sign,.11),radius=.041,bend=(.11,-sign*.42,1),angle=152))
            form.attach(rig,"Head",f"Curled cheek ruff {side}",beard,.65)
    crest = []
    for i in range(5):
        y = (i-2)*spread*.24
        start = Vector((x+.036+.046*abs(i-2),y,z+.026))
        length = .43+.046*math.sin(i*2)
        points = [start,start+Vector((.102,y*.22,.097)),
            start+Vector((.235,y*.43,.108)),start+Vector((length*.85,y*.58,.061)),
            start+Vector((length,y*.62,.048))]
        crest.append(hooked_lock("Poll flame with a recurved tip",points,
            [(.032,.053),(.055,.076),(.049,.072),(.032,.057),(.020,.034)],tint[i%3],
            (0,0,1),radius=.065+(.006*i),bend=(-.27,y,1),angle=169))
    form.attach(rig,"Head","Recurved locks over the poll",crest,.73)


def chased_finish(name,base,orm,normal):
    """Keep polished gold on the flutes while staining their deep recesses."""
    form.flame_finish(name,base,orm,normal)
    if not name.startswith("Mane "):
        return
    u = np.linspace(0,math.tau,base.shape[1],endpoint=False)
    v = np.linspace(0,1,base.shape[0])[:,None]
    lows = np.clip((-.39-np.cos(5*u-.22*np.sin(v*math.tau)))*1.85,0,1)
    stain = np.array((.116,.189,.134),dtype=np.float32)
    base[:] = base*(1-.53*lows[...,None])+stain*.53*lows[...,None]
    orm[...,1] = np.clip(orm[...,1]+.105*lows,0,1)


def inlaid_bake(atlas,name,pieces,palette,tile=768):
    family = f"{name} casting"
    FAMILIES[family] = palette
    try:
        bake_sculpt(atlas,name,[(obj,tone or family,design) for obj,design,tone in pieces],tile=tile)
    finally:
        del FAMILIES[family]


def scale_relief(rig,body,a):
    """Project shallow roof-tile scutes onto the dragon's flanks."""
    pieces = []
    for sign,_ in form.SIDES:
        for row in range(6):
            z = 1.105+.085*row
            for col in range(10):
                x = .046+col*.111+.052*(row%2)
                # Four rows are the inset face, crest, raised lip, and bevel.
                rings = []
                for step,h in ((-.038,0),(.009,.009),(.041,.030),(.063,.003)):
                    row_points = []
                    for j in range(5):
                        v = (j-2)/2
                        sx = x+step-.041*v*v
                        sz = z+v*.049
                        hit,point,normal,_ = body.ray_cast((sx,sign*2,sz),(0,-sign,0))
                        if hit:
                            row_points.append(point+normal*h)
                    if len(row_points)!=5:
                        break
                    rings.append(row_points)
                if len(rings)==4:
                    mat = a["Scale lip" if (row+col)%5==0 else "Scale bronze sandstone"]
                    pieces.append(form.surface("Raised dragon scale",rings,mat,closed=False,cap=False))
    skin(merge("Overlapping carved flank scales",pieces),rig,form.body_weights)


def square_fret(a,center,u,v,bulge,material,*,paired):
    """Loft the square spiral with hard mitres instead of rounding the turns."""
    center,u,v = map(Vector,(center,u,v))
    n = u.cross(v).normalized()
    spiral = [(-.78,-.71),(.76,-.71),(.76,.72),(-.76,.72),(-.76,-.30),
              (.40,-.30),(.40,.34),(-.39,.34),(-.39,.02),(.09,.02)]
    paths = [spiral] if not paired else [
        [(side*(.44+.51*x),y) for x,y in spiral] for side in (-1,1)]
    parts = []
    for path in paths:
        rings = []
        for i,(x,y) in enumerate(path):
            p = center+u*x+v*y+n*(bulge*max(-.45,1-x*x*.72-y*y*.70)+.047)
            bx,by = path[max(0,i-1)]
            fx,fy = path[min(len(path)-1,i+1)]
            side = n.cross(u*(fx-bx)+v*(fy-by)).normalized()*(.028 if paired else .032)
            rings.append([p+side+n*.017,p-side+n*.017,p-side-n*.015,p+side-n*.015])
        parts.append(form.surface("Raised square spiral fret",rings,a[material]))
    return parts
