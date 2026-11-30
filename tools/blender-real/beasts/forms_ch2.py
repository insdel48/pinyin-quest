"""Lofted anatomy, chased ornaments and surface baking for the five guardians."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from bake import bleed, rasterize
from bronze import line_distance
from common import TextureAtlas, bone_parent, cord, merge, simplify, skin, smooth_path, sphere, sweep, value_noise
from form import cloven_hoof, curl_tip, fluted_ribbon, jointed_limb
from kit import animate_clips, armor, cast_union, guardian_rig, joint_chain, leg_names, profile, rotation, transition, violet_eye

from materials import FAMILIES
from sculpt_bake import SCULPT_MATERIAL, bake_sculpt

SIDES = ((1, "L"), (-1, "R"))
HEX = [(.88,.49),(0,1),(-.88,.49),(-.88,-.49),(0,-1),(.88,-.49)]
KITE = [(0,1),(-.57,.83),(-.94,.53),(-1,.22),(-.80,-.42),(-.34,-.67),
        (0,-1),(.34,-.67),(.80,-.42),(1,.22),(.94,.53),(.57,.83)]
THUNDER = [
    [(-.78,.43),(-.53,.43),(-.53,.62),(-.22,.62),(-.22,.35),(-.39,.35),(-.39,.12),(-.13,.12),(-.13,-.22)],
    [(.78,.43),(.53,.43),(.53,.62),(.22,.62),(.22,.35),(.39,.35),(.39,.12),(.13,.12),(.13,-.22)],
    [(0,.33),(-.15,-.04),(.13,-.04),(-.11,-.53),(0,-.64),(.21,-.21)],
]
CLOUDS = [
    [(-.79,.22),(-.66,.44),(-.35,.53),(-.12,.38),(-.18,.16),(-.43,.15),(-.49,.29),(-.32,.34)],
    [(.79,.22),(.66,.44),(.35,.53),(.12,.38),(.18,.16),(.43,.15),(.49,.29),(.32,.34)],
    [(-.59,-.05),(-.42,-.24),(-.16,-.29),(0,-.61),(.16,-.29),(.42,-.24),(.59,-.05)],
    [(0,.61),(-.12,.40),(0,.20),(.12,.40),(0,.61)],
]
ROYAL = [[(-.46,.53),(.46,.53)],[(-.36,.21),(.36,.21)],
         [(-.51,-.18),(.51,-.18)],[(0,.53),(0,-.18)]]


def swatch(name, rgb, rough=.55, metal=.12, kind="granite"):
    return name, rgb, rough, metal, kind, 0


def abraded_swatches(*names):
    """Corrosion pits and directional wear on exposed cast fittings."""
    def finish(name,base,orm,normal):
        if name not in names:
            return
        size=len(base)
        rng=np.random.default_rng(206)
        grain=value_noise(rng,size,79)
        patina=value_noise(rng,size,17)
        v,u=np.mgrid[:size,:size]*(math.tau/size)
        scratch=np.maximum(0,np.cos(31*u+.5*np.sin(7*v)))**8
        pits=np.clip((grain+.28*patina-.12)*1.6,0,.55)
        oxidized=np.clip((patina-.16)*.67,0,.42)
        base[:]=np.clip(base*(1-.46*pits[:,:,None])+oxidized[:,:,None]*
                        (np.array((.176,.228,.185))-base),0,1)
        orm[:,:,1]=np.clip(orm[:,:,1]+.37*pits-.11*scratch,0,1)
        dy,dx=np.gradient(.38*pits-.12*scratch)
        normal[:,:,0]=np.clip(normal[:,:,0]+dx*.35,0,1)
        normal[:,:,1]=np.clip(normal[:,:,1]+dy*.35,0,1)
    return finish


def loft(name, points, radii, material, *, normal=(0,1,0), sides=24, ripple=None):
    return sweep(name,smooth_path(profile(points,radii),4),material,sides,normal=normal,ripple=ripple)


def fixture(name, rig, bone, pieces, *, ratio=1):
    obj=merge(name,pieces) if len(pieces)>1 else pieces[0]
    obj.name=name
    if ratio<1:
        simplify(obj,ratio)
    return bone_parent(obj,rig,bone)


def fitted_plate(rig,a,index,bone,carrier,center,u,v,outline,bulge,pattern,additions=(),
                 *,stand_off=.035,**options):
    """Seat a relief plate on the tangent patch of its underlying casting."""
    plate=armor(rig,a,index,bone,center,u,v,outline,bulge,pattern,additions,**options)
    cast=carrier.matrix_world
    mesh=carrier.data
    tree=BVHTree.FromPolygons([cast@vertex.co for vertex in mesh.vertices],
                             [tuple(face.vertices) for face in mesh.polygons])
    center,u,v=map(Vector,(center,u,v))
    normal=u.cross(v).normalized()
    denom=u.length_squared*v.length_squared-u.dot(v)**2
    to_world=plate.matrix_world
    to_local=to_world.inverted()
    for vertex in plate.data.vertices:
        point=to_world@vertex.co
        delta=point-center
        x=(delta.dot(u)*v.length_squared-delta.dot(v)*u.dot(v))/denom
        y=(delta.dot(v)*u.length_squared-delta.dot(u)*u.dot(v))/denom
        plane=center+x*u+y*v
        hit,_,_,_=tree.ray_cast(plane+normal*.60,-normal,1.12)
        if hit is not None:
            base=bulge*max(-.45,1-x*x*.72-y*y*.70)
            distance=(hit-plane).dot(normal)
            offset=max(-.30,min(.29,distance-base))+stand_off
            vertex.co=to_local@(point+normal*offset)
    plate.data.update()
    return plate


def legs_from(front, hind, *, stagger=.07, splay=None):
    legs = {}
    for family, leg in (("Front",front),("Hind",hind)):
        for sign, side in SIDES:
            legs[f"{family}.{side}"] = tuple(
                (x+(stagger if side=="R" else 0), sign*(y if splay is None else splay[i]),z)
                for i,(x,y,z) in enumerate(leg))
    return legs


def rig_for(root, name, joints, tail, legs, extra=()):
    spine,chest,neck,head,jaw,chin = joints
    bones = [("Spine",spine,chest,"Master"),("Chest",chest,neck,"Spine"),
             ("Neck",neck,head,"Chest"),("Head",head,jaw,"Neck"),("Jaw",jaw,chin,"Head")]
    bones += joint_chain("Spine",("Tail.01","Tail.02","Tail.03"),tail)
    chains = [(leg_names(label), points) for label, points in legs.items()]
    return guardian_rig(root,name,bones+list(extra),chains)


def torso(rig, atlas, legs, trunk, neck, leg_sizes, *, foot, hoof=False, stone="Stone", claw="Claw",
          foot_size=(.23,.27,.18), resolution=.013, tris=13800, extras=(), ankle_overlap=.43):
    """Join the ribcage, neck, haunch and leg sculpts before weighting the continuous casting."""
    parts = [
        loft("Rib cage, waist and pelvic arc",*trunk,atlas[stone],normal=(0,0,1),sides=36),
        loft("Withers flowing into the neck",*neck,atlas[stone],sides=29),
        *extras,
    ]
    for label, points in legs.items():
        hip,knee,ankle,toe = map(Vector,points)
        front = label.startswith("Front")
        width,depth,knuckle = leg_sizes[0 if front else 1]
        medial = Vector((0,-math.copysign(width*.28,hip.y),width*.55))
        sections = [
            (0,0,width*.82,depth*.92),(0,.18,width,depth),(0,.38,width*.94,depth*.97),
            (0,.58,width*.74,depth*.79),(0,.80,width*.56,depth*.62),(0,.98,knuckle,knuckle*1.15),
            (1,.11,knuckle*1.08,knuckle*1.23),(1,.29,knuckle*.92,knuckle),
            (1,.58,knuckle*.65,knuckle*.77),(1,.79,knuckle*.70,knuckle*.80),
            (1,.99,knuckle*.93,knuckle*1.03),(2,ankle_overlap,knuckle*.91,knuckle*.99),
        ]
        parts.append(jointed_limb("Carved shoulder and fetlock" if front else "Haunch, stifle and hock",
                                  (hip+medial,knee,ankle,toe),sections,atlas[stone]))
        lateral=Vector((0,math.copysign(1,hip.y),0))
        belly=hip.lerp(knee,.26)+lateral*width*.27
        parts.append(sphere("Triceps relief" if front else "Vastus and flank relief",belly,
            (depth*.80,width*.76,(hip-knee).length*.36),atlas[stone],20,12,
            rotation=(0,math.atan2(hip.x-knee.x,hip.z-knee.z),0)))
        knee_cap=knee+Vector((-.014 if front else -.028,0,.027))+lateral*knuckle*.26
        parts.append(sphere("Carved knee ridge",knee_cap,(knuckle*.94,knuckle*.89,knuckle*.99),
                           atlas[stone],16,10))
        w,length,h=foot_size
        if hoof:
            pieces=cloven_hoof(toe,atlas[foot],width=w,length=length,height=h)
            for part in pieces:
                part.name="Cleft of the two bevelled toes"
            for s in (-1,1):
                pieces.append(cord("Worn hoof wall ridge",
                    [(toe.x+length*.63,toe.y+s*w*.45,h*.86),
                     (toe.x+length*.13,toe.y+s*w*.46,h*.45),
                     (toe.x-length*.047,toe.y+s*w*.36,h*.18)],.010,atlas[claw],7,2))
        else:
            pieces=paw(toe,w,length,h,atlas[foot],atlas[claw])
        fixture("Articulated foot "+label,rig,leg_names(label)[2],pieces)
    midpoint=(trunk[0][2][0]+trunk[0][-3][0])*.5

    def weights(v):
        x,y,z=v
        label=("Front." if x<midpoint else "Hind.")+("L" if y>0 else "R")
        hip,knee,ankle,_ = legs[label]
        lateral = transition(max(0,abs(hip[1])-leg_sizes[label.startswith("Hind")][0]*.9),
                             abs(hip[1])+.10,abs(y))
        leg = 1-transition(knee[2]+.10,hip[2]+.09,z)
        leg = max(leg,(1-transition(hip[2]-.04,hip[2]+.20,z))*.60*lateral)
        shin=1-transition(knee[2]-.10,knee[2]+.16,z)
        neck_blend = transition(neck[0][0][2],neck[0][-1][2]-.04,z)*(1-transition(
            neck[0][0][0]-.14,neck[0][0][0]+.32,x))
        chest = 1-transition(trunk[0][2][0],midpoint+.13,x)
        return {"Spine":(1-chest)*(1-neck_blend)*(1-leg),
                "Chest":chest*(1-neck_blend)*(1-leg),"Neck":neck_blend*(1-leg),
                leg_names(label)[0]:leg*(1-shin),leg_names(label)[1]:leg*shin}

    casting=cast_union("Continuous carved anatomy",parts,atlas[stone],resolution,tris)
    return skin(casting,rig,weights)


def paw(toe,width,length,height,body,claw):
    x,y,_=toe
    parts=[sphere("Plantar pad",(x+length*.23,y,height*.52),(length*.57,width*.50,height*.51),body,22,12)]
    for index in range(4):
        spread=(index-1.5)/1.5
        dx=length*(.012+.14*abs(spread)**1.9)
        cy=y+spread*width*.365
        parts.append(sphere("Knuckled toe",(x+dx-length*.081,cy,height*.34),
                            (length*.28,width*.121,height*.33),body,14,9))
        parts.append(loft("Hooked claw",[(x+dx-length*.18,cy,height*.55),(x+dx-length*.30,cy,height*.45),
                      (x+dx-length*.40,cy,height*.23),(x+dx-length*.46,cy,height*.055)],
                      [(width*.100,height*.25),(width*.096,height*.23),(width*.061,height*.15),(.002,.002)],
                      claw,sides=9))
    for part in parts[2::2]:
        for vert in part.data.vertices:
            vert.co.z=max(.001,vert.co.z)
    return parts


def eyes(rig,a,pos,*,size=1):
    for sign,_ in SIDES:
        violet_eye(rig,a,(pos[0],sign*pos[1],pos[2]),sign,"Head","Highlight","Recess",size=size)


def ears(rig,a,base,tip,*,width=.10,stone="Stone"):
    pieces=[]
    for sign,_ in SIDES:
        b=Vector((base[0],sign*base[1],base[2]))
        t=Vector((tip[0],sign*tip[1],tip[2]))
        n=Vector((-.84,sign*.38,.18))
        for inset,shift,material,start,end in ((1,0,stone,0,1),(.64,width*.31,"Recess",.23,.86)):
            p=b.lerp(t,start)+n*shift
            q=b.lerp(t,end)+n*shift
            pieces.append(fluted_ribbon("Tapered pinna and concha",profile(
                [p,p.lerp(q,.33),p.lerp(q,.69),q],
                [(width*.08,width*.38*inset),(width*.39*inset,width*inset),
                 (width*.25*inset,width*.76*inset),(.003,.004)]),a[material],normal=n))
    fixture("Paired ears",rig,"Head",pieces)


def horn(rig,a,name,points,sizes,*,bone="Head",material="Metal",ridge="Rim",groove=.018,normal=(0,1,0)):
    path=smooth_path(profile(points,sizes),5)
    pieces=[sweep(name,path,a[material],25,normal=normal,
                  ripple=lambda i,t:.057*math.cos(7*t+i*.22)+.028*math.cos(i*1.25))]
    for j in range(3,len(path)-5,3):
        pos,w,d=path[j]
        tangent=(Vector(path[j+1][0])-Vector(path[j-1][0])).normalized()
        u=Vector(normal)
        u=(u-u.dot(tangent)*tangent).normalized()
        v=tangent.cross(u)
        loop=[Vector(pos)+u*w*1.01*math.cos(t)+v*d*1.01*math.sin(t)+tangent*w*.14*math.sin(t*2)
              for t in (math.tau*i/22 for i in range(23))]
        pieces.append(cord("Hammered growth collar",loop,groove*(1-j/len(path)),a[ridge],6))
    return fixture(name,rig,bone,pieces,ratio=.65)


def lock(name, coords, width, material, normal, turn, curl, degrees=130):
    controls=profile(coords,[(width*.15,width*.32),(width*.40,width*.81),
                             (width*.53,width),(width*.37,width*.68),(width*.29,width*.47)])
    return fluted_ribbon(name,curl_tip(controls,turn,radius=curl,degrees=degrees,steps=6),
                         material,normal=normal,sides=9,subdivisions=3)


def tail_lofts(rig,a,guide,radii,*,material="Stone",stripe=None,scute=None):
    subdivisions=6 if scute else 4
    samples=smooth_path(profile(guide,radii),subdivisions)
    for i in range(3):
        start=max(0,i*subdivisions-1)
        end=min(len(samples),(i+1)*subdivisions+2)
        path=samples[start:end]
        pieces=[sweep("Tapered articulated tail",path,a[material],20,normal=(0,1,0))]
        if stripe:
            for j in range(1,len(path)-1,2):
                section=[(p,w*1.018,d*1.018) for p,w,d in path[j:j+2]]
                pieces.append(sweep("Inlaid tail band",section,a[stripe],20,normal=(0,1,0),cap=False))
        if scute:
            for j in range(1,len(path)-2):
                for lane in range(7):
                    angle=(lane+.5*(j%2))*math.tau/7
                    points=[]
                    for k,t in ((j,angle-.42),(j+1,angle-.20),(j+1,angle+.20),(j,angle+.42)):
                        center,w,d=path[k]
                        tangent=(Vector(path[k+1][0])-Vector(path[k-1][0])).normalized()
                        u=Vector((0,1,0))
                        u=(u-u.dot(tangent)*tangent).normalized()
                        v=tangent.cross(u)
                        points.append(Vector(center)+u*(w*1.018*math.cos(t))+v*(d*1.018*math.sin(t)))
                    pieces.append(cord("Small overlapping tail scute",points,.0064,a[scute],5))
        fixture("Tail casting "+str(i+1),rig,f"Tail.{i+1:02d}",pieces)


def sculpt_castings(atlas,name,sections,*,tile=768,relief_tint=0):
    """Bake the kit's patina and AO, then tint the chased metal or mineral inlays."""
    recipes=[]
    polished={}
    for index,(obj,colors,field) in enumerate(sections):
        base,mark,rough,metal,mark_metal=colors
        bright=tuple(min(1,c+.11) for c in base)
        stain=tuple(c*.77 for c in base)
        if metal>.40:
            stain=(base[0]*.51,base[1]*.76,base[2]*.69)
        family=f"{name} cast {index}"
        polished[family]=(base,bright,stain,rough,metal)

        def relief(x,y,z,nx,ny,nz,field=field):
            mask,depth=field(x,y,z,nx,ny,nz)
            return np.maximum(mask*.18,-depth*.67),np.maximum(depth,0)*.65+mask*.14

        recipes.append((obj,family,relief))
    FAMILIES.update(polished)
    try:
        bake_sculpt(atlas,name,recipes,tile=tile)
    finally:
        for family in polished:
            del FAMILIES[family]

    baked=bpy.data.materials[SCULPT_MATERIAL]
    nodes=[n for n in baked.node_tree.nodes if n.type=="TEX_IMAGE"][:2]
    images=[node.image for node in nodes]
    textures=[np.empty((tile,2*tile,4),dtype=np.float32) for _ in images]
    for image,pixels in zip(images,textures,strict=True):
        image.pixels.foreach_get(pixels.ravel())

    for index,(obj,colors,field) in enumerate(sections):
        base,mark,_,_,mark_metal=colors
        mesh=obj.data
        uv=mesh.uv_layers.active.data
        packed=np.empty(len(uv)*2,dtype=np.float32)
        uv.foreach_get("uv",packed)
        local=packed.reshape(-1,2).copy()
        local[:,0]=(local[:,0]*2*tile-index*tile-3)/(tile-6)
        local[:,1]=(local[:,1]*tile-3)/(tile-6)
        uv.foreach_set("uv",local.ravel())
        try:
            transform=obj.matrix_world
            positions=[tuple(transform@v.co) for v in mesh.vertices]
            normals=[tuple(transform.to_3x3()@v.normal) for v in mesh.vertices]
            maps,occupied=rasterize(mesh,tile,np.column_stack((positions,normals)).astype(np.float32))
        finally:
            uv.foreach_set("uv",packed)

        mask,depth=field(*maps.transpose(2,0,1))
        if not np.isfinite(mask).all():
            raise ValueError(f"{name}: pigment field contains a non-finite value")
        coverage=bleed(np.clip(mask,0,1),occupied,9)
        columns=slice(index*tile,(index+1)*tile)
        color,orm=(pixels[:,columns,:3] for pixels in textures)
        tint=color*(np.asarray(mark)/np.maximum(.02,base))
        color[:]=np.clip(color+(tint-color)*coverage[...,None],0,1)
        if relief_tint:
            contrast=bleed(np.clip(depth,-1,1),occupied,9)
            color[:]=np.clip(color*(1+relief_tint*contrast[...,None]),0,1)
        orm[:,:,1]=np.clip(orm[:,:,1]-.12*coverage,0,1)
        orm[:,:,2]+=coverage*(mark_metal-orm[:,:,2])

    for node,previous,pixels in zip(nodes,images,textures,strict=True):
        node.image=TextureAtlas.pack_image(previous.name+" and inlay",pixels,previous.colorspace_settings.name)
        bpy.data.images.remove(previous)


def trace(x,z,paths,width,soft=.012):
    dist=np.full(x.shape,10,dtype=np.float32)
    for path in paths:
        dist=np.minimum(dist,line_distance(x,z,path))
    return np.clip((width+soft-dist)/soft,0,1)


def normal_mark(x,y,z,nx,ny,nz):
    return np.zeros_like(x),np.zeros_like(z)


def move(rig,legs,*,attack,drop,chest=12,neck=16,jaw=19,tail=14,step=(),shell=False):
    pitch=(0,1,0)
    def pose(x=0,z=0,c=0,n=0,h=0,j=0,t=0,feet=None):
        p={"Master":rotation(pitch,0,(x,0,z)),"Spine":rotation(pitch,c*.22),
           "Chest":rotation(pitch,c),"Neck":rotation(pitch,n),"Head":rotation(pitch,h),
           "Jaw":rotation(pitch,j),"Tail.01":rotation((0,0,1),t),
           "Tail.02":rotation(pitch,-t*.64),"Tail.03":rotation((0,0,1),-t*.51)}
        return p,feet or {}
    stand=pose()
    coil=pose(x=.035,z=-drop*.23,c=-chest*.54,n=-neck*.51,h=8,t=tail*.52)
    call=pose(z=-.012,c=chest,n=neck,h=8,j=-jaw,t=-tail)
    forward=pose(x=attack,z=-drop*.32,c=-chest*1.13,n=-neck*.78,h=5,j=-jaw*.63,t=tail,
                 feet={label:(attack*1.8,0,.16 if i==0 else .08) for i,label in enumerate(step)})
    recover=pose(x=attack*.43,z=-drop*.24,c=-chest*.51,n=-neck*.30,h=4,j=-jaw*.18,t=-tail*.6,
                 feet={label:(attack*.61,0,.025) for label in step})
    recoil=pose(x=.065,z=-drop*.18,c=chest*.90,n=neck*.56,h=-21,j=-jaw*.4,t=tail*1.2)
    down=pose(z=-drop,c=-chest*.88,n=-neck*1.47,h=-7,j=-jaw*.20,t=-tail*1.3,
              feet={} if shell else {"Front.L":(-.125,0,.015),"Front.R":(-.106,0,.012)})
    animate_clips(rig,{
        "Idle":{0:stand,16:pose(z=-.012,c=1.7,n=3,h=-2,t=tail*.67),30:stand,
                45:pose(z=-.019,c=-2,n=-3,h=2,t=-tail*.56),60:stand},
        "Roar":{0:stand,7:coil,15:call,23:call,28:recoil,32:stand},
        "Attack":{0:stand,4:coil,10:forward,14:recover,20:stand},
        "Hit":{0:stand,3:recoil,6:coil,10:stand},
        "Defeat":{0:stand,5:recoil,12:coil,27:down,31:down,36:down},
    },[(leg_names(label),points) for label,points in legs.items()])


def feline_face(rig,a,origin,scale,*,fangs=.11,jaw_drop=0):
    """Build the short cat muzzle, independently hinged jaw and whisker pads."""
    from form import feline_skull

    def point(x,y,z):
        return tuple(o+s*p for o,s,p in zip(origin,scale,(x,y,z)))

    stone=a["Stone"]
    head=cast_union("Fused cheekbone, muzzle and forehead",feline_skull(origin,scale,stone),
                    stone,.0085*scale[0],5100)
    bone_parent(head,rig,"Head")
    sx,sy,sz=scale
    nose=loft("Broad triangular nose leather",[point(-.380,0,-.073),point(-.393,0,-.048),
              point(-.382,0,-.013)],[(.045*sy,.023*sx),(.099*sy,.026*sx),(.081*sy,.021*sx)],
              a["Recess"],sides=22)
    face=[nose,cord("Philtrum",[point(-.399,0,-.057),point(-.399,0,-.124),
                          point(-.375,0,-.153)],.008*sy,a["Recess"],7)]
    jaw=[loft("Lower jaw and chin",[point(-.37,0,-.178-jaw_drop),
              point(-.245,0,-.209-jaw_drop*.66),point(-.06,0,-.172-jaw_drop*.17)],
              [(.068*sy,.029*sz),(.15*sy,.055*sz),(.144*sy,.066*sz)],stone,sides=23),
         sphere("Mouth cavity",point(-.207,0,-.159-jaw_drop*.41),
                (.161*sx,.119*sy,(.018+.33*jaw_drop)*sz),a["Recess"],21,10)]
    for sign,_ in SIDES:
        face.append(cord("Dark curve of the curled lip",[point(-.380,sign*.047,-.143),
            point(-.345,sign*.130,-.158),point(-.278,sign*.184,-.153),
            point(-.170,sign*.223,-.124)],.009*sy,a["Recess"],8,3))
        face.append(loft("Ivory upper canine",[point(-.304,sign*.132,-.139),point(-.307,sign*.137,-.181),
                    point(-.282,sign*.136,-.14-fangs)],[(.026*sy,.028*sx),(.025*sy,.023*sx),(.001,.002)],
                    a["Highlight"],sides=12))
        for index in range(5):
            i,j=index%3,index//3
            face.append(sphere("Whisker follicle",point(-.345+.048*i,sign*(.153+.020*i),-.099-.034*j),
                               (.009*sx,.008*sy,.008*sz),a["Recess"],7,5))
    fixture("Muzzle, whisker pores and upper canines",rig,"Head",face)
    fixture("Hinged jaw",rig,"Jaw",jaw)
    eyes(rig,a,point(-.185,.234,.098),size=sy*.90)
    return head


def carved_lock(name,points,width,body,normal,*,edge=None):
    """A broad flame-shaped lock with a thick root, fluted face and swept tip."""
    widths=(.62,1.0,.91,.67,.37,.018)
    depths=(.29,.48,.40,.33,.19,.015)
    path=smooth_path(profile(points,[(width*d,width*w) for d,w in zip(depths,widths)]),4)
    pieces=[sweep(name,path,body,15,normal=normal,
                  ripple=lambda i,t:.16*math.cos(5*t+.19*math.sin(i*.48))+.064*math.cos(10*t))]
    if edge is not None:
        ridge=[]
        for i,(center,depth,span) in enumerate(path):
            delta=Vector(path[min(i+1,len(path)-1)][0])-Vector(path[max(0,i-1)][0])
            tangent=delta.normalized()
            front=Vector(normal)-tangent*tangent.dot(Vector(normal))
            size=max(.0009,span*.092)
            ridge.append((Vector(center)+front.normalized()*depth*1.18,size*.62,size))
        pieces.append(sweep("Narrow burnished ridge of the broad lock",ridge,edge,5,normal=normal))
    return pieces


def flowing_toolmarks(x,y,z,nx,ny,nz,*,scale=1):
    """Parallel carving follows a curved grain field around shoulders, flank and haunch."""
    wave=8.4*z+3.3*x+1.17*np.sin(7*x-1.8*z)+.54*np.cos(9*z+5*abs(y))
    channel=scale*(wave+.23*np.sin(11*x+9*z))
    carrier=np.clip((abs(ny)-.07)*2.8+np.maximum(nz,0)*.45,0,1)
    region=.41+.59*(.50+.50*np.sin(3.1*x+4.7*z+.62*np.sin(12*y)))**1.3
    groove=(.5+.5*np.cos(channel))**7*carrier*region
    crest=(.5+.5*np.cos(channel-1.36))**5*carrier*region
    return groove,crest


def mineral_ribbons(x,y,z):
    """Double-edged, flowing mineral contacts in coherent sculpt coordinates."""
    plane=14*z+9*x+3*y+1.95*np.sin(6*x+2*y)+.91*np.sin(12*z-5*y)
    band=.52+.48*np.sin(plane)
    core=band**10*(.48+.52*(.5+.5*np.sin(3*x+4*z))**2)
    lip=(.5+.5*np.sin(plane+.57))**15
    return core,lip
