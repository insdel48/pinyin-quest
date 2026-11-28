"""Build the Tripo xiaole mesh, corrected textures and game rig in Blender."""
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ART, ROOT, TextureAtlas, activate, bone_parent, clip, empty,
                    export, new_asset, rig_object, studio)

SIZE = 2048
HEIGHT = 1.22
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


def atlas_surface(points, normals, faces, uv, fringe):
    """Rasterize the original UV triangles to recover surface position and facing."""
    atlas = np.zeros((SIZE, SIZE, 8), dtype=np.float32)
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
    ((335,270), (475,155)), ((423,273), (549,166)),
    ((353,273), (491,159)), ((403,275), (535,166)),
    ((316,271), (456,153)), ((445,273), (567,169)),
    ((325,241), (463,140)), ((433,245), (552,150)),
    ((383,311), (511,195)), ((366,324), (495,202)), ((395,324), (529,205)),
    ((337,353), (475,219)), ((416,353), (548,225)), ((377,356), (512,230)),
    ((374,427), (506,266)), ((258,309), (409,187)), ((501,328), (579,206)),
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


def fringe_height(screen_x):
    return np.interp(screen_x, [270,285,308,329,350,373,398,422,446,465,481,494],
                     [302,261,231,226,221,210,201,193,193,214,267,309])


def repair_face(body, positions, normals, fringe, base, normal, orm):
    x, y, z = positions.T
    red, green, blue = base[:, :3].T
    px, py = 350+x*700/.38, 350+(.87-z)*700/.38
    # Keep the unambiguous original hair color. The lower face and jaw need a
    # geometric mask too: the gray blotches there have no skin chroma.
    warm = smooth(.12,.29,red)*smooth(.047,.15,red-blue)*smooth(.012,.07,red-green)
    neckline = np.interp(px, [240,275,300,327,350,375,399,425,454,487,516],
                        [348,375,434,451,472,494,481,443,394,377,343])
    head = smooth(neckline+3,neckline-9,py)
    side = smooth(.072,.023,y)
    chin = smooth(343,377,py)*smooth(238,283,px)*smooth(517,470,px)
    # Restore the lower ear on each side. Use the profile instead of color
    # there, since the Tripo texture carries a dark streak across the earlobes.
    profile = 350+y*700/.38
    left_ear = (smooth(343,365,profile)*smooth(442,418,profile)
                *smooth(302,327,py)*smooth(420,389,py)*smooth(.059,.072,x))
    right_ear = (smooth(365,384,profile)*smooth(441,419,profile)
                 *smooth(297,322,py)*smooth(404,366,py)*smooth(.059,.074,-x))
    hairline = fringe_height(px)
    inner = (smooth(hairline+1,hairline+14,py)*smooth(267,299,px)
             *smooth(495,463,px)*smooth(.022,-.043,y))
    repair = np.maximum.reduce((chin*side, left_ear, right_ear, inner))
    # The original texture paints skin over the end of this outer hair mesh.
    # Extend the neighboring hair color across the strand so the face visible
    # immediately behind it receives the photo projection without a false scar.
    stray = fringe*smooth(295,271,py)*smooth(.009,-.028,y)
    tone = np.array([.137,.090,.056])
    strands = .009*np.sin(1450*(x+.78*z)) + .014*np.cos(257*(x+.72*z))
    hair = tone + strands[:,None]
    tint = stray*smooth(.115,.30,red)*smooth(.024,.091,red-blue)
    base[:,:3] += (hair-base[:,:3])*tint[:,None]
    skin = np.maximum(warm*smooth(504,471,py), repair)*head*(1-stray)
    use = (z > .77) & (z < .956) & (skin > .002)
    coords, forward = projection(body, positions[use])
    sx, sy = coords.T
    image = bpy.data.images.load(str(ART/"tasks"/"A-hero.png"), check_existing=True)
    reference = sample(read_pixels(image), sx, image.size[1]-1-sy)[:, :3]
    outline = [(398,159),(413,163),(425,144),(441,152),(453,144),(471,132),
               (489,140),(518,120),(539,116),(557,109),(569,126),(577,147),
               (574,177),(584,180),(592,197),(590,217),(578,236),(567,237),
               (549,254),(527,268),(519,299),(514,328),(483,324),(426,303),
               (438,278),(435,252),(418,232),(401,221),(389,205),(386,174)]
    silhouette = polygon_margin(sx, sy, outline)
    facing = normals[use] @ forward
    xx, yy, zz = positions[use].T
    frontal = smooth(.071,.043,abs(xx-.012))*smooth(.016,-.062,yy)
    transfer = np.maximum(frontal, smooth(.14,.84,facing))*smooth(1,19,silhouette)
    # Ignore any reference fringe entering the forehead mask. Keep dark
    # painted details within the eye, nostril and lip band.
    fringe = smooth(126,154,sy)
    transfer *= np.maximum(fringe, smooth(.25,.60,reference[:,0]))
    transfer *= smooth(328,291,sy)
    forehead = smooth(245,215,py[use])
    transfer *= 1-.94*forehead

    # Use the painted expression on the front, with a gradual falloff towards
    # the ears. Restore the sides from a continuous skin tone, without cloning
    # shadow or hair from the single reference view.
    warmth = (.025*np.sin(xx*39+zz*26) + .012*np.cos(yy*73-zz*52)
              + .013*np.sin(xx*67+yy*31+zz*29))
    cheek = np.exp(-((abs(xx-.009)-.044)/.027)**2-((zz-.862)/.028)**2)
    clean = np.array([.827,.599,.445]) + warmth[:, None]
    clean += cheek[:, None]*np.array([.031,-.014,-.013])
    # The concept is lit from above. A slight lift in the shadows keeps the
    # neck usable under a second lighting pass in the game.
    jaw_shade = smooth(233,266,sy)*smooth(.04,.16,reference[:,0]-reference[:,2])
    shadow = jaw_shade*smooth(.74,.37,reference[:,0])*.36
    reference = reference*(1-shadow[:,None])+clean*shadow[:,None]
    corrected = clean*(1-transfer[:, None]) + reference*transfer[:, None]
    skin_alpha = skin[use, None]
    base[use, :3] += (corrected-base[use, :3])*skin_alpha
    normal[use, :3] += (np.array([.5,.5,1])-normal[use, :3])*(.99*skin_alpha)
    orm[use, 1] += (.70-orm[use, 1])*skin[use]
    orm[use, 2] *= 1-skin[use]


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
    jacket = (z > hem) & (z < collar) & ~bag & ~strap & ~shirt & ~waist & ~arm & ~band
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


def textures(body, points, normals, faces, uv, arm):
    imported, maps = source_maps(body)
    fringe = fringe_island(body, points, faces, uv)
    atlas = atlas_surface(points, normals, faces, uv, fringe)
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
    repair_face(body, positions, directions, atlas[covered,7], repaired, new_normal, new_orm)
    changed = np.max(abs(repaired-base[covered]),axis=1) > .001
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
        ("head", (.006,.008,.790), (.014,-.003,.967), "spine_03"),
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

    neutral=pose(right=((-0.27,-.09,-1),(-.16,-.31,-1),(-.08,-.20,-1)),
                 head=turn(y=-1.2))
    breathe=pose(spine_03=turn(x=-3),head=turn(y=2))
    relax=pose(spine_03=turn(x=1.7),head=turn(y=-1.4))
    prep=pose(left=((.52,.24,-.83),(-.01,-.41,.91),(-.05,-.59,.8)),
              spine_03=turn(z=-8),head=turn(z=4))
    reach=pose(left=((.17,-.96,-.17),(-.10,-.995,.12),(-.18,-.97,-.10)),
               right=((-0.4,.35,-1),(-.2,-.28,-1),(-.1,-.34,-1)),
               spine_03=turn(z=11),head=turn(z=-6))
    recoil=pose(left=((.34,.26,-.80),(.12,-.57,.30),(.1,-.82,.27)),
                right=((-0.52,.34,-.72),(-.07,-.63,.55),(-.01,-.83,.35)),
                spine_01=turn(x=-12),head=turn(x=-14))
    cheer=pose(left=((.58,-.30,-.43),(.0,-.2,.94),(.1,-.19,.98)),
               spine_03=turn(y=-6),head=turn(x=-6))
    guard=pose(left=((.42,.04,-.90),(-.74,-.49,.48),(-.67,-.43,.6)),
               right=((-0.36,-.08,-.85),(.43,-.75,.28),(.27,-.87,.35)),
               spine_03=turn(x=1),head=turn(x=4))
    guard_peak=guard | {"spine_03":turn(x=-2),"head":turn(x=2)}
    for name,length,poses in (
        ("Idle",3,{0:neutral, 15:breathe, 31:neutral, 46:relax, 60:neutral}),
        ("Cast",.7,{0:neutral, 3:prep, 7:reach, 9:reach, 14:neutral}),
        ("Hit",.6,{0:neutral, 3:recoil, 7:pose(spine_03=turn(x=7)), 12:neutral}),
        ("Victory",1.5,{0:neutral, 6:prep, 13:cheer, 20:cheer|{"head":turn(y=-5)}, 30:cheer}),
        ("Charge",1,{0:guard, 10:guard_peak, 20:guard}),
    ):
        clip(rig,name,length,poses)
    idle = rig.animation_data.nla_tracks["Idle"].strips[0]
    rig.animation_data.action = idle.action
    rig.animation_data.action_slot = idle.action_slot
    bpy.context.scene.frame_set(0)


def build():
    bpy.context.preferences.view.language = "en_US"
    root = new_asset("Hero")
    body = load_mesh()
    points, normals, faces, uv = geometry(body)
    arm = arm_components(body, points)
    images, band, jacket, gear_faces = textures(body, points, normals, faces, uv, arm)
    # Put the origin between the centers of the soles.
    sole = points[points[:, 2] < .024]
    left, right = sole[sole[:, 0] > 0], sole[sole[:, 0] < 0]
    centers = [(foot.min(axis=0)+foot.max(axis=0))*.5 for foot in (left,right)]
    origin = np.mean(centers,axis=0)
    origin[2] = points[:, 2].min()
    scale = HEIGHT/np.ptp(points[:, 2])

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
    face = (.085,.025,1.065)
    studio(HEIGHT, root, "hero", [
        ("front", center, math.pi/2, .025, 1.39),
        ("side", center, 0, .025, 1.39),
        ("back", center, -math.pi/2, .025, 1.39),
        ("three-quarter", center, math.pi*.71, .055, 1.39),
        ("head-front", face, math.pi/2, .00, .346),
        ("head-three-quarter", face, math.pi*.68, .045, .346),
        ("concept", center, math.pi*.56, .020, 1.38),
    ])


if __name__ == "__main__":
    build()
