"""Shared casting, surface and planted-foot tools for the chapter-five guardians."""
import math

import numpy as np
from mathutils import Vector

from bake import bleed, normal_from_height, rasterize, recess_and_ao
from common import TextureAtlas, bone_parent, cord, merge, simplify, skin, smooth_path, sphere, surface, sweep
from form import cloven_hoof, curl_tip, fluted_ribbon, jointed_limb
from kit import animate_clips, cast_union, guardian_rig, leg_names, profile, rotation, transition
from materials import guardian_palette
from bronze import line_distance, unwrap
from sculpt_bake import FAMILIES, bake_sculpt


def swatch(name, color, rough=.42, metal=.56, texture="metal", emission=0):
    return name, color, rough, metal, texture, emission


def palette(name, details, surfaces, *, size=1024):
    """Bake shape-specific inlay, mineral veins and scales into the shared atlas."""
    def customize(label, base, orm, normal):
        if label not in surfaces:
            return
        style, columns, rows = surfaces[label]
        v, u = np.indices(base.shape[:2], dtype=float)
        u /= base.shape[1]-1
        v /= base.shape[0]-1
        if style == "flame":
            angle=u*math.tau
            flow=np.cos(columns*angle+.48*np.sin(rows*v*math.tau))
            groove=np.maximum(0,-flow)**5
            polished=np.maximum(0,flow)**3
            base[:] *= (1-.27*groove+.19*polished)[...,None]
            orm[:,:,0] *= 1-.24*groove
            orm[:,:,1] += .12*groove-.19*polished
            height=.17*flow+.09*polished
        elif style == "serpent":
            row=v*rows
            along=2*np.abs((u*columns+.5*(np.floor(row)%2))%1-.5)
            cut=row%1-.15-.58*along**2
            seam=np.exp(-(cut/.105)**2)
            crest=np.exp(-((cut-.19)/.12)**2)
            # Supply all pigment from the scale profile, with a muted belly.
            belly=np.clip((np.cos(u*math.tau)-.28)*1.4,0,1)
            face=np.array((.255,.281,.205))+belly[...,None]*np.array((.071,.041,.012))
            base[:]=face+crest[...,None]*np.array((.18,.132,.064))-seam[...,None]*np.array((.13,.09,.063))
            orm[:,:,0]=1-.34*seam
            orm[:,:,1]=.53+.17*seam-.19*crest
            height=.33*crest-.41*seam
        elif style in ("scale", "band"):
            row = v * rows
            stagger = .5 * (np.floor(row) % 2) if style == "scale" else 0
            along = np.abs((u * columns + stagger) % 1 - .5) * 2
            cross = row % 1
            border = np.minimum.reduce((1-along, cross, 1-cross-.55*along**2))
            inside = np.clip(border * 16, 0, 1)
            rim = np.exp(-((border-.068)/.038)**2)
            gold = np.array((.68,.43,.18))
            base[:] *= (.55+.48*inside)[...,None]
            base[:] += rim[...,None]*(gold-base)*.78
            orm[:,:,0] *= .65+.35*inside
            orm[:,:,1] -= .16*rim
            height = .22*inside + .18*rim + .12*np.clip(border,0,.4)
        else:
            wave = np.sin(columns*u*math.tau + 1.3*np.sin(8*v+4*u) + .32*np.sin(39*v))
            crossing = np.sin(rows*v*math.tau + 1.1*np.sin(12*u) + .32*np.sin(46*u))
            vein = np.exp(-(wave/.085)**2) + .66*np.exp(-(crossing/.066)**2)
            if style == "obsidian":
                base[:] += vein[...,None]*np.array((.26,.127,.073))
                base[:] += (np.maximum(wave*crossing,0)**2)[...,None]*np.array((.057,.050,.092))
                orm[:,:,1] += .10*vein
                height = -.14*vein
            else:
                base[:] += vein[...,None]*np.array((.08,.10,.125))
                base[:] *= (.946+.045*wave+.021*crossing)[...,None]
                height = .035*vein+.025*wave
        dy, dx = np.gradient(height)
        tangents = np.stack((-dx*2,-dy*2,np.ones_like(dx)), axis=-1)
        normal[:] = .50 + .50*tangents/np.linalg.norm(tangents,axis=-1,keepdims=True)
        np.clip(base,0,1,out=base)
        np.clip(orm,0,1,out=orm)

    return guardian_palette(name, "bronze", details=details, customize=customize, size=size)


def loft(name, points, sizes, material, *, normal=(0,0,1), sides=20, steps=3, facets=0):
    return sweep(name,smooth_path(profile(points,sizes),steps),material,sides,normal=normal,
                 ripple=(lambda i,t: facets*math.cos(t*5+.12*i)) if facets else None)


def tapered(name, points, radii, material, *, normal=(0,1,0), sides=10, steps=3, facets=.07):
    return loft(name,points,[(r,r*.82) for r in radii],material,normal=normal,
                sides=sides,steps=steps,facets=facets)


def casting(rig, name, bone, pieces, ratio=1):
    obj = merge(name,pieces)
    if ratio < 1:
        simplify(obj,ratio)
    bone_parent(obj,rig,bone)
    return obj


def paired_legs(front, hind):
    return {f"{family}.{side}": tuple((x, sign*y, z) for x,y,z in points)
            for side,sign in (("L",1),("R",-1))
            for family,points in (("Front",front),("Hind",hind))}


def chains(legs):
    return [(leg_names(label),points) for label,points in legs.items()]


def quadruped(root, name, legs, hip, chest, neck, head, jaw, tail, extras=()):
    bones = [
        ("Spine",hip,chest,"Master"), ("Chest",chest,neck,"Spine"),
        ("Neck",neck,head,"Chest"), ("Head",head,(jaw[1][0],0,head[2]),"Neck"),
        ("Jaw",*jaw,"Head"), ("Tail.01",tail[0],tail[1],"Spine"),
        ("Tail.02",tail[1],tail[2],"Tail.01"), *extras,
    ]
    return guardian_rig(root,name,bones,chains(legs))


LIMB_STATIONS = ((0,0),(0,.23),(0,.43),(0,.72),(0,1),
                 (1,.27),(1,.57),(1,.80),(1,1),(2,.56),(2,.95))
LIMB_RADII = {
    "deer": (
        ((.13,.17),(.175,.23),(.15,.18),(.102,.128),(.089,.105),
         (.070,.073),(.056,.064),(.055,.069),(.078,.091),(.063,.076),(.060,.063)),
        ((.15,.22),(.221,.278),(.189,.237),(.103,.134),(.097,.124),
         (.078,.101),(.060,.075),(.058,.075),(.075,.103),(.062,.080),(.060,.061))),
    "tortoise": (
        ((.257,.278),(.274,.296),(.263,.270),(.225,.233),(.193,.205),
         (.174,.183),(.156,.163),(.161,.174),(.179,.183),(.172,.154),(.134,.118)),
        ((.245,.238),(.268,.280),(.258,.273),(.225,.237),(.195,.211),
         (.169,.189),(.159,.167),(.164,.175),(.179,.191),(.167,.159),(.129,.113))),
    "colossus": (
        ((.288,.335),(.340,.391),(.319,.355),(.280,.312),(.257,.274),
         (.235,.254),(.204,.224),(.193,.215),(.217,.238),(.208,.214),(.168,.173)),
        ((.269,.314),(.315,.375),(.300,.351),(.254,.284),(.221,.253),
         (.191,.225),(.177,.197),(.184,.204),(.209,.229),(.205,.193),(.160,.163))),
}


def stance_body(rig, a, legs, trunk, neck, body, foot, *, anatomy="deer", voxel=.016,
                limit=8500, width=1, neck_blend=(1.45,1.86), leg_blend=(.94,1.4),
                hoof_rims=None):
    """Cast connected haunches, joint relief, and distinct planted toes."""
    material=a[body]
    pieces = [loft("Rib cage, tucked waist and haunch",*trunk,material,sides=36),
              loft("Shoulder to throat",*neck,material,normal=(0,1,0),sides=28)]
    paws = anatomy != "deer"
    for label, points in legs.items():
        hip,knee,ankle,toe = map(Vector,points)
        front = label.startswith("Front")
        sign=math.copysign(1,hip.y)
        start=hip+Vector((0,-sign*.088,.13))
        sections=[(segment,t,y*width,x*width)
                  for (segment,t),(y,x) in zip(LIMB_STATIONS,LIMB_RADII[anatomy][not front],strict=True)]
        end=toe+Vector((.068*width,0,.018))
        pieces.append(jointed_limb("Muscle, knee, tendon and fetlock",(start,knee,ankle,end),sections,material))
        paw=leg_names(label)[2]
        if not paws:
            toes=(bronze_hooves(toe,width,a[foot],a[hoof_rims]) if hoof_rims else
                  cloven_hoof(toe,a[foot],width=.188*width,length=.226*width,height=.162*width))
            casting(rig,"Two bevelled toes with open cleft "+label,paw,toes)
            continue
        x,y,_=toe
        sole=.153 if anatomy=="tortoise" else .183
        pieces.append(sphere("Low weight-bearing paw",(x+.036,y,sole),
                              (.203*width,.168*width,sole),material,24,12))
        nails=[]
        for index in range(4):
            lateral=y+(index-1.5)*.086*width
            reach=x-(.143+.020*(1-abs(index-1.5)))*width
            pieces.append(sphere("Separate load-bearing knuckle",(reach+.037*width,lateral,.105),
                                  (.105*width,.053*width,.105),material,15,8))
            nails.append(tapered("Curved individual talon",[(reach+.028*width,lateral,.129),
                (reach-.034*width,lateral,.118),(reach-.073*width,lateral,.063),
                (reach-.083*width,lateral,.018)],
                [.047*width,.045*width,.025*width,.002],a[foot],steps=3))
        casting(rig,"Four individually cast talons "+label,paw,nails)
    mesh=cast_union("Continuous anatomical casting",pieces,material,voxel,limit)

    def weights(v):
        x,y,z=v
        front=1-transition(-.60,.18,x)
        throat=transition(*neck_blend,z)*(1-transition(-.91,-.46,x))
        side=("L" if y>0 else "R")
        label=("Front." if x < .06 else "Hind.")+side
        hip,knee,ankle,toe=legs[label]
        joint=(1-transition(*leg_blend,z)) * (1 if not paws else transition(.22,.37,abs(y)))
        lower=1-transition(knee[2]-.16,knee[2]+.13,z)
        foot_weight=1-transition(ankle[2]-.035,ankle[2]+.065,z)
        thigh,shin,paw=leg_names(label)
        return {"Chest":front*(1-throat)*(1-joint),"Spine":(1-front)*(1-throat)*(1-joint),
                "Neck":throat*(1-joint),thigh:joint*(1-lower),shin:joint*lower*(1-foot_weight),
                paw:joint*lower*foot_weight}
    for vertex in mesh.data.vertices:
        vertex.co.z = max(.005,vertex.co.z)
    mesh.data.update()
    return skin(mesh,rig,weights)


def bronze_hooves(toe, scale, metal, edge):
    """Two cast toe walls, widely split at the toe and closer at the heel."""
    x,y,_=toe
    pieces=[]
    for sign in (-1,1):
        rings=[]
        for z,forward,span,depth in ((.004,.025,.047,.102),(.014,.026,.048,.104),
                                      (.058,.043,.045,.093),(.114,.076,.040,.077),
                                      (.157,.094,.032,.050)):
            ring=[]
            for angle in (math.tau*j/18 for j in range(18)):
                lateral=sign*(.061-.028*z/.157)+span*math.cos(angle)
                ring.append((x+scale*(forward+depth*math.sin(angle)),y+scale*lateral,z*scale))
            rings.append(ring)
        pieces.append(surface("Rounded wall of individual bronze toe",rings,metal))
        for index in (1,3):
            row=rings[index]
            pieces.append(cord("Soft gilt wear on the toe wall",row[10:18],.0038*scale,edge,5))
    return pieces


def surface_bake(atlas, label, family, objects, *, tile=1024, overrides=None):
    """Use the kit's sculpt bake with glazing and oxidation specific to this casting."""
    key="chapter-five "+label
    overrides=overrides or {}
    keys={key:family}
    sections=[]
    for obj,engraving in objects:
        material_key=key
        if obj in overrides:
            material_key=f"{key} {obj.name}"
            keys[material_key]=overrides[obj]
        sections.append((obj,material_key,engraving))

    def bake():
        FAMILIES.update(keys)
        try:
            bake_sculpt(atlas,label,sections,tile=tile)
        finally:
            for material_key in keys:
                del FAMILIES[material_key]

    return atlas,[obj for obj,_,_ in sections],bake


def relief_bake(atlas, label, pieces, *, tile=768):
    """Use authored relief and physical cavities for pigment, wear and normals."""
    def bake():
        material=atlas.make_material("Sculpt with baked recesses",0)
        rows=(len(pieces)+1)//2
        width,height=tile*min(2,len(pieces)),tile*rows
        textures=[np.ones((height,width,4),dtype=np.float32) for _ in range(3)]
        for index,(obj,finish,design) in enumerate(pieces):
            unwrap(obj)
            mesh=obj.data
            transform=obj.matrix_world
            xyz=np.array([tuple(transform@v.co) for v in mesh.vertices])
            normals=np.array([tuple(transform.to_3x3()@v.normal) for v in mesh.vertices])
            fields=np.column_stack((xyz,normals,recess_and_ao(mesh,.10))).astype(np.float32)
            maps,mask=rasterize(mesh,tile,fields)
            x,y,z,nx,ny,nz,curvature,ao=maps.transpose(2,0,1)
            groove,edge=design(x,y,z,nx,ny,nz) if design else (0,0)
            base,shine,oxide,roughness,metal=finish
            recess=np.clip(.76*groove+np.maximum(curvature-.08,0)*.74+.63*ao,0,.89)
            wear=np.clip(.74*edge+np.maximum(-curvature-.055,0)*.92,0,.82)*(1-.75*recess)
            color=np.array(base)+wear[...,None]*np.subtract(shine,base)
            color+=recess[...,None]*np.subtract(oxide,base)
            orm=np.stack((1-.45*ao-.21*recess,
                          roughness+.17*recess-.21*wear,
                          metal-.21*recess+.12*wear),axis=-1)
            relief=np.broadcast_to(.17*edge-.30*groove,ao.shape).astype(np.float32)
            relief=bleed(relief[...,None],mask,9)[:,:,0]
            normal=normal_from_height(relief,5.5)
            left,bottom=(index%2)*tile,(index//2)*tile
            for dest,source in zip(textures,(color,orm,normal),strict=True):
                dest[bottom:bottom+tile,left:left+tile,:3]=bleed(
                    np.clip(source,0,1).astype(np.float32),mask,9)
            for item in mesh.uv_layers.active.data:
                u,v=item.uv
                item.uv=((left+3+(tile-6)*u)/width,(bottom+3+(tile-6)*v)/height)
            mesh.materials.clear()
            mesh.materials.append(material)
            for polygon in mesh.polygons:
                polygon.material_index=0
        nodes=[n for n in material.node_tree.nodes if n.type=="TEX_IMAGE"]
        for node,pixels,title,space in zip(nodes,textures,("Cast color","Cavity ORM","Relief normal"),
                                          ("sRGB","Non-Color","Non-Color"),strict=True):
            node.image=TextureAtlas.pack_image(f"{label} {title}",pixels,space)
    return atlas,[obj for obj,_,_ in pieces],bake


def emboss(obj, design, depth):
    """Give broad relief a physical edge while the fine cuts stay in the texture."""
    vertices=obj.data.vertices
    coords=np.array([tuple(v.co) for v in vertices])
    normals=np.array([tuple(v.normal) for v in vertices])
    groove,edge=design(*coords.T,*normals.T)
    amplitude=(.55*edge-.42*groove)*depth*np.clip((coords[:,2]-.13)*4,0,1)
    for vertex,normal,offset in zip(vertices,normals,amplitude,strict=True):
        vertex.co+=Vector(normal)*offset
    obj.data.update()
    return obj


def cloud_relief(x,y,z,nx,ny,nz):
    row=(z+.08*x)/.305
    u=np.mod((x+.27*z)/.365+.5*(np.floor(row)%2),1)
    v=np.mod(row,1)
    scroll=[(.05,.16),(.21,.40),(.51,.68),(.75,.73),(.88,.58),(.80,.36),
            (.60,.27),(.44,.36),(.46,.52),(.62,.56),(.67,.45)]
    distance=line_distance(u,v,scroll)
    flank=np.clip(abs(ny)*1.5-.04,0,1)*np.clip((z-.14)*3,0,1)
    return flank*np.exp(-(distance/.061)**2),flank*np.exp(-((distance-.107)/.048)**2)


def mineral_engraving(x,y,z,nx,ny,nz):
    veins=np.sin(24*x+13*z+2.7*np.sin(11*z+5*y))
    cross=np.sin(15*y-21*z+1.5*np.sin(11*x+3*z))
    cuts=np.exp(-(veins/.13)**2) * (.22+.13*np.cos(z*5+x*9))
    highlights=np.exp(-((veins-.18)/.11)**2) * .29
    return cuts+.11*np.exp(-(cross/.10)**2),highlights


def scale_engraving(x,y,z,nx,ny,nz, *, size=.075, strength=1):
    flank=np.clip((abs(ny)-.10)*1.7,0,1)
    # Rotate the pattern across the flanks; stagger each lower row into the gaps above.
    u=(x+.20*z)*flank+(y+.12*x)*(1-flank)
    row=(z-.21*x+.10*abs(y))/size
    column=np.abs((u/size+.50*(np.floor(row)%2))%1-.50)*2
    line=(row%1)-.11-.53*column**2
    outline=np.exp(-(line/.085)**2)
    shoulder=np.exp(-((line-.135)/.083)**2)
    return strength*outline,strength*shoulder


def jade_scrolls(x,y,z,nx,ny,nz):
    vein,light=mineral_engraving(x,y,z,nx,ny,nz)
    row=(z+.11*abs(y))/.268
    u=np.mod((x+.32*z)/.305+.48*(np.floor(row)%2),1)
    v=np.mod(row,1)
    motif=[(.02,.18),(.23,.43),(.52,.64),(.76,.63),(.88,.49),(.79,.30),
           (.57,.24),(.40,.31),(.38,.44),(.52,.51),(.62,.43)]
    dist=line_distance(u,v,motif)
    flank=np.clip(abs(ny)*1.1-.13,0,.91)*np.clip((z-.14)*2.6,0,1)
    return .62*vein+flank*np.exp(-(dist/.071)**2)*.75,light+flank*np.exp(-((dist-.11)/.068)**2)*.91


def locks(name, points, width, materials, *, normal=(0,-1,0), curl=.10, turn=(0,0,1), degrees=155):
    """One tapered carved lock and a separate raised lip following its curl."""
    sections=profile(points,[(width*r,width*d) for r,d in ((.30,.52),(.61,1),(.51,.85),(.31,.61))])
    path=curl_tip(sections,turn,radius=curl,degrees=degrees,steps=6)
    main=fluted_ribbon(name,path,materials[0],normal=normal,sides=9,subdivisions=2)
    edge=[]
    facing=Vector(normal).normalized()
    for p,w,d in path:
        edge.append((Vector(p)+facing*w*.86,max(.001,w*.145),max(.001,d*.107)))
    return [main,sweep("Fine polished crest",smooth_path(edge,2),materials[1],5,normal=normal)]


def flame_lock(name, points, width, material, *, normal=(0,-1,0), curl=.10,
               turn=(0,0,1), degrees=166):
    """Carve a broad embedded root, a fluted lobe, and a continuous pointed hook."""
    sections=profile(points,[(width*d,width*w)
                            for d,w in ((.48,.84),(.52,.99),(.44,.78),(.31,.56))])
    path=smooth_path(sections,3)
    path=curl_tip(path,turn,radius=curl,degrees=degrees,steps=8)
    facing=Vector(normal).normalized()
    rings=[]
    for i,(point,depth,span) in enumerate(path):
        forward=(Vector(path[min(i+1,len(path)-1)][0])-Vector(path[max(i-1,0)][0])).normalized()
        outside=(facing-forward*facing.dot(forward)).normalized()
        across=forward.cross(outside)
        ring=[]
        for j in range(16):
            angle=math.tau*j/16
            front=math.cos(angle)
            s=math.sin(angle)
            flutes=(.16*math.cos(3.25*math.pi*s+.17*math.sin(i*.48))-.035)*max(front,0)
            ring.append(Vector(point)+across*span*s+outside*depth*(front+flutes))
        rings.append(ring)
    return surface(name,rings,material)


def frost_rosette(point, size, material):
    center=Vector(point)
    parts=[]
    for arm in range(6):
        angle=arm*math.tau/6
        direction=Vector((0,math.cos(angle),math.sin(angle)))
        perpendicular=Vector((0,-direction.z,direction.y))
        start=center+direction*size*.53
        parts.append(cord("Incised frost ray",[center,center+direction*size],.0028,material,5))
        for sign in (-1,1):
            parts.append(cord("Fork of a frost ray",[start,start+direction*size*.29+
                              perpendicular*size*.20*sign],.0022,material,5))
    return parts


def animate_quadruped(rig, legs, *, attack, down, roar=None, special=None):
    pitch=(0,1,0)
    def pose(shift=(0,0,0), chest=0, neck=0, head=0, jaw=0, tail=0, effort=0, feet=None):
        joints={"Master":rotation(pitch,0,shift),"Chest":rotation(pitch,chest),
                "Neck":rotation(pitch,neck),"Head":rotation(pitch,head),"Jaw":rotation(pitch,jaw),
                "Tail.01":rotation((0,0,1),tail),"Tail.02":rotation(pitch,tail*.65)}
        if special:
            joints.update(special(effort))
        return joints,feet or {}
    stand=pose()
    coil=pose((.042,0,-.093),-5,-8,5,tail=8,effort=-.3)
    call=pose(**(roar or dict(chest=6,neck=15,head=7,jaw=-22,tail=-8,effort=.77)))
    strike=pose(**attack)
    recover=pose((-.075,0,-.064),-7,-6,-3,jaw=-7,tail=-8,effort=.27)
    knock=pose((.081,0,-.075),8,9,16,jaw=-11,tail=14,effort=-.7)
    fell=pose(**down)
    animate_clips(rig,{
        "Idle":{0:stand,18:pose((0,0,-.012),2,2,2,tail=4,effort=.17),
                43:pose((0,0,-.017),-1,-2,-3,tail=-4,effort=-.15),60:stand},
        "Roar":{0:stand,7:coil,17:call,23:call,32:stand},
        "Attack":{0:stand,5:coil,10:strike,15:recover,20:stand},
        "Hit":{0:stand,3:knock,7:coil,10:stand},
        "Defeat":{0:stand,7:knock,15:coil,28:fell,32:fell,36:fell},
    },chains(legs))
