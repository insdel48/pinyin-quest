"""Chased bronze locks for Chiwen and Chaofeng."""
import math

import bpy
import numpy as np
from mathutils import Vector

from common import smooth_path, sweep
from beasts.forms_ch3 import SIDES, mount

LOCK_METAL = ("Chased copper locks", (.44,.285,.158), .50,.68,"metal",0)


def lock_finish(label, base, orm, normal):
    if label != LOCK_METAL[0]:
        return
    v,u=np.mgrid[0:1:complex(len(base)),0:1:complex(len(base))]
    phase=math.tau*(4*u+.07*np.sin(4*v))
    groove=(.5-.5*np.cos(phase))**2.55
    fine=.5+.5*np.sin(math.tau*(12*u+.18*np.sin(4*v)))
    verdigris=groove*(.58+.19*np.cos(17*v+8*u)+.13*fine)
    bronze=np.array((.50,.333,.195))
    oxide=np.array((.061,.161,.125))
    mottling=.92+.20*(base[:,:,0]-.39)+.10*np.sin(57*v+12*u)*np.sin(30*u)
    base[:]=mottling[:,:,None]*(bronze+verdigris[:,:,None]*(oxide-bronze))
    orm[:,:,0]*=1-.25*groove
    orm[:,:,1]=.38+.30*groove
    orm[:,:,2]=.76-.31*groove
    normal[:,:,0]=np.clip(normal[:,:,0]+.105*np.sin(phase)+.035*(fine-.5),0,1)


def lock(name, points, width, atlas, normal):
    """Carve a bulbous root, four longitudinal ridges and a fine returning tip."""
    proportions=((.59,.64),(.86,.93),(.79,.83),(.56,.57),(.35,.35),(.16,.15),(.013,.010))
    path=[(point,width*u,width*v) for point,(u,v) in zip(points,proportions,strict=True)]
    return sweep(name,smooth_path(path,3),atlas[LOCK_METAL[0]],sides=12,normal=normal,
                 ripple=lambda i,t:.171*math.cos(4*t+.16*math.sin(i*.38))+.044*math.cos(8*t))


def remove_stock_ruff(rig):
    """Replace the generic ruff created by animal_head in these two sculpts."""
    for piece in tuple(rig.children):
        if piece.name.startswith("Close layered flame mane "):
            bpy.data.objects.remove(piece,do_unlink=True)


def crowned_mane(rig, atlas, origin, scale, *, reach, width, rows, ratio=.52):
    """Fan rows around the occiput. Long lower curls turn beneath the cheek."""
    def point(x,y,z):
        return tuple(o+p*s for o,p,s in zip(origin,(x,y,z),scale))
    crown=[]
    for sign,side in SIDES:
        locks=[]
        for tier,count in enumerate(rows):
            for i in range(count):
                t=(i+.38*(tier%2))/(count-.45)
                x=-.273+.157*t+.112*tier
                y=sign*(.137+.102*math.sin(math.pi*t*.79)+.028*tier)
                z=.279-.556*t+.050*tier
                phase=2.38*i+1.41*tier
                length=reach*(.71+.34*math.sin(math.pi*t)+.145*tier+.092*math.sin(phase))
                roll=(.118+.065*(.5+.5*math.cos(phase)))*(1 if (i+2*tier)%5<3 else -1)
                drop=.09-.21*t+.039*math.sin(phase)
                spread=sign*(.148-.021*tier)
                places=[point(x,y,z),point(x+.19*length,y+.55*spread,z+.081-.061*t),
                        point(x+.46*length,y+spread,z+.018+drop*.65),
                        point(x+.73*length,y+spread*1.14,z-.047+drop),
                        point(x+.96*length,y+spread*1.03,z-.056+drop+roll*.48),
                        point(x+1.03*length,y+spread*.86,z+drop+roll*.97),
                        point(x+.88*length,y+spread*.74,z+.018+drop+roll*1.27)]
                locks.append(lock("Hooked bronze lock",places,width*(.83+.14*math.cos(phase)+.07*tier),
                                  atlas,(0,sign,.16)))
        mount(rig,"Head","Layered chased mane "+side,locks,ratio)
        for i in range(4):
            y=(.023+.047*i)*sign
            x=-.191+.07*i
            z=.234+.016*i
            crown.append(lock("Copper crest rolling off the occiput",
                [point(x,y,z),point(x+.09,y+sign*.021,z+.119),
                 point(x+.23,y+sign*.047,z+.178),point(x+.38,y+sign*.058,z+.159),
                 point(x+.52,y+sign*.063,z+.197),point(x+.57,y+sign*.054,z+.277),
                 point(x+.49,y+sign*.049,z+.309)],width*(.89-.10*i),atlas,(0,0,1)))
    mount(rig,"Head","Crown of overlapping bronze curls",crown,.62)
