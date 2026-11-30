"""Sculpting primitives for carved anatomy and tapered feather or mane relief."""
import math

from mathutils import Vector

from common import cord, smooth_path, sphere, sweep


def fluted_ribbon(name, controls, material, *, normal, sides=12, subdivisions=3):
    """Loft (center, thickness, half-width) sections into a ridged, tapered vane.

    The normal points out of the broad face. One central rib and scalloped
    shoulders are built into the cross section with a constant vertex budget.
    """
    return sweep(name, smooth_path(controls, subdivisions), material, sides, normal=normal,
                 ripple=lambda i,t: .19*math.cos(4*t) + .045*math.cos(8*t+.12*i))


def lock_bundle(name, controls, materials, *, normal, spread=.85, subdivisions=3):
    """Follow a swept curve with independently tapered, converging strands."""
    points = [Vector(point) for point, _, _ in controls]
    across = Vector(normal).normalized()
    count = len(materials)
    strands=[]
    for lane,material in enumerate(materials):
        offset = (2*lane+1)/count-1
        path=[]
        for i,(point,thickness,width) in enumerate(controls):
            tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            sideways=tangent.cross(across).normalized()
            fraction=i/(len(points)-1)
            travel=offset*width*spread*(.74+.38*fraction)
            raised=.28*thickness*(1-abs(offset))
            extension=offset*.034*fraction**4
            path.append((Vector(point)+sideways*travel+across*raised+tangent*extension,
                         max(.0006,thickness*(1-.28*abs(offset))),
                         max(.0008,width*(1.38 if count>1 else 1)/count)))
        strands.append(fluted_ribbon(name,path,material,normal=normal,sides=9,subdivisions=subdivisions))
    return strands


def feather_row(name, roots, tips, material_for, *, normal, half_width, camber=.04, bend=(0,0,0)):
    """Arrange one overlapping row of separate tapered feathers along two contours."""
    lift = Vector(normal).normalized()*camber
    bow = Vector(bend)
    feathers=[]
    for index,(start,end) in enumerate(zip(roots,tips,strict=True)):
        a,b = Vector(start),Vector(end)
        width = half_width*(.85+.15*math.sin(math.pi*(index+.5)/len(roots)))
        depth = width*.26
        controls = [
            (a,.006,.009), (a.lerp(b,.22)+lift+bow*.64,depth,width*.70),
            (a.lerp(b,.54)+lift*.83+bow,depth*.91,width),
            (a.lerp(b,.81)+lift*.45+bow*.54,depth*.56,width*.67),
            (b,.0008,.0017),
        ]
        feathers.append(fluted_ribbon(name,controls,material_for(index),normal=normal,sides=10,subdivisions=3))
    return feathers


def jointed_limb(name, joints, sections, material):
    """Loft a continuous limb through joints and segment-relative cross sections."""
    start,knee,ankle=map(Vector,joints[:3])
    guides=(start,knee,ankle,Vector(joints[3]))
    controls=[(guides[segment].lerp(guides[segment+1],t),width,depth)
              for segment,t,width,depth in sections]
    return sweep(name,smooth_path(controls,3),material,20,normal=(0,1,0))


def cloven_hoof(toe, material, *, width=.16, length=.225, height=.14):
    """Create two bevelled, flat-bottom toes with an open cleft at the leading edge."""
    x,y,_ = toe
    parts=[]
    for sign in (-1,1):
        center=y+sign*width*.265
        controls=[
            ((x+length*.32,center,.004),width*.231,length*.465),
            ((x+length*.32,center,.020),width*.242,length*.47),
            ((x+length*.41,center,.072),width*.236,length*.40),
            ((x+length*.60,y+sign*width*.23,height*.79),width*.214,length*.30),
            ((x+length*.71,y+sign*width*.19,height),width*.163,length*.23),
        ]
        part=sweep("Bevelled cloven toe",controls,material,18,normal=(0,1,0))
        for vertex in part.data.vertices:
            vertex.co.z=max(.001,vertex.co.z)
        parts.append(part)
    return parts


def feline_skull(origin, scale, stone):
    """Construct overlapping round cranium, short muzzle, zygoma and orbital ridges."""
    offset = Vector(origin)
    def point(coords):
        return offset+Vector(tuple(a*b for a,b in zip(coords,scale)))
    def ellipsoid(name,center,radii,rotation=None):
        return sphere(name,point(center),tuple(a*b for a,b in zip(radii,scale)),
                      stone,25,14,rotation=rotation)

    parts=[
        ellipsoid("Rounded feline cranium",(.042,0,.038),(.271,.235,.238),(0,-.15,0)),
        ellipsoid("Short wide feline nose bridge",(-.168,0,-.023),(.152,.164,.120),(0,-.21,0)),
    ]
    for sign in (-1,1):
        parts += [
            ellipsoid("Zygomatic arch",(-.022,sign*.181,-.062),(.210,.117,.108),(0,-.15,sign*.16)),
            ellipsoid("Muzzle whisker pad",(-.252,sign*.087,-.112),(.132,.106,.078),(0,.17,sign*.16)),
            ellipsoid("Raised orbital plane",(-.100,sign*.170,.095),(.154,.084,.079),(0,-.25,sign*.33)),
        ]
    return parts


def spiral_relief(name, center, axes, start_radius, end_radius, turns, thickness, material):
    """A single tapered volute in a plane, suitable for wing shoulders or horn collars."""
    origin,u,v=map(Vector,(center,*axes))
    steps=round(turns*22)
    path=[]
    for index in range(steps+1):
        t=index/steps
        theta=math.tau*turns*t
        radius=start_radius+(end_radius-start_radius)*t
        point=origin+radius*(u*math.cos(theta)+v*math.sin(theta))
        width=thickness*(.47+.53*math.sin(math.pi*(t*.78+.15)))
        path.append((point,width,width))
    return sweep(name,path,material,8,normal=u.cross(v))


def curl_tip(sections, turn_towards, *, radius, degrees=175, steps=8):
    """Continue a ribbon's tangent into a smooth, fully tapered hook."""
    center=Vector(sections[-1][0])
    forward=(center-Vector(sections[-2][0])).normalized()
    side=Vector(turn_towards)
    side=(side-forward*side.dot(forward)).normalized()
    thickness,width=sections[-1][1:]
    arc=[]
    for index in range(1,steps+1):
        t=index/steps
        theta=math.radians(degrees)*t
        point=center+radius*(forward*math.sin(theta)+side*(1-math.cos(theta)))
        arc.append((point,max(.0008,thickness*(1-t)**.71),
                    max(.001,width*(1-t)**.63)))
    return [*sections,*arc]
