"""Grooved bronze flame locks used by Kui and Dangkang."""
import math

import numpy as np

from common import smooth_path, sweep, value_noise


def flame_lock(name, points, width, material, normal, *, fullness=.74):
    """Sweep a full cross-section through a hand-shaped curl and taper it to a point."""
    # Keep mass through the bend, then taper rapidly along the returning hook.
    spans=(.53,.97,1,.87,.64,.39,.16,.013)
    sections=[(p,width*s*fullness,width*s) for p,s in zip(points,spans,strict=True)]
    return sweep(name,smooth_path(sections,3),material,12,normal=normal,
                 ripple=lambda i,t:.16*math.cos(4*t)+.07*math.cos(8*t+.21*math.sin(i*.34)))


def mane_finish(paint, labels):
    """Polish the lobes of the casting and settle muted verdigris into its flutes."""
    def finish(name,base,orm,normal):
        paint(name,base,orm,normal)
        if name not in labels:
            return
        n=len(base)
        v,u=np.mgrid[:n,:n]/max(1,n-1)
        rng=np.random.default_rng(774)
        flecks=value_noise(rng,n,31)
        grain=value_noise(rng,n,79)
        phase=math.tau*4*u+.11*np.sin(12*v)
        hollow=(.5-.5*np.cos(phase))**3
        patina=np.clip(hollow*(.42+.36*flecks+.15*(1-v)),0,.61)
        burnish=(.5+.5*np.cos(phase))**4*(.80+.20*np.sin(math.pi*v))
        bronze=base*(1+.22*burnish[...,None]-.49*hollow[...,None]+.12*grain[...,None])
        base[:]=bronze*(1-patina[...,None])+np.array((.148,.204,.166))*patina[...,None]
        orm[:,:,1]=np.clip(orm[:,:,1]+.25*hollow-.19*burnish,0,1)
        orm[:,:,2]=np.clip(orm[:,:,2]-.25*patina,0,1)
        dy,dx=np.gradient(-.33*hollow+.14*grain+.058*flecks)
        normal[:,:,0]=np.clip(normal[:,:,0]+dx*.54,0,1)
        normal[:,:,1]=np.clip(normal[:,:,1]+dy*.54,0,1)
    return finish
