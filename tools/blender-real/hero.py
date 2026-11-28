"""Build the Tripo xiaole mesh, corrected textures and game rig in Blender."""
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ART, ROOT, TextureAtlas, activate, bone_parent, clip, empty,
                    export, new_asset, rig_object, studio)

SIZE = 2048
HEIGHT = 1.22
HEAD_NECK = (.006, .008, .790)
HEAD_PITCH = 9
JACKET_FACTOR = .20
WRIST = np.array((.149, -.027, .479))
FOREARM = np.array((-.12, .39, .913))
FOREARM /= np.linalg.norm(FOREARM)


def smooth(a, b, value):
    t = np.clip((value-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def read_pixels(image):
    values = np.empty(image.size[0]*image.size[1]*4, dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(image.size[1], image.size[0], 4)


def sample(image, x, y):
    """Sample pixel-center coordinates with bilinear filtering."""
    x = np.clip(x, 0, image.shape[1]-1)
    y = np.clip(y, 0, image.shape[0]-1)
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = (x-ix)[..., None], (y-iy)[..., None]
    jx, jy = np.minimum(ix+1, image.shape[1]-1), np.minimum(iy+1, image.shape[0]-1)
    return (image[iy, ix]*(1-fx) + image[iy, jx]*fx)*(1-fy) + (
        image[jy, ix]*(1-fx) + image[jy, jx]*fx)*fy


def load_mesh():
    bpy.ops.import_scene.gltf(filepath=str(ART/"tripo"/"xiaole-raw.glb"), merge_vertices=True)
    body, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    body.name = "Xiaole"
    activate(body)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return body


def geometry(body):
    mesh = body.data
    points = np.array([v.co[:] for v in mesh.vertices], dtype=np.float32)
    normals = np.array([v.normal[:] for v in mesh.vertices], dtype=np.float32)
    faces = np.array([p.vertices[:] for p in mesh.polygons])
    uv = np.array([d.uv[:] for d in mesh.uv_layers.active.data], dtype=np.float32)
    loops = np.array([p.loop_indices[:] for p in mesh.polygons])
    return points, normals, faces, uv[loops]


def fringe_island(body, points, faces, uv):
    """Find the UV chart containing the overhanging fringe in the Tripo head."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    _, _, seed, _ = tree.ray_cast((.0136,-1,.9351), (0,1,0))
    assert seed is not None
    corners = np.round(uv, 6)
    by_uv = {}
    for index in np.flatnonzero(points[faces,2].min(axis=1) > .885):
        for corner in corners[index]:
            by_uv.setdefault(tuple(corner), set()).add(index)
    selected = {seed}
    pending = [seed]
    while pending:
        index = pending.pop()
        for corner in corners[index]:
            nearby = by_uv.get(tuple(corner), set()) - selected
            selected.update(nearby)
            pending.extend(nearby)
    result = np.zeros(len(faces), dtype=bool)
    result[list(selected)] = True
    return result


def atlas_surface(points, normals, faces, uv, fringe, original):
    """Rasterize the original UV triangles to recover surface position and facing."""
    atlas = np.zeros((SIZE, SIZE, 11), dtype=np.float32)
    for face, triangle, hair in zip(faces, uv*SIZE-.5, fringe):
        low = np.maximum(0, np.ceil(triangle.min(axis=0)).astype(int))
        high = np.minimum(SIZE-1, np.floor(triangle.max(axis=0)).astype(int))
        if np.any(high < low):
            continue
        a, b, c = triangle
        ab, ac = b-a, c-a
        determinant = ab[0]*ac[1]-ab[1]*ac[0]
        if abs(determinant) < 1e-7:
            continue
        y, x = np.ogrid[low[1]:high[1]+1, low[0]:high[0]+1]
        dx, dy = x-a[0], y-a[1]
        u = (dx*ac[1]-dy*ac[0])/determinant
        v = (ab[0]*dy-ab[1]*dx)/determinant
        hit = (u >= -1e-5) & (v >= -1e-5) & (u+v <= 1.00001)
        if hit.any():
            w = np.column_stack((1-u[hit]-v[hit], u[hit], v[hit]))
            region = atlas[low[1]:high[1]+1, low[0]:high[0]+1]
            region[hit, :3] = w @ points[face]
            region[hit, 3:6] = w @ normals[face]
            region[hit, 6] = 1
            region[hit, 7] = hair
            region[hit, 8:11] = w @ original[face]
    return atlas


def source_maps(body):
    imported = body.data.materials[0]
    maps = {}
    for node in imported.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            image = node.image
            role = image.name.rsplit("_", 1)[-1]
            pixels = read_pixels(image)
            # Area downsampling preserves the weave and avoids high-frequency aliasing.
            maps[role] = pixels.reshape(SIZE, 2, SIZE, 2, 4).mean(axis=(1, 3))
    return imported, maps


def bake_ao(body, material):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.render.bake.target = "IMAGE_TEXTURES"
    nodes, links = material.node_tree.nodes, material.node_tree.links
    output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
    original = output.inputs["Surface"].links[0].from_socket
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = .075
    ao.samples = 12
    emission = nodes.new("ShaderNodeEmission")
    links.new(ao.outputs["AO"], emission.inputs["Color"])
    links.new(emission.outputs[0], output.inputs["Surface"])
    target = nodes.new("ShaderNodeTexImage")
    image = bpy.data.images.new("Xiaole AO bake", SIZE, SIZE, alpha=True, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    target.image = image
    nodes.active = target
    activate(body)
    bpy.ops.object.bake(type="EMIT", margin=8)
    pixels = read_pixels(image)
    links.new(original, output.inputs["Surface"])
    for node in (ao, emission, target):
        nodes.remove(node)
    bpy.data.images.remove(image)
    return pixels


# Landmarks in the orthographic model inspection (700 px, 0.38 m across)
# and the 1024×1536 concept. The residual warp compensates for shape differences
# after the camera fit, especially the height of each eye and the smile.
LANDMARKS = (
    ((334,272), (475,155)), ((422,272), (549,166)),
    ((353,273), (491,159)), ((403,275), (535,166)),
    ((316,271), (456,153)), ((445,273), (567,169)),
    ((325,241), (463,140)), ((433,245), (552,150)),
    ((383,311), (511,195)), ((366,324), (495,202)), ((395,324), (529,205)),
    ((336,355), (475,219)), ((418,355), (548,223)), ((377,356), (512,229)),
    ((374,413), (506,266)),
    ((296,352), (433,207)), ((462,365), (565,226)), ((375,219), (510,138)),
    ((341,425), (473,254)), ((422,419), (538,251)), ((375,478), (499,305)),
    ((306,234), (435,153)), ((454,220), (566,135)),
)


def rbf(a, b):
    delta = a[:, None, :] - b[None, :, :]
    square = (delta*delta).sum(axis=2)
    return square*np.log(np.maximum(square, 1e-12))


def projection(body, positions):
    scene = bpy.context.scene
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    model = []
    for (x, y), _ in LANDMARKS:
        origin = ((x-350)*.38/700, -1, .87+(350-y)*.38/700)
        hit, _, _, _ = tree.ray_cast(origin, (0, 1, 0))
        if hit is None:
            raise ValueError(f"Projection landmark missed the head at {(x, y)}")
        model.append(tuple(hit))
    source = np.array([target for _, target in LANDMARKS], dtype=float)
    # Fit an orthographic camera, including yaw, pitch and roll, against landmarks.
    model = np.array(model)
    center = model.mean(axis=0)
    target = source-source.mean(axis=0)
    orientation = np.linalg.lstsq(model-center, target, rcond=None)[0]
    u, singular, v = np.linalg.svd(orientation, full_matrices=False)
    right, down = (u @ v).T
    scale = singular.mean()
    forward = np.cross(down, right)
    camera = bpy.data.objects.new("Concept face projection", bpy.data.cameras.new("Concept face projection"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1536/scale
    camera.data.shift_x = (.5-source[:, 0].mean()/1024)*1024/1536
    camera.data.shift_y = source[:, 1].mean()/1536-.5
    camera.location = Vector(center+forward*3)
    camera.rotation_euler = Matrix(np.stack((right, -down, forward), axis=1)).to_euler()
    camera.hide_render = True
    scene.render.resolution_x, scene.render.resolution_y = 1024, 1536
    bpy.context.view_layer.update()
    screen = np.array([world_to_camera_view(scene, camera, Vector(p))[:2] for p in model])
    projected = np.column_stack((screen[:, 0]*1024, (1-screen[:, 1])*1536))
    origin = projected.mean(axis=0)
    controls = (projected-origin)/100
    linear = np.column_stack((np.ones(len(controls)), controls))
    system = np.block([[rbf(controls, controls)+np.eye(len(controls))*.00015, linear],
                       [linear.T, np.zeros((3, 3))]])
    correction = np.linalg.solve(system, np.vstack((source-projected, np.zeros((3, 2)))))
    # Orthographic projection is affine, so evaluate its Blender camera transform in bulk.
    center_uv = world_to_camera_view(scene, camera, Vector(center))
    eye = np.array([center_uv.x*1024, (1-center_uv.y)*1536])
    screen_points = eye + scale*((positions-center) @ np.stack((right, down), axis=1))
    for start in range(0, len(screen_points), 24000):
        batch = screen_points[start:start+24000]
        coordinates = (batch-origin)/100
        design = np.column_stack((rbf(coordinates, controls), np.ones(len(batch)), coordinates))
        batch += design @ correction
    return screen_points, forward


def polygon_margin(x, y, outline):
    """Positive distance inside the reference skin silhouette, negative outside."""
    inside = np.zeros(len(x), dtype=bool)
    distance = np.full(len(x), np.inf)
    for (ax, ay), (bx, by) in zip(outline, outline[1:]+outline[:1]):
        if ay != by:
            inside ^= ((y > ay) != (y > by)) & (x < ax+(bx-ax)*(y-ay)/(by-ay))
        dx, dy = bx-ax, by-ay
        t = np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy), 0, 1)
        distance = np.minimum(distance, (x-ax-t*dx)**2+(y-ay-t*dy)**2)
    return np.sqrt(distance)*np.where(inside, 1, -1)


def front_pixels(points):
    return 350+points[:,0]*700/.38, 350+(.87-points[:,2])*700/.38


# In the 700 px front registration, the brow centers are around rows 238–244.
# Keep the solid cap above that band and let narrower ends fall from its edge.
FRINGE_X = (244,265,285,311,339,366,394,420,448,465,481,500)
FRINGE_Y = (275,242,221,212,207,202,191,186,195,214,246,281)
FRINGE_LOCKS = (
    (272,-7,11,14), (296,-11,14,24), (323,-20,19,27),
    (350,-16,12,24), (376,-21,19,33), (405,-8,16,22),
    (434,-13,17,32), (462,-5,12,33), (483,-2,8,22),
)


def fringe_root(px):
    """Interpolate the sweep without corners at the control points."""
    i = np.clip(np.searchsorted(FRINGE_X,px)-1,0,len(FRINGE_X)-2)
    grid_x,grid_y = np.array(FRINGE_X),np.array(FRINGE_Y)
    slopes = np.gradient(grid_y,grid_x)
    span = grid_x[i+1]-grid_x[i]
    t = np.clip((px-grid_x[i])/span,0,1)
    return ((2*t**3-3*t*t+1)*grid_y[i]+(t**3-2*t*t+t)*span*slopes[i]
            +(-2*t**3+3*t*t)*grid_y[i+1]+(t**3-t*t)*span*slopes[i+1])


def fringe_paint(px, py):
    """Tapered curved locks, with narrow individual fibers around their ends."""
    row = fringe_root(px)
    hair = smooth(row+3.5,row-4.5,py)
    fiber = np.zeros_like(hair)
    for center,drift,width,length in FRINGE_LOCKS:
        distance = (py-row+8)/length
        t = np.clip(distance,0,1)
        centerline = center+drift*(.38*t+.62*t*t)
        taper = width*(1-.96*t**1.45)
        u = (px-centerline)/taper
        stalk = smooth(1.21,.70,abs(u))*smooth(1.025,.85,distance)
        stalk *= smooth(-.20,.06,distance)
        hair = np.maximum(hair,stalk)
        fiber += .86*stalk*(.56*np.cos(u*13+.4*t)+.44*np.sin(u*28+.7*t))
        wisps = (np.exp(-((u-.95)/.13)**2)+np.exp(-((u+1.03)/.10)**2))
        hair = np.maximum(hair,.59*wisps*smooth(1.04,.72,distance)*smooth(.15,.49,distance))
    return hair, np.clip(fiber,-1,1)


def ear_fields(points, margin=0):
    """Side registrations for the original ears, prior to fitting them higher."""
    x,y,_ = points.T
    _,row = front_pixels(points)
    profile = 350+y*700/.38
    opposite = 700-profile
    left = [(346,306),(377,296),(391,275),(409,275),(422,293),(425,332),
            (431,352),(418,375),(395,397),(367,397),(348,380),(340,353)]
    right = [(295,264),(315,255),(331,265),(347,286),(352,307),(337,329),
             (350,346),(338,369),(312,370),(290,351),(283,332),(293,314)]
    a = smooth(-6-margin,7-margin,polygon_margin(profile,row,left))
    b = smooth(-6-margin,7-margin,polygon_margin(opposite,row,right))
    a *= smooth(.055-.0005*margin,.071-.0005*margin,x)
    b *= smooth(.029-.0005*margin,.043-.0005*margin,-x)
    return a,b

def ear_section(points):
    """Oval ear cross-section in each projected side of the fitted head."""
    x,y,_ = points.T
    _,row = front_pixels(points)
    profile = 350+y*700/.38
    left = x>=.014
    center = np.where(left,298,289)
    depth = np.where(left,profile,700-profile)
    across = (depth-np.where(left,397,319)+.12*(row-center))/np.where(left,28,26)
    height = (row-center)/np.where(left,43,41)
    return across,height,np.hypot(across,height)



def face_shape(points):
    """Narrow the lower cheeks and soften the folds outside the mouth."""
    x, y, z = points.T
    px, py = front_pixels(points)
    mid = .0144
    distance = abs(x-mid)
    front = smooth(.038,-.029,y)
    lower_face = smooth(299,351,py)*smooth(458,418,py)
    outer = smooth(.010,.049,distance)*smooth(.085,.058,distance)
    ears = smooth(.086,.060,distance)
    cheek = np.exp(-((distance-.040)/.024)**2-((py-365)/58)**2)
    mouth_sides = np.exp(-((distance-.030)/.013)**2-((py-350)/43)**2)
    delta_x = -(x-mid)*(.245*lower_face*outer*front)
    delta_y = (.0075*cheek+.0065*mouth_sides)*front*ears*smooth(294,330,py)
    delta_y += .0081*front*np.exp(-((py-355)/17)**2-(distance/.035)**4)
    delta_y += .0027*front*np.exp(-((py-379)/13)**2-(distance/.035)**2)
    delta_y += .0008*front*np.exp(-((py-420)/26)**2-(distance/.040)**2)
    delta_y -= .0186*front*np.exp(-((py-319)/21)**2-(distance/.022)**2)
    delta_y -= .0068*front*np.exp(-((py-287)/32)**2-(distance/.016)**2)
    for brow in (335,421):
        delta_y -= .0024*front*np.exp(-((px-brow)/28)**2-((py-241)/11)**2)
    delta_z = .0140*front*np.exp(-((py-423)/41)**2-(distance/.048)**2)
    # Level the mouth without taking the small rise out of the smile.
    delta_z += (x-mid)*.050*front*np.exp(-((py-352)/24)**2-(distance/.039)**4)
    # Start from the scan's rim, then seat each ear higher and nearer the head.
    left_ear,right_ear = ear_fields(points, margin=15)
    ear = left_ear+right_ear
    ear_row = np.where(x>=mid,328,311)
    ear_depth = np.where(x>=mid,.017,.013)
    delta_x -= .0072*(left_ear-right_ear)
    delta_y += (ear_depth-y)*.14*ear
    delta_z += (.0125+.075*(py-ear_row)*.38/700)*ear
    delta_z += .0038*smooth(320,280,py)*ear
    # Round the ridge against the skull, then give the lobule and helix
    # their own depth so the outer tip cannot flare like the scan.
    moved = points+np.column_stack((delta_x,delta_y,delta_z))
    across,height,radial = ear_section(moved)
    side_sign = np.where(x>=mid,1,-1)
    skull_width = np.where(x>=mid,.066,.044)
    contour = np.sqrt(np.maximum(0,1-radial*radial))
    bowl = np.exp(-((across-.12)/.40)**2-((height-.07)/.53)**2)
    rim = np.exp(-((radial-.76)/.14)**2)
    lobule = np.exp(-((across+.05)/.33)**2-((height-.68)/.23)**2)
    ear_surface = side_sign*(skull_width+.013*contour+.0047*rim+.0037*lobule-.0045*bowl)
    response = np.where(x>=mid,.79,.49)
    delta_x += (ear_surface-moved[:,0])*response*ear
    # Open the eyelid relief slightly around each eye's center.
    for center, row in ((-.008,270),(.0385,273)):
        eye = np.exp(-((x-center)/.017)**4-((py-row)/22)**4)*smooth(-.026,-.049,y)
        delta_z += .095*(row-py)*.38/700*eye
    return points + np.column_stack((delta_x,delta_y,delta_z))


def reshape_head(body, points, faces, uv):
    """Edit the original head in place while keeping the UVs and body topology."""
    fringe = fringe_island(body, points, faces, uv)
    px, py = front_pixels(points)
    # The outer fringe has a separate UV chart. Lift its leading edge and keep
    # the transition at the crown and temples fixed to the neighboring mesh.
    vertices, equivalent, edges = vertex_graph(body, points)
    a,b,degrees = neighbor_indices(edges,len(vertices))
    counts = np.bincount(equivalent)

    def canonical(values):
        return np.bincount(equivalent,weights=values)/counts

    incident = np.bincount(faces.ravel(), minlength=len(points))
    hair = canonical(np.bincount(faces[fringe].ravel(), minlength=len(points))/incident)
    for _ in range(9):
        neighboring = np.bincount(a,weights=hair[b],minlength=len(vertices))/degrees
        hair += .48*(neighboring-hair)
    contact = hair[equivalent]
    front = smooth(.015,-.036,points[:,1])
    trim = (smooth(254,309,px)*smooth(491,451,px)
            *smooth(115,247,py)*smooth(326,278,py)*front*contact)
    shaped = face_shape(points)
    shaped += (points-shaped)*contact[:,None]
    center_lock = .0042*np.exp(-((px-331)/42)**2)*smooth(201,256,py)
    shaped[:,2] += (.027+center_lock)*trim
    shaped[:,1] += .007*trim
    _, moved_row = front_pixels(shaped)
    low_lock = fringe_root(px)-7
    dangling = np.maximum(0,moved_row-low_lock)
    sweep = smooth(250,285,px)*smooth(493,461,px)*front*contact*smooth(312,270,py)
    shaped[:,2] += (dangling-8*np.tanh(dangling/8))*.38/700*sweep
    shaped[:,1] += .003*sweep*smooth(6,24,dangling)

    # Relax cheek and neck scans across UV seams while holding the nose tip,
    # eyelids and lip contour.
    x,y,z = points.T
    collar = (smooth(.010,.028,x)*smooth(.077,.055,x)*smooth(-.010,-.042,y)
              *smooth(.758,.791,z)*smooth(.855,.817,z))
    cheeks = (smooth(282,309,px)*smooth(487,453,px)*smooth(295,321,py)
              *smooth(440,401,py)*smooth(.025,-.045,y))
    features = np.exp(-((px-378)/44)**6-((py-353)/15)**4)
    temples = (smooth(258,283,py)*smooth(349,314,py)
               *np.exp(-((abs(x-.014)-.052)/.022)**2)*smooth(.038,-.017,y))
    tips = contact*front*smooth(166,217,py)*smooth(293,253,py)
    ear_l,ear_r = ear_fields(points, margin=14)
    relaxation = canonical(np.maximum.reduce((.75*collar,.68*cheeks*(1-features),
                                              .91*temples,.64*tips,.63*(ear_l+ear_r))))
    relaxed = np.column_stack([canonical(axis) for axis in shaped.T])
    initial = relaxed.copy()
    for _ in range(13):
        mean = np.column_stack([np.bincount(a,weights=c[b],minlength=len(vertices))/degrees
                                for c in relaxed.T])
        relaxed += relaxation[:,None]*(mean-relaxed)
    # A narrow inward fold below the scan's right tragus reads as a pointed
    # ear at game distance. Relax that lateral ridge without changing height.
    ear_profile = 350+y*700/.38
    right_ridge = (smooth(.029,.053,-x)*smooth(255,285,py)*smooth(415,380,py)
                   *np.exp(-((ear_profile-382)/37)**4))
    lateral_relaxation = .75*canonical(right_ridge)
    for _ in range(14):
        mean = np.bincount(a,weights=relaxed[b,0],minlength=len(vertices))/degrees
        relaxed[:,0] += lateral_relaxation*(mean-relaxed[:,0])
    shaped += np.clip(relaxed-initial,-.0055,.0055)[equivalent]

    # Correct the crown rise caused by the new head tilt without rescaling
    # the shoes, body, skeleton or hand offsets.
    pitch = math.radians(HEAD_PITCH)
    _, neck_y, neck_z = HEAD_NECK
    posed_z = neck_z+(shaped[:,2]-neck_z)*math.cos(pitch)+(shaped[:,1]-neck_y)*math.sin(pitch)
    target = points[:,2].max()
    excess = max(0,posed_z.max()-target) / math.cos(pitch)
    shaped[:,2] -= excess*smooth(target-.034,target-.002,posed_z)

    mesh = body.data
    original = np.array([n.vector[:] for n in mesh.corner_normals])
    mesh.vertices.foreach_set("co",shaped.astype(np.float32).ravel())
    mesh.update()
    influence = smooth(0,.0028,np.linalg.norm(shaped-points,axis=1))
    normals = np.array([v.normal[:] for v in mesh.vertices])
    loops = np.array([loop.vertex_index for loop in mesh.loops])
    weight = influence[loops,None]
    mesh.normals_split_custom_set(original*(1-weight)+normals[loops]*weight)
    mesh.update()
    return fringe

def paint_eyes(color, px, py, front, concept):
    """Align the photographed lid, iris and catchlight to level eyelid centers."""
    for center, sign in ((334,1),(422,-1)):
        u = (px-center)/23.4
        v = (py-273.5)/10.5
        source_x = 478 + sign*u*23
        source_y = 154.1 + .11*(source_x-478) + v*8.1
        eye = sample(concept,source_x,concept.shape[0]-1-source_y)[:,:3]
        columns = [449,455,463,471,477,483,489,495,500]
        upper = np.interp(source_x,columns,[157,153,150,147,147,149,152,158,164])
        lower = np.interp(source_x,columns,[156,157,158,160,161,161,161,163,164])
        aperture = smooth(upper-3.2,upper-.4,source_y)*smooth(lower+4,lower+.9,source_y)
        weight = smooth(1.24,.94,abs(u))*aperture*front
        # Lift the sclera at the corners while retaining the source lash line.
        neutral = eye[:,0]-eye[:,2]
        sclera = smooth(.22,.09,neutral)*smooth(.34,.67,eye[:,0])
        sclera *= np.exp(-(v/.59)**4)
        eye += (np.array([.859,.833,.796])-eye)*(.20*sclera[:,None])
        color += (eye-color)*weight[:,None]

        brow_u = (px-center)/25
        brow = 242.5 - 5.1*(1-np.clip(brow_u*brow_u,0,1))-2.2*brow_u*sign
        brow_x = 472+sign*brow_u*24
        brow_y = 140-.11*(brow_x-472)+(py-brow)*.87
        brow_rgb = sample(concept,brow_x,concept.shape[0]-1-brow_y)[:,:3]
        detail = .57+.43*smooth(.70,.40,brow_rgb[:,0])
        brow_mask = (smooth(1.18,.70,abs(brow_u))*np.exp(-((py-brow)/4.55)**2)
                     *detail*front)
        color += (np.array([.347,.240,.173])-color)*(.91*brow_mask[:,None])


def finish_hair(positions, mask, fibers_at_edge, base, normal, orm):
    x,y,z = positions.T
    # Strands sweep across the fringe and turn downward over the temples.
    azimuth = np.arctan2(x-.012,-y+.006)
    bend = (z-.905)/.09
    coord = azimuth + .71*bend + .25*np.sin(azimuth*2.6+bend*1.8)
    flow = coord + .027*np.sin(bend*11+azimuth*8) + .017*np.cos(azimuth*13-bend*4)
    groups = .008*np.cos(77*flow+.92*np.cos(bend*8)) + .007*np.sin(124*flow)
    fibers = (.009*np.sin(557*flow)+.007*np.cos(841*flow+bend*3)
              +.006*np.sin(1117*flow+np.cos(bend*14)))
    sheen = np.exp(-((bend-.44-.14*np.cos(azimuth*2.9))/.36)**2)
    sheen *= smooth(.18,.92,.48+.52*np.cos(77*flow))
    lum = groups+fibers + .036*sheen + .022*fibers_at_edge
    texture = np.array([.126,.091,.067])+lum[:,None]*np.array([1,.87,.76])
    raw = base[:,:3]
    # Keep the scan's actual flow wherever its albedo already shows dark hair.
    preserve = .79*smooth(.31,.155,raw[:,0])
    texture += (raw-texture)*preserve[:,None]
    alpha = mask[:,None]
    base[:,:3] += alpha*(texture-base[:,:3])
    normal[:,:3] += .52*alpha*(np.array([.5,.5,1])-normal[:,:3])
    orm[:,1] += mask*(.82+.047*np.sin(77*flow)-orm[:,1])
    orm[:,2] *= 1-.85*mask


def repair_face(body, positions, normals, fringe, original, base, normal, orm):
    x,y,z = positions.T
    px,py = front_pixels(positions)
    profile = 350+y*700/.38
    opposite = 700-profile
    red,green,blue = base[:,:3].T.copy()
    warm = smooth(.14,.30,red)*smooth(.05,.148,red-blue)*smooth(.013,.066,red-green)
    neckline = np.interp(px,[240,275,300,328,350,374,394,421,452,482,516],
                         [348,379,425,450,472,488,486,454,399,385,347])
    head = smooth(neckline+3,neckline-8,py)
    temple_l = np.interp(py,[190,220,250,275,300,330,365,399,431,459],
                         [283,297,303,311,325,345,368,385,407,431])
    temple_r = np.interp(py,[190,218,240,257,280,302,327,354,398,438],
                         [452,432,416,397,375,357,343,331,296,284])
    side = np.where(x>=.012,smooth(temple_l+3,temple_l-8,profile),
                    smooth(temple_r-3,temple_r+8,opposite))
    left,right = ear_fields(original)
    ears = np.maximum(left,right)
    forehead = (smooth(244,270,px)*smooth(515,481,px)*smooth(201,231,py)
                *smooth(.014,-.035,y))
    chin = (smooth(330,385,py)*smooth(247,290,px)*smooth(515,473,px)
            *smooth(.065,.029,y))
    forced = np.maximum.reduce((side*smooth(189,218,py),forehead,chin,ears))
    roots = smooth(410,388,py)*smooth(.80,.91,z)
    nape = smooth(.049,.084,y)*smooth(419,390,py)*(1-ears)
    front_hair,edge_fibers = fringe_paint(px,py)
    front_band = (smooth(250,281,px)*smooth(497,470,px)*smooth(.008,-.032,y)
                  *smooth(299,269,py))
    cap = fringe*smooth(302,269,py)*smooth(.027,-.026,y)
    # The cheek extends behind the moving ear in the front projection. Limit
    # its mask in height so the hood and lapels retain their original finish.
    cheek_skin = (smooth(.072,.050,y)*smooth(292,326,py)*smooth(429,401,py)
                  *smooth(235,259,px)*smooth(527,503,px))
    lobe = np.where(x>=.014,
                    np.exp(-((profile-401)/27)**2-((py-349)/39)**2)*smooth(.042,.064,x),
                    np.exp(-((opposite-317)/26)**2-((py-337)/38)**2)*smooth(.024,.043,-x))
    rounded_ear = np.maximum(ears,.94*lobe)
    skin = np.maximum.reduce((np.maximum(warm*smooth(511,471,py),forced)*head,
                              rounded_ear,cheek_skin))
    original_hair = np.maximum.reduce((roots*smooth(.35,.21,red),nape,cap))
    original_hair *= 1-smooth(.18,.84,skin)
    hair = original_hair+(front_hair-original_hair)*front_band
    # Sweep the rear hair around the ear instead of ending it in a
    # rectangular edge across the side of the head.
    ear_u,_,ear_radius = ear_section(positions)
    behind = np.where(x>=.014,ear_u,-ear_u)
    rear_hair = (smooth(1.03,1.57,behind)*smooth(.049,.079,y)
                 *smooth(410,381,py)*smooth(270,309,py))
    hair = np.maximum(hair,.90*rear_hair*smooth(.48,.20,red))
    rear_crown = (smooth(.047,.068,y)*smooth(417,391,py)
                  *smooth(.022,.040,abs(x-.014)))
    hair = np.maximum(hair,rear_crown*(1-ears))
    hair *= 1-.98*rounded_ear
    # Let the skin carry the nape color below the rounded hair contour.
    hair *= 1-.96*smooth(2.6,1.1,ear_radius)*cheek_skin
    finish_hair(positions,hair,edge_fibers*front_band,base,normal,orm)
    skin = np.maximum(skin,front_band*smooth(153,210,py))*(1-hair)

    image = bpy.data.images.load(str(ART/"tasks"/"A-hero.png"), check_existing=True)
    concept = read_pixels(image)

    def palette_color(xy, radius=5):
        x0,y0 = xy
        row = image.size[1]-1-y0
        return np.median(concept[row-radius:row+radius+1,x0-radius:x0+radius+1,:3],axis=(0,1))

    # The exposed cheek gives the shared skin hue. Actual image values are
    # kept on the front, including the socket, bridge and under-chin shadow.
    cheek_color = palette_color((449,191))
    warm_cheek = palette_color((457,180))
    shade_color = palette_color((477,252))
    neck_sample = palette_color((493,307))
    hue = .70*cheek_color+.30*warm_cheek
    warm_variation = .013*np.sin(x*43+z*29)+.007*np.cos(y*78-z*61)
    blush = np.exp(-((abs(x-.014)-.039)/.024)**2-((py-339)/37)**2)
    lower = smooth(354,444,py)*smooth(.002,.052,y)
    tilting = smooth(430,477,py)
    continuous = hue+warm_variation[:,None]+blush[:,None]*np.array([.039,-.017,-.025])
    continuous += .69*lower[:,None]*(shade_color-continuous)
    continuous += .57*tilting[:,None]*(neck_sample-continuous)

    use = (z > .766) & (z < .968) & (skin > .001)
    coords,forward = projection(body,positions[use])
    sx,sy = coords.T
    reference = sample(concept,sx,image.size[1]-1-sy)[:,:3]
    outline = [(398,159),(417,163),(428,152),(448,157),(468,141),(492,147),
               (520,127),(544,123),(560,121),(573,151),(579,177),(588,191),
               (589,220),(572,236),(551,254),(527,268),(517,321),(487,331),
               (426,303),(435,266),(426,238),(403,222),(388,203),(386,174)]
    margin = polygon_margin(sx,sy,outline)
    xx,yy,_ = positions[use].T
    qx,qy = px[use],py[use]
    facing = normals[use] @ forward
    front = smooth(.076,.048,abs(xx-.014))*smooth(.020,-.042,yy)
    transfer = np.maximum(.94*front,.88*smooth(.10,.76,facing))*smooth(-1,24,margin)
    transfer *= smooth(328,298,sy)*(1-.95*ears[use])
    bags = np.maximum(np.exp(-((qx-334)/32)**4),np.exp(-((qx-422)/32)**4))
    bags *= np.exp(-((qy-294)/12)**2)
    creases = np.exp(-((abs(qx-377)-55)/23)**2-((qy-356)/30)**2)
    transfer *= (1-.54*bags)*(1-.57*creases)
    right_rim = np.exp(-((xx+.044)/.014)**2-((qy-336)/44)**2)*smooth(-.030,.003,yy)
    transfer *= 1-.56*right_rim
    transfer *= 1-.43*smooth(410,450,qy)
    # Only suppress the source hair fringe and a duplicate of the iris/lip
    # about to be registered symmetrically. Keep the broader photographic tone.
    transfer *= np.maximum(smooth(137,157,sy),smooth(.28,.57,reference[:,0]))
    eyes = np.maximum(np.exp(-((qx-334)/25)**6),np.exp(-((qx-422)/25)**6))
    orbital = eyes*np.exp(-((qy-273)/11)**4)
    lip_region = np.exp(-((qx-377)/44)**6-((qy-352)/10)**4)
    transfer *= 1-.82*np.maximum(orbital,lip_region)*smooth(.48,.22,reference[:,0])
    corrected = continuous[use]+(reference-continuous[use])*transfer[:,None]

    lip_u = abs((qx-377)/41)
    reach = np.minimum(1,lip_u)
    vertical = qy-(355.5-2.4*reach**.9)
    lip_row = 224.7-5.7*reach**1.3
    lip = sample(concept,510-34*lip_u,image.size[1]-1-(lip_row+.69*vertical))[:,:3]
    lip_mask = smooth(1.18,.94,lip_u)*smooth(18,10,abs(vertical))*front
    corrected += (lip-corrected)*(.95*lip_mask[:,None])
    face_forward = smooth(.017,-.034,yy)*(1-left[use])*(1-right[use])
    paint_eyes(corrected,qx,qy,face_forward,concept)

    ear_u,ear_v,ear_r = ear_section(positions[use])
    ear_visible = smooth(1.12,.91,ear_r)*np.maximum(ears[use],.77*rounded_ear[use])
    concha = np.exp(-((ear_u-.15)/.41)**2-((ear_v+.025)/.52)**2)
    rim = np.exp(-((ear_r-.80)/.13)**2)
    rim *= 1-.56*smooth(-.2,.75,ear_u)
    attached = np.exp(-((ear_r-1.00)/.13)**2)*smooth(-.35,.75,ear_u+.25*ear_v)
    bowl_shade = np.where(xx>=.014,1,.62)
    ear_tone = continuous[use]+(concha*bowl_shade)[:,None]*np.array([-.075,-.132,-.112])
    ear_tone += rim[:,None]*np.array([.067,.042,.026])
    ear_tone += attached[:,None]*np.array([-.049,-.066,-.061])
    corrected += (ear_tone-corrected)*ear_visible[:,None]
    alpha = skin[use,None]
    base[use,:3] += (corrected-base[use,:3])*alpha
    normal[use,:3] += (np.array([.5,.5,1])-normal[use,:3])*.995*alpha
    orm[use,0] += (.90-orm[use,0])*(.12+.29*right_rim)*skin[use]
    orm[use,1] += (.78-orm[use,1])*skin[use]
    orm[use,2] *= 1-skin[use]

    # Replace the tooth-shaped color bleed on the neck/shirt line with a
    # continuous bound collar in the same fabric and under the original lapels.
    bound = np.interp(px,[324,344,365,384,399,416,433,453],
                       [473,484,491,493,491,487,480,469])
    trim = (smooth(320,348,px)*smooth(452,426,px)*smooth(.021,.003,y)
            *smooth(42,14,abs(py-bound)))
    fabric = np.array([.526,.479,.400]) + (.010*np.sin(1.7*px)*np.cos(1.2*py))[:,None]
    edge = smooth(bound-2,bound+2,py)
    neck_color = base[:,:3]+(continuous-base[:,:3])*.24
    collar = neck_color*(1-edge[:,None])+fabric*edge[:,None]
    base[:,:3] += (collar-base[:,:3])*trim[:,None]
    normal[:,:3] += (np.array([.5,.5,1])-normal[:,:3])*.76*trim[:,None]
    orm[:,1] += (.89-orm[:,1])*trim
    orm[:,2] *= 1-trim


def classify(points, color):
    x, y, z = points.T
    red, green, blue = color[:, :3].T
    band_axis = (points-WRIST) @ FOREARM
    # The two falloffs follow the rolled rims and are tilted with the wrist.
    band = ((x > .118) & (y > -.083) & (band_axis > -.010) & (band_axis < .043)
            & (z < .555) & (z > .464))
    skin = (red > .51) & (red-green > .16) & (green-blue < .24)
    gold = (green-blue > .075) & (red-green < .18)
    band &= gold | ~skin | ((band_axis > .000) & (band_axis < .034))

    front = y < -.034
    # The bag and diagonal strap are in front of the torso. The narrow center
    # opening belongs to the shirt, even where the lighting makes it dark.
    bag = (x < -.025) & (x > -.151) & (y < -.049) & (z < .568) & (z > .456)
    strap_center = np.interp(z, [.49,.56,.61,.67,.73,.79], [-.102,-.046,-.020,.015,.046,.080])
    leather = (red-blue > .101) & (red-green > .034)
    strap = front & (z > .50) & (z < .807) & (abs(x-strap_center) < .038) & leather
    shirt_left = np.interp(z, [.50,.59,.68,.74,.80], [.032,.029,.026,.027,-.004])
    shirt_right = np.interp(z, [.50,.60,.682,.735,.80], [.061,.056,.044,.052,.053])
    shirt = front & (x > shirt_left) & (x < shirt_right) & (z > .506) & (z < .811)
    linen = (red > .28) & (red-blue > .073) & (green-blue > .026)
    shirt |= front & linen & (abs(x-.042) < .035) & (z > .505) & (z < .813)
    waist = front & (z < .520) & (x > .020) & (x < .067)
    sleeve = np.clip((abs(x)-.077)*11,0,1)
    hem = .488+sleeve*.042+np.where((x < 0) & (abs(x)>.106),.026*sleeve,0)
    arm = (abs(x) > .109) & (z < .607) & skin
    collar = .793 + .020*smooth(-.023,.041,y)
    # The raised lapels are jacket, but the inner neckline is skin and shirt.
    # Keeping that band out of jacket also keeps the red tint out of the tee.
    open_neck = ((z > .755) & (z < .841) & (y < .006) &
                 (x > -.007+.020*smooth(.803,.755,z)) &
                 (x < .046-.011*smooth(.799,.755,z)))
    jacket = ((z > hem) & (z < collar) & ~bag & ~strap & ~shirt &
              ~waist & ~arm & ~band & ~open_neck)
    return band, jacket, bag | strap


def pad_edits(original, modified, mask, covered):
    """Extend the changed texels across UV island padding for mip filtering."""
    canvas = original.copy()
    canvas[covered] = modified
    pending = mask.copy()
    blocked = covered.copy()
    for _ in range(6):
        spread = np.zeros_like(pending)
        for axis, shift in ((0,1),(0,-1),(1,1),(1,-1)):
            fill = np.roll(pending,shift,axis) & ~blocked & ~spread
            if axis == 0:
                fill[0 if shift == 1 else -1] = False
            else:
                fill[:, 0 if shift == 1 else -1] = False
            if fill.any():
                yy, xx = np.where(fill)
                canvas[yy, xx] = canvas[yy-(shift if axis == 0 else 0), xx-(shift if axis == 1 else 0)]
            spread |= fill
        blocked |= spread
        pending = spread
    return canvas


def textures(body, points, normals, faces, uv, arm, fringe, original):
    imported, maps = source_maps(body)
    atlas = atlas_surface(points, normals, faces, uv, fringe, original)
    covered = atlas[:,:,6] != 0
    positions = atlas[covered, :3]
    directions = atlas[covered, 3:6]
    base, normal, orm = (maps[key] for key in ("basecolor","normal","rm"))
    ao = bake_ao(body, imported)
    orm[:,:,0] = np.where(ao[:,:,3] > .5, .42+.58*ao[:,:,0], 1)
    # Identify the sleeve, bag, and bracer on the original color atlas.
    face_uv = uv.mean(axis=1)*SIZE-.5
    centers = points[faces].mean(axis=1)
    band, jacket, gear = classify(centers, sample(base,*face_uv.T))
    jacket &= ~((arm[faces] != 0).all(axis=1) & (centers[:,2] < .564))
    band &= (arm[faces] == 1).all(axis=1)
    gear &= (arm[faces] == 0).all(axis=1)
    bands, _, _ = classify(positions, base[covered])
    repaired = base[covered]
    new_normal = normal[covered]
    new_orm = orm[covered]
    repair_face(body, positions, directions, atlas[covered,7], atlas[covered,8:11],
                repaired, new_normal, new_orm)
    _, cloth, _ = classify(positions, base[covered])
    new_orm[cloth,1] = np.maximum(new_orm[cloth,1],.86)
    new_orm[cloth,2] *= .24
    changed = (np.max(abs(repaired-base[covered]),axis=1) > .001) | cloth
    edit_mask = np.zeros_like(covered)
    edit_mask[covered] = changed
    base = pad_edits(base, repaired, edit_mask, covered)
    normal = pad_edits(normal, new_normal, edit_mask, covered)
    orm = pad_edits(orm, new_orm, edit_mask, covered)
    # Store a lighter version and cancel its exposure with the default
    # material factor. The game replaces that factor for the red outfit.
    jacket_base = base.copy()
    rgb = base[:, :, :3]
    linear = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
    linear = np.minimum(1, linear/JACKET_FACTOR)
    jacket_base[:, :, :3] = np.where(linear <= .0031308, linear*12.92,
                                    1.055*linear**(1/2.4)-.055)
    emission = np.zeros_like(base)
    emission[:,:,3] = 1
    gold = base[covered, :3][bands]
    groove = smooth(.22,.53,gold[:, 0])*(1-.70*smooth(.52,.79,gold[:, 0]))
    radiance = (groove[:, None]*np.array([.95,.53,.10]) + gold*.13)
    mask = np.zeros_like(covered)
    mask[covered] = bands
    emission[mask, :3] = radiance
    emission = pad_edits(emission, emission[covered], mask, covered)
    images = [
        TextureAtlas.pack_image("Xiaole Base Color", base, "sRGB"),
        TextureAtlas.pack_image("Xiaole Jacket Color", jacket_base, "sRGB"),
        TextureAtlas.pack_image("Xiaole Normal", normal, "Non-Color"),
        TextureAtlas.pack_image("Xiaole ORM", orm, "Non-Color"),
        TextureAtlas.pack_image("Bracer Gold Engraving", emission, "sRGB"),
    ]
    return images, band, jacket, gear


def materials(images):
    base, jacket, normal, orm, emission = images
    atlas = TextureAtlas.__new__(TextureAtlas)
    atlas.images = (base, orm, normal)
    body_material = atlas.make_material("Xiaole", 0)
    bracer_material = atlas.make_material("glow", 0)
    nodes, links = bracer_material.node_tree.nodes, bracer_material.node_tree.links
    glow = nodes.new("ShaderNodeTexImage")
    glow.image = emission
    shader = nodes.get("Principled BSDF")
    links.new(glow.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = .28
    atlas.images = (jacket, orm, normal)
    jacket_material = atlas.make_material("jacket", 0)
    nodes, links = jacket_material.node_tree.nodes, jacket_material.node_tree.links
    color = nodes.get("Principled BSDF").inputs["Base Color"]
    texture = color.links[0].from_socket
    multiply = nodes.new("ShaderNodeMix")
    multiply.data_type = "RGBA"
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1
    multiply.inputs[7].default_value = (JACKET_FACTOR,)*3 + (1,)
    links.new(texture, multiply.inputs[6])
    links.new(multiply.outputs[2], color)
    return body_material, jacket_material, bracer_material


def split_bracer(body, mask, jacket, material_set):
    body.data.materials.clear()
    for material in material_set:
        body.data.materials.append(material)
    for poly in body.data.polygons:
        poly.material_index = 2 if mask[poly.index] else int(jacket[poly.index])
    activate(body)
    body.active_material_index = 2
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.material_slot_select()
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    bracer, = [obj for obj in bpy.context.selected_objects if obj != body]
    bracer.name = "Bracer"
    return bracer


def vertex_graph(body, points):
    """Treat matching vertices on either side of a UV seam as one point."""
    vertices, equivalent = np.unique(np.round(points, 5), axis=0, return_inverse=True)
    edges = equivalent[np.array([edge.vertices[:] for edge in body.data.edges])]
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    return vertices, equivalent, edges


def neighbor_indices(edges, count):
    a, b = np.concatenate((edges[:,0],edges[:,1])), np.concatenate((edges[:,1],edges[:,0]))
    degrees = np.bincount(a, minlength=count)
    return a, b, np.maximum(1,degrees)


def arm_components(body, points):
    """Identify the hands and free sleeves by connectivity, even next to cargo pockets."""
    vertices, equivalent, edges = vertex_graph(body, points)
    neighbors = [set() for _ in vertices]
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)

    regions = np.zeros(len(vertices), dtype=np.int8)
    for sign, height in ((1,.566), (-1,.590)):
        palm = np.array((sign*.150,-.039,.423))
        seed = np.argmin(np.linalg.norm(vertices-palm, axis=1))
        available = set(np.flatnonzero(vertices[:,2] < height))
        available.remove(seed)
        queue = [seed]
        while queue:
            vertex = queue.pop()
            regions[vertex] = sign
            adjacent = available & neighbors[vertex]
            available.difference_update(adjacent)
            queue.extend(adjacent)
        assert 400 < np.count_nonzero(regions == sign) < 1700, "Sleeve is fused below the split height"
    return regions[equivalent]


def skeleton(root, transform):
    bones = [
        ("pelvis", (0,.018,.449), (0,.017,.468), None),
        ("spine_01", (0,.017,.468), (0,.024,.621), "pelvis"),
        ("spine_03", (0,.024,.621), (.006,.019,.770), "spine_01"),
        ("head", HEAD_NECK, (.014,-.003,.967), "spine_03"),
    ]
    joints = {
        "l": ((.087,.041,.742),(.140,.025,.610),WRIST,(.141,-.047,.414),
              (.048,.034,.471),(.072,.026,.258),(.078,.035,.076),(.103,-.067,.027)),
        "r": ((-.087,-.004,.738),(-.134,-.021,.609),(-.151,-.054,.475),(-.152,-.049,.414),
              (-.049,.018,.473),(-.087,-.014,.273),(-.129,-.042,.078),(-.133,-.122,.026)),
    }
    for side, (shoulder, elbow, wrist, palm, hip, knee, ankle, toe) in joints.items():
        bones.extend((
            (f"upperarm_{side}", shoulder, elbow, "spine_03"),
            (f"lowerarm_{side}", elbow, wrist, f"upperarm_{side}"),
            (f"hand_{side}", wrist, palm, f"lowerarm_{side}"),
            (f"thigh_{side}", hip, knee, "pelvis"),
            (f"calf_{side}", knee, ankle, f"thigh_{side}"),
            (f"foot_{side}", ankle, toe, f"calf_{side}"),
        ))
    return rig_object("Xiaole Skeleton", root, [(name, transform(a), transform(b), parent)
                                                for name, a, b, parent in bones])


def bind(body, rig, positions, gear, cuff, arm):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    names = {group.index: group.name for group in body.vertex_groups}
    groups = {group.name: group for group in body.vertex_groups}
    for name in rig.data.bones.keys():
        if name not in groups:
            groups[name] = body.vertex_groups.new(name=name)
    vertices, equivalent, edges = vertex_graph(body, positions)
    count = np.bincount(equivalent)
    a, b, degrees = neighbor_indices(edges, len(vertices))
    gear = np.bincount(equivalent, weights=gear)/count
    for _ in range(18):
        mean = np.bincount(a, weights=gear[b], minlength=len(vertices))/degrees
        gear += .65*(mean-gear)
    used = set()
    solved = np.zeros((len(positions),len(groups)), dtype=np.float32)
    for vertex, point, gear_weight, is_cuff, free_arm in zip(body.data.vertices, positions, gear[equivalent], cuff, arm):
        x, y, z = point
        side = "l" if x > 0 else "r"
        ax = abs(x)
        heat = {names[g.group]: g.weight for g in vertex.groups}
        used.update(name for name, weight in heat.items() if weight > .01)
        if vertex.groups:
            for index in [group.group for group in vertex.groups]:
                body.vertex_groups[index].remove([vertex.index])
        hand = f"hand_{side}"
        lower = f"lowerarm_{side}"
        upper = f"upperarm_{side}"
        forearm = point-WRIST
        arm_limit = .566 if side == "l" else .590
        arm_heat = heat.get(upper,0)+heat.get(lower,0)+heat.get(hand,0)
        shoulder = smooth(.074,.135,ax)
        heat_mix = smooth(.565,.734,z)*.77
        sleeve = 0
        if z >= arm_limit:
            sleeve = ((1-heat_mix)*shoulder + heat_mix*arm_heat)*smooth(.790,.734,z)
        if free_arm:
            sleeve = 1.0
            side = "l" if free_arm == 1 else "r"
        if is_cuff:
            weights = {"hand_l": 1.0}
        elif z > .787:
            head = smooth(.783,.825,z+.13*max(0,-y-.013))
            weights = {"head": head, "spine_03": 1-head}
        elif sleeve > .001:
            # Anchor the cuffs and collapsed fingers. Use the heat solution at
            # the shoulder only, where sleeve and torso actually meet.
            if side == "l":
                hand_weight = smooth(.089,.054,forearm @ FOREARM)
            else:
                hand_weight = smooth(.526,.459,z)
            elbow = .610 if side == "l" else .609
            forearm_weight = smooth(elbow+.053,elbow-.049,z)
            weights = {hand: sleeve*hand_weight,
                       lower: sleeve*(1-hand_weight)*forearm_weight,
                       upper: sleeve*(1-hand_weight)*(1-forearm_weight),
                       "spine_03": 1-sleeve}
        else:
            hip_weight = smooth(.519,.388,z)
            knee = .258 if side == "l" else .273
            calf_weight = smooth(knee+.065,knee-.063,z)
            foot_weight = smooth(.112,.063,z)
            chest_weight = smooth(.493,.671,z)
            spine_weight = smooth(.466,.524,z)
            separate_legs = np.clip((.425-z)*2.2, .004, .052)
            left = smooth(-separate_legs,separate_legs,x)
            thigh = hip_weight*(1-foot_weight)*(1-calf_weight)
            weights = {f"foot_{side}": hip_weight*foot_weight,
                       f"calf_{side}": hip_weight*(1-foot_weight)*calf_weight,
                       "thigh_l": thigh*left,
                       "thigh_r": thigh*(1-left),
                       "pelvis": (1-hip_weight)*(1-spine_weight),
                       "spine_01": (1-hip_weight)*spine_weight*(1-chest_weight),
                       "spine_03": (1-hip_weight)*chest_weight}
        if gear_weight:
            gear_weight = smooth(.015,.80,gear_weight)
            weights = {name: weight*(1-gear_weight) for name, weight in weights.items()}
            weights["spine_03"] = weights.get("spine_03",0)+gear_weight
        total = sum(weights.values())
        for name, weight in weights.items():
            solved[vertex.index, groups[name].index] = weight/total

    # The scanner joined the inner sleeves to the jacket below both armpits.
    # Relax the heat weights across those bridges, keeping the wrists and the
    # solid jacket front pinned instead of dragging the torso with the arms.
    weights = np.column_stack([np.bincount(equivalent, weights=channel)/count for channel in solved.T])
    x, _, z = vertices.T
    lower = np.where(x > 0, .534, .551)
    blend = .92*smooth(lower,lower+.027,z)*smooth(.727,.681,z)*smooth(.049,.085,abs(x))
    for _ in range(44):
        mean = np.column_stack([np.bincount(a, weights=channel[b], minlength=len(vertices))/degrees
                                for channel in weights.T])
        weights += blend[:,None]*(mean-weights)

    by_index = {group.index: group for group in groups.values()}
    for vertex, row in zip(body.data.vertices, weights[equivalent]):
        active = np.argsort(row)[-4:]
        total = row[active].sum()
        for index in active:
            if row[index] > 1e-5:
                by_index[index].add([vertex.index], row[index]/total, "REPLACE")
    print("Heat weights:", ", ".join(sorted(used)))


def direction_pose(rig, side, directions):
    names=[f"{label}_{side}" for label in ("upperarm","lowerarm","hand")]
    result={}
    accumulated=Matrix.Identity(3)
    for name, target in zip(names,directions):
        bone=rig.data.bones[name]
        rest=(bone.tail_local-bone.head_local).normalized()
        wanted=accumulated.inverted() @ Vector(target).normalized()
        turn=rest.rotation_difference(wanted)
        result[name]=(tuple(turn.axis),math.degrees(turn.angle),(0,0,0))
        accumulated=accumulated @ turn.to_matrix()
    return result


def animate(rig):
    def turn(x=0,y=0,z=0,offset=(0,0,0)):
        axes=((1,0,0),(0,1,0),(0,0,1))
        for value, axis in zip((x,y,z),axes):
            if value:
                return (axis,value,offset)
        return (axes[0],0,offset)

    def pose(left=None, right=None, **body):
        neutral=((.29,-.03,-1),(.19,-.29,-1),(.03,-.24,-1))
        l=left or neutral
        r=right or tuple((-x,y,z) for x,y,z in neutral)
        return (direction_pose(rig,"l",l) | direction_pose(rig,"r",r)
                | body)

    neutral=pose(right=((-0.27,-.09,-1),(-.16,-.31,-1),(-.08,-.20,-1)))
    breathe=pose(spine_03=turn(x=-3))
    relax=pose(spine_03=turn(x=1.7))
    prep=pose(left=((.52,.24,-.83),(-.01,-.41,.91),(-.05,-.59,.8)),
              spine_03=turn(z=-8))
    reach=pose(left=((.17,-.96,-.17),(-.10,-.995,.12),(-.18,-.97,-.10)),
               right=((-0.4,.35,-1),(-.2,-.28,-1),(-.1,-.34,-1)),
               spine_03=turn(z=11))
    recoil=pose(left=((.34,.26,-.80),(.12,-.57,.30),(.1,-.82,.27)),
                right=((-0.52,.34,-.72),(-.07,-.63,.55),(-.01,-.83,.35)),
                spine_01=turn(x=-12))
    cheer=pose(left=((.58,-.30,-.43),(.0,-.2,.94),(.1,-.19,.98)),
               spine_03=turn(y=-6))
    guard=pose(left=((.42,.04,-.90),(-.74,-.49,.48),(-.67,-.43,.6)),
               right=((-0.36,-.08,-.85),(.43,-.75,.28),(.27,-.87,.35)),
               spine_03=turn(x=1))
    guard_peak=guard | {"spine_03":turn(x=-2)}
    # Compensate for the upper-body turn so the eyes keep their direction
    # through breathing, recoil and the raised arm in Victory.
    def level_head(pose):
        inherited = Quaternion()
        for spine in ("spine_01", "spine_03"):
            axis, angle, _ = pose.get(spine, turn())
            inherited @= Quaternion(axis, math.radians(angle))
        gaze = Quaternion((0,0,1), math.radians(-4)) @ Quaternion((1,0,0), math.radians(HEAD_PITCH))
        rotation = inherited.inverted() @ gaze
        return pose | {"head": (tuple(rotation.axis), math.degrees(rotation.angle),(0,0,0))}

    for name,length,poses in (
        ("Idle",3,{0:neutral, 15:breathe, 31:neutral, 46:relax, 60:neutral}),
        ("Cast",.7,{0:neutral, 3:prep, 7:reach, 9:reach, 14:neutral}),
        ("Hit",.6,{0:neutral, 3:recoil, 7:pose(spine_03=turn(x=7)), 12:neutral}),
        ("Victory",1.5,{0:neutral, 6:prep, 13:cheer, 20:cheer, 30:cheer}),
        ("Charge",1,{0:guard, 10:guard_peak, 20:guard}),
    ):
        clip(rig,name,length,{frame: level_head(pose) for frame,pose in poses.items()})
    idle = rig.animation_data.nla_tracks["Idle"].strips[0]
    rig.animation_data.action = idle.action
    rig.animation_data.action_slot = idle.action_slot
    bpy.context.scene.frame_set(0)


def build():
    bpy.context.preferences.view.language = "en_US"
    root = new_asset("Hero")
    body = load_mesh()
    original, _, faces, uv = geometry(body)
    scale = HEIGHT/np.ptp(original[:,2])
    fringe = reshape_head(body, original, faces, uv)
    points, normals, faces, uv = geometry(body)
    arm = arm_components(body, points)
    images, band, jacket, gear_faces = textures(body, points, normals, faces, uv, arm, fringe, original)
    # Put the origin between the centers of the soles.
    sole = points[points[:, 2] < .024]
    left, right = sole[sole[:, 0] > 0], sole[sole[:, 0] < 0]
    centers = [(foot.min(axis=0)+foot.max(axis=0))*.5 for foot in (left,right)]
    origin = np.mean(centers,axis=0)
    origin[2] = points[:, 2].min()

    def transform(point):
        return (point-origin)*scale

    # Transfer the satchel/strap classification before splitting the cuff.
    counts = np.bincount(faces.ravel(), minlength=len(points))
    votes = np.bincount(faces[gear_faces].ravel(), minlength=len(points))
    gear = body.data.attributes.new("Upper body gear", "FLOAT", "POINT")
    gear.data.foreach_set("value", (votes/np.maximum(1,counts)).astype(np.float32))
    cuff = body.data.attributes.new("Cuff seam", "BOOLEAN", "POINT")
    cuff.data.foreach_set("value", np.bincount(faces[band].ravel(), minlength=len(points)) > 0)
    arms = body.data.attributes.new("Sleeve region", "INT", "POINT")
    arms.data.foreach_set("value", arm.astype(np.int32))
    bracer = split_bracer(body, band, jacket, materials(images))
    positions = np.array([v.co[:] for v in body.data.vertices])
    gear = [value.value for value in body.data.attributes["Upper body gear"].data]
    cuff = [value.value for value in body.data.attributes["Cuff seam"].data]
    arm = [value.value for value in body.data.attributes["Sleeve region"].data]
    for obj in (body, bracer):
        obj.data.attributes.remove(obj.data.attributes["Upper body gear"])
        obj.data.attributes.remove(obj.data.attributes["Cuff seam"])
        obj.data.attributes.remove(obj.data.attributes["Sleeve region"])
        for vertex in obj.data.vertices:
            vertex.co = transform(np.array(vertex.co))
    rig = skeleton(root, transform)
    bind(body, rig, positions, gear, cuff, arm)
    bone_parent(bracer, rig, "hand_l")
    muzzle = empty("Muzzle", transform(np.array((.181,-.070,.452))))
    bone_parent(muzzle, rig, "hand_l")
    animate(rig)
    root.rotation_euler.z = math.pi/2
    export(root, ROOT/"public"/"models"/"hero.glb", use_rest_pose=False, apply_modifiers=False)
    center = (0,0,.61)
    face = (.014,.025,1.065)
    studio(HEIGHT, root, "hero", [
        ("front", center, math.pi/2, .025, 1.39),
        ("side", center, 0, .025, 1.39),
        ("back", center, -math.pi/2, .025, 1.39),
        ("three-quarter", center, math.pi*.71, .055, 1.39),
        ("head-front", face, math.pi/2, .00, .346),
        ("head-three-quarter", face, math.pi*.695, .00, .346),
        ("head-right", face, math.pi*.305, .00, .346),
        ("head-profile", face, math.pi, .00, .346),
        ("concept", center, math.pi*.56, .020, 1.38),
    ])


if __name__ == "__main__":
    build()
