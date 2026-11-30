"""Reusable sculpting, attachment and planted-pose helpers for game guardians."""
import math

import bpy
from mathutils import Vector

from common import (FPS, activate, bone_parent, clip, cord, empty, merge, rig_object,
                    simplify, smooth_path, sphere, surface, sweep)
from specs import ACTIONS

DOME = [(-.97,-.28),(-.86,.37),(-.58,.76),(0,.98),(.58,.76),(.86,.37),
        (.97,-.28),(.70,-.49),(.43,-.78),(0,-.97),(-.43,-.78),(-.70,-.49)]
SHOULDER = [(-.96,-.20),(-.86,.51),(-.53,.83),(-.06,.97),(.52,.8),(.88,.45),
            (.98,-.04),(.72,-.44),(.46,-.63),(.04,-.95),(-.46,-.63),(-.81,-.48)]


def joint_chain(parent, names, points):
    """Describe a neck, spine, wing, shell hinge or serpentine tail by its joint positions."""
    names = tuple(names)
    points = tuple(points)
    return list(zip(names, points[:-1], points[1:], (parent, *names[:-1]), strict=True))


def guardian_rig(root, name, bones, legs=()):
    """Use anatomical bone chains with a common translating Master.

    A leg is (three bone names, four points). Set no legs for swimmers.
    Legs attach to Master so the torso can pitch without moving planted feet.
    """
    joints = [("Master", (0,0,0), (0,0,.34), None), *bones]
    for names, points in legs:
        joints.extend(joint_chain("Master", names, points))
    return rig_object(name, root, joints)


def markers(rig, sockets):
    for name, (bone, point) in sockets.items():
        bone_parent(empty(name, point), rig, bone)


def armor(rig, atlas, index, *plate, **options):
    return shield(rig, atlas, f"Armor{index}", *plate, **options)


def leg_names(label):
    family, side = label.split(".")
    return label, f"{family}Shin.{side}", f"{family}Paw.{side}"


def transition(lo,hi,pos):
    t = max(0,min(1,(pos-lo)/(hi-lo)))
    return t*t*(3-2*t)


def cast_union(name, parts, material, voxel, limit):
    obj=merge(name,parts)
    activate(obj)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    obj.data.remesh_voxel_size=voxel
    bpy.ops.object.voxel_remesh()
    smooth=obj.modifiers.new("Soften cast joins","SMOOTH")
    smooth.factor=.72
    smooth.iterations=3
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    obj.data.calc_loop_triangles()
    simplify(obj,min(1,limit/len(obj.data.loop_triangles)))
    obj.data.materials.clear()
    obj.data.materials.append(material)
    uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name="UVMap")
    for face in obj.data.polygons:
        face.use_smooth=True
        for loop in face.loop_indices:
            x,y,z=obj.data.vertices[obj.data.loops[loop].vertex_index].co
            uv.data[loop].uv=(.57+.27*x+.093*y, .075+.36*z+.047*y)
    return obj


def shield(rig,a,name,bone,center,axis_u,axis_v,outline,bulge,pattern,additions=(), *,
           finish=None, detail=1, depth_scale=1, fissure=False):
    plate, seams, rim, inlay = finish or ("Verdigris repoussé", "Dark cast seams",
                                          "Burnished edges", "Old gilding")
    center,u,v=map(Vector,(center,axis_u,axis_v))
    normal=u.cross(v).normalized()

    def point(x,y,height=0):
        curvature = bulge * max(-.45,1-x*x*.72-y*y*.70)
        return center+u*x+v*y+normal*(curvature+height*depth_scale)

    # Radially loft the plate into a solid, with a distinct bevel around the rim.
    rings=[]
    for fraction,offset in ((.08,.025),(.58,.027),(.93,.022),(1,0),(.98,-.042),(.11,-.049)):
        rings.append([point(x*fraction,y*fraction,offset) for x,y in outline])
    pieces=[surface("Thick cast armor plate",rings,a[plate])]
    for frac,radius,lift,mat in ((.993,.026,.012,rim),(.878,.014,.027,inlay)):
        pieces.append(cord("Worn cast edging",[point(x*frac,y*frac,lift)
                                              for x,y in (*outline,outline[0])],radius*detail,a[mat],7,2))
    if pattern=="mask":
        designs=[
            [(-.78,-.09),(-.68,.19),(-.46,.44),(-.19,.31),(-.27,.12),(-.50,.18),(-.47,.02),(-.32,-.06)],
            [(-.75,-.21),(-.53,-.40),(-.30,-.43),(-.17,-.24),(-.31,-.17),(-.45,-.26)],
            [(-.54,.53),(-.34,.68),(-.11,.52)],
        ]
        designs += [[(-x,y) for x,y in segment] for segment in list(designs)]
        designs.append([(0,.48),(.129,.06),(0,-.31),(-.129,.06),(0,.48)])
    elif pattern == "flame":
        tongue = [(-.08,-.67),(-.40,-.41),(-.46,-.13),(-.24,.10),(-.20,.35),
                  (-.31,.55),(-.01,.48),(.10,.18),(.05,-.09),(.29,.02),
                  (.37,.29),(.48,.08),(.37,-.27),(.09,-.56),(-.08,-.67)]
        designs = [tongue, [(-.17,-.38),(-.25,-.22),(-.09,-.12),(0,.10),(.10,-.12),(.09,-.35)]]
    elif pattern == "cloud":
        cloud=[(-.82,-.30),(-.80,.27),(-.64,.49),(-.20,.49),(-.20,-.14),(-.58,-.14),
               (-.58,.19),(-.38,.19)]
        designs=[cloud,[(-x,-y) for x,y in cloud]]
    else:
        designs=pattern
    for line in designs:
        pieces.append(cord("Recess under relief",[point(x,y,.023) for x,y in line],
                           .030*detail,a[seams],7,2))
        pieces.append(cord("Cast relief scroll",[point(x,y,.053) for x,y in line],
                           .020*detail,a[inlay],7,2))
    for j,(x,y) in enumerate(outline):
        p=point(x*.795,y*.795,.048)
        radius=detail*(.030 if j%3==0 else .022)
        pieces.append(sphere("Hammered rim rivet",p,(radius,radius,.78*radius),a[rim],10,6))
    for x,y in ((-.52,.55),(.52,.55),(0,-.55)):
        pts=[point(x+dx,y+dy,.049) for dx,dy in ((-.075,0),(0,.069),(.075,0),(0,-.069),(-.075,0))]
        pieces.append(cord("Inlaid bronze diamond",pts,.013*detail,a[inlay],6))
    if fissure:
        lines = [
            [(-.59,.50),(-.38,.31),(-.13,.27),(-.19,.07),(.14,-.09),(.29,-.39),(.53,-.49)],
            [(.14,-.09),(.28,.04),(.53,-.005),(.71,.18)],
        ]
        for line in lines:
            points = [point(x,y,.047) for x,y in line]
            pieces.append(cord("Stained fracture", points, .019*detail, a[seams], 6))
            lit = [(point(x,y,.057), radius*detail, radius*detail)
                   for (x,y),radius in zip(line,(.002,.006,.007,.005,.006,.003,.001))]
            pieces.append(sweep("Violet in fractured glaze", lit, a["glow"], 6, normal=normal))
    obj=simplify(merge(name,[*pieces,*additions]),.40 if name.startswith("Armor") else .34)
    bone_parent(obj,rig,bone)
    return obj


def rotation(axis, degrees, offset=(0,0,0)):
    return axis,degrees,offset


def spatial_leg_pose(names, p0, p1, p2, target):
    """Solve a splayed leg in 3D and preserve the foot's rest orientation."""
    upper, lower = p1-p0, p2-p1
    rest, delta = p2-p0, target-p0
    if min(rest.length, delta.length) < 1e-7:
        raise ValueError(f"{names[0]} has a folded or zero-length chain")
    forward = delta.normalized()
    rest_forward = rest.normalized()
    # Transport the rest knee plane to the desired ankle without twisting the limb.
    bend = upper - rest_forward * upper.dot(rest_forward)
    if bend.length < 1e-7:
        raise ValueError(f"{names[0]} needs a visible rest bend for knee direction")
    sideways = rest_forward.rotation_difference(forward) @ bend.normalized()
    distance = delta.length
    projected = (upper.length_squared-lower.length_squared+distance**2) / (2*distance)
    lift = math.sqrt(max(0, upper.length_squared-projected**2))
    elbow = p0 + forward*projected + sideways*lift
    upper_turn = upper.rotation_difference(elbow-p0)
    lower_turn = lower.rotation_difference(target-elbow)
    rotations = (upper_turn, upper_turn.inverted() @ lower_turn, lower_turn.inverted())
    pose = {}
    for name, transform in zip(names, rotations, strict=True):
        axis, angle = transform.to_axis_angle()
        pose[name] = rotation(axis, math.degrees(angle))
    return pose


def leg_pose(names, points, pelvis, shift):
    p0,p1,p2,_=map(Vector,points)
    target=p2+Vector(shift)-Vector(pelvis)
    if max(abs(point.y-p0.y) for point in (p1,p2,target)) > 1e-7:
        return spatial_leg_pose(names,p0,p1,p2,target)
    delta=target-p0
    distance=delta.length
    if distance < 1e-7:
        raise ValueError(f"{names[0]} ankle overlaps its hip")
    a=(p1-p0).length
    b=(p2-p1).length
    projected=(a*a-b*b+distance*distance)/(2*distance)
    lift=math.sqrt(max(0,a*a-projected*projected))
    forward=delta.normalized()
    perpendicular=Vector((-forward.z,0,forward.x))
    rest = p2-p0
    rest_perpendicular = Vector((-rest.z,0,rest.x))
    side = 1 if (p1-p0).dot(rest_perpendicular) >= 0 else -1
    elbow=p0+forward*projected+perpendicular*side*lift
    knee_angle=lambda v: math.atan2(v.x,v.z)
    thigh=math.degrees(knee_angle(elbow-p0)-knee_angle(p1-p0))
    lower=math.degrees(knee_angle(target-elbow)-knee_angle(p2-p1))
    # Normalize angles across atan2's wrap before interpolation.
    thigh=(thigh+180)%360-180
    lower=(lower+180)%360-180
    a,b,c=names
    return {a:rotation((0,1,0),thigh),b:rotation((0,1,0),lower-thigh),
            c:rotation((0,1,0),-lower)}


def bake_leg_support(keyposes, legs):
    """Solve the ankles on every export frame while interpolating the body pose."""
    frames = {}
    keys = sorted(keyposes)
    for start,end in zip(keys,keys[1:]):
        (a,feet_a),(b,feet_b)=keyposes[start],keyposes[end]
        for frame in range(start,end+1):
            t=transition(start,end,frame)
            pose={}
            for joint,(axis,angle,offset) in a.items():
                _,target_angle,target_offset=b[joint]
                pose[joint]=rotation(axis,angle+(target_angle-angle)*t,
                                     Vector(offset).lerp(Vector(target_offset),t))
            translation=pose.get("Master", rotation((0,1,0),0))[2]
            for names, points in legs:
                label = names[0]
                origin=(0,0,0)
                ankle=Vector(feet_a.get(label,origin)).lerp(Vector(feet_b.get(label,origin)),t)
                pose.update(leg_pose(names,points,translation,ankle))
            frames[frame]=pose
    return frames


def animate_clips(rig, timelines, legs=()):
    """Export the five actions. Timelines map frame numbers to (pose, foot offsets)."""
    if timelines.keys() != ACTIONS.keys():
        raise ValueError("Supply all five standard guardian actions")
    for label, (duration, _, _) in ACTIONS.items():
        frames = timelines[label]
        if min(frames) != 0 or max(frames) != round(duration * FPS):
            raise ValueError(f"Unexpected {label} frame range: {sorted(frames)}")
        clip(rig, label, duration, bake_leg_support(frames, legs))


def carved_blade(name, controls, atlas, material, ridge, normal, *, rib=.12, sides=10):
    """Loft a curved feather, stone vane or flame with a raised, worn central lip."""
    path = smooth_path(controls, 3)
    blade = sweep(name, path, atlas[material], sides, normal=normal,
                  ripple=lambda i,t: .13*math.cos(4*t+.11*i)+.035*math.cos(8*t))
    relief = []
    for i,(center,width,depth) in enumerate(path):
        previous = Vector(path[max(0,i-1)][0])
        following = Vector(path[min(len(path)-1,i+1)][0])
        tangent = (following-previous).normalized()
        direction = Vector(normal)
        direction = (direction-direction.dot(tangent)*tangent).normalized()
        relief.append((Vector(center)+direction*width*.89,
                       max(.001,width*rib), max(.001,depth*rib*.9)))
    return [blade, sweep("Worn carved lip", relief, atlas[ridge], 5, normal=normal)]


def profile(points, sizes):
    return [(point, width, depth) for point,(width,depth) in zip(points,sizes,strict=True)]


def violet_eye(rig, atlas, position, sign, bone, surround, socket, *, size=1):
    """Set a violet lens into a shadowed socket framed by an upper eyelid."""
    x,y,z = position
    parts = [
        sphere("Recessed eye socket", (x,y-sign*.023*size,z), (.079*size,.040*size,.046*size),
               atlas[socket],17,10,rotation=(0,-.21,sign*.25)),
        sphere("Violet cornea", position, (.043*size,.026*size,.026*size), atlas["glow"],
               18,10,rotation=(0,-.21,sign*.25)),
    ]
    lid=[(x+dx*size,y+dy*sign*size,z+dz*size) for dx,dy,dz in
         ((-.09,-.022,-.005),(-.047,.012,.026),(.015,.018,.039),(.070,-.03,.021))]
    parts.append(cord("Sculpted brow",lid,.019*size,atlas[surround],9,3))
    return bone_parent(merge("Inset violet eye",parts),rig,bone)
