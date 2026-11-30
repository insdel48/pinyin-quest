"""Build xiaole from two Tripo scans (body, high-detail head), with the game rig, in Blender."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ART, ROOT, TextureAtlas, activate, bone_parent, clip, empty,
                    export, new_asset, rig_object, studio)

SIZE = 2048
HEIGHT = 1.22
HEAD_NECK = (.006, .008, .790)
HEAD_PITCH = 9
# The head scan's nose tip and the body scan's nose tip, in each scan's own
# normalized space (the head scan is 1 unit tall, the body scan 1 unit tall).
HEAD_SOURCE = np.array((.029, -.281, .703))
HEAD_TARGET = np.array((.0156, -.068, .878))
HEAD_SCALE = .39
# The cut is lower at the front, so the new scan supplies the whole neck,
# and higher at the back, where both scans' hoods coincide.
NECK_PLANE = (0, 0, .797)
NECK_NORMAL = (0, -.15, 1)
NECK_SKIRT = .022
# Below this height and outside the neck, the head scan's faces are hood.
NECK_AXIS = (.012, .008)
HOOD_TOP = .823
HOOD_RADIUS = .075
TRIANGLES = 71_900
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

def atlas_surface(points, faces, uv):
    """Rasterize the UV triangles to recover the surface position of each texel."""
    atlas = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    for face, triangle in zip(faces, uv*SIZE-.5):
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
            region[hit, 3] = 1
    return atlas


def source_maps(obj):
    imported = obj.data.materials[0]
    maps = {}
    for node in imported.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            image = node.image
            role = image.name.rsplit("_", 1)[-1].split(".")[0]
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


def delete_faces(obj, doomed):
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.faces.ensure_lookup_table()
    bmesh.ops.delete(mesh, geom=[mesh.faces[i] for i in np.flatnonzero(doomed)], context="FACES")
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def face_centers(obj):
    centers = np.empty(len(obj.data.polygons)*3, dtype=np.float32)
    obj.data.polygons.foreach_get("center", centers)
    return centers.reshape(-1, 3)


def face_colors(obj, color):
    """Sample the base color at the UV center of every face."""
    mesh = obj.data
    uv = np.empty(len(mesh.loops)*2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("loop_total", totals)
    center = np.add.reduceat(uv.reshape(-1, 2), starts)/totals[:, None]
    return sample(color, *(center*SIZE-.5).T)


def skin(color):
    red, green, blue = color[:, :3].T
    return (red > .30) & (red-green > .07) & (red-blue > .13)


def bisect(obj, keep_above):
    """Cut along the neck plane: it sits under the chin and above the hood's crown.

    The kept head gets a skirt hanging from the cut edge, so the neck reaches
    into the body's collar without a gap at any viewing angle."""
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.bisect_plane(mesh, geom=mesh.verts[:]+mesh.edges[:]+mesh.faces[:], dist=1e-6,
                           plane_co=NECK_PLANE, plane_no=NECK_NORMAL,
                           clear_inner=keep_above, clear_outer=not keep_above)
    if keep_above:
        rim = [edge for edge in mesh.edges if edge.is_boundary]
        skirt = bmesh.ops.extrude_edge_only(mesh, edges=rim)["geom"]
        bmesh.ops.translate(mesh, verts=[v for v in skirt if isinstance(v, bmesh.types.BMVert)],
                            vec=(0, 0, -NECK_SKIRT))
    bmesh.ops.triangulate(mesh, faces=[face for face in mesh.faces if len(face.verts) > 3])
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def remove_head(body):
    """Drop the full-body scan's low-detail head; the collar and hood stay."""
    bisect(body, keep_above=False)


def drop_fragments(obj, smallest=60):
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.faces.ensure_lookup_table()
    island = np.full(len(mesh.faces), -1)
    count = 0
    for face in mesh.faces:
        if island[face.index] >= 0:
            continue
        island[face.index] = count
        pending = [face]
        while pending:
            for edge in pending.pop().edges:
                for other in edge.link_faces:
                    if island[other.index] < 0:
                        island[other.index] = count
                        pending.append(other)
        count += 1
    mesh.free()
    delete_faces(obj, np.bincount(island)[island] < smallest)


def load_head(budget):
    """Fit the high-detail head-and-shoulders scan onto the body's neck."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(ART/"tripo"/"xiaole-head-raw.glb"), merge_vertices=True)
    imported = set(bpy.context.scene.objects) - before
    head, = [obj for obj in imported if obj.type == "MESH"]
    head.name = "Xiaole Head"
    activate(head)
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for obj in imported - {head}:
        bpy.data.objects.remove(obj)
    points = np.array([v.co[:] for v in head.data.vertices])
    points = (points-HEAD_SOURCE)*HEAD_SCALE + HEAD_TARGET
    head.data.vertices.foreach_set("co", points.astype(np.float32).ravel())
    head.data.update()
    # Keep the head and the bare neck, which tucks under the body's collar;
    # the scan's own hood and shoulders give way to the body's.
    imported, maps = source_maps(head)
    bisect(head, keep_above=True)
    drop_fragments(head)
    triangles = sum(len(p.vertices)-2 for p in head.data.polygons)
    if triangles > budget:
        reduce_inside_charts(head, budget)
    return head, imported, maps


def reduce_inside_charts(obj, budget):
    """Decimate without moving UV chart borders, which would smear the face texture."""
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    uv = mesh.loops.layers.uv.active
    border = set()
    for edge in mesh.edges:
        loops = [loop for face in edge.link_faces for loop in face.loops if loop.edge == edge]
        if len(loops) != 2:
            border.update(v.index for v in edge.verts)
            continue
        a, b = loops
        # Adjacent faces wind the shared edge in opposite directions.
        if ((a[uv].uv-b.link_loop_next[uv].uv).length > 1e-5
                or (a.link_loop_next[uv].uv-b[uv].uv).length > 1e-5):
            border.update(v.index for v in edge.verts)
    mesh.free()
    group = obj.vertex_groups.new(name="Inside UV charts")
    group.add([v.index for v in obj.data.vertices if v.index not in border], 1, "REPLACE")
    activate(obj)
    modifier = obj.modifiers.new("Game polygon budget", "DECIMATE")
    modifier.vertex_group = group.name
    modifier.ratio = budget/sum(len(p.vertices)-2 for p in obj.data.polygons)
    for _ in range(8):
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        reached = sum(len(p.vertices)-2 for p in evaluated.polygons)
        print(f"Head decimation ratio {modifier.ratio:.3f}: {reached} triangles")
        if reached <= budget:
            break
        modifier.ratio *= .995*budget/reached
    assert reached <= budget, "The UV chart borders alone exceed the head's triangle budget"
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.vertex_groups.remove(obj.vertex_groups["Inside UV charts"])


def head_material(head, imported, maps):
    """Face and hair, plus the strip of hood the head scan supplies above the cut,
    which is dyed with the rest of the jacket."""
    base, normal, orm = (maps[key] for key in ("basecolor", "normal", "rm"))
    centers = face_centers(head)
    hood = ((centers[:,2] < HOOD_TOP) & (neck_distance(centers) > HOOD_RADIUS)
            & ~skin(face_colors(head, base)))
    ao = bake_ao(head, imported)
    orm[:,:,0] = np.where(ao[:,:,3] > .5, .42+.58*ao[:,:,0], 1)
    color, orm, normal = (TextureAtlas.pack_image("Xiaole Head Color", base, "sRGB"),
                          TextureAtlas.pack_image("Xiaole Head ORM", orm, "Non-Color"),
                          TextureAtlas.pack_image("Xiaole Head Normal", normal, "Non-Color"))
    atlas = TextureAtlas.__new__(TextureAtlas)
    atlas.images = (color, orm, normal)
    head.data.materials.clear()
    head.data.materials.append(atlas.make_material("Xiaole Head", 0))
    head.data.materials.append(jacket_material(
        "jacket hood", TextureAtlas.pack_image("Xiaole Hood Color", lighten(base), "sRGB"),
        orm, normal))
    head.data.polygons.foreach_set("material_index", hood.astype(np.int32))


def neck_distance(points):
    return np.hypot(points[:,0]-NECK_AXIS[0], points[:,1]-NECK_AXIS[1])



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


def textures(body, imported, maps, points, faces, uv, arm):
    atlas = atlas_surface(points, faces, uv)
    covered = atlas[:,:,3] != 0
    positions = atlas[covered, :3]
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
    bands, cloth, _ = classify(positions, base[covered])
    new_orm = orm[covered]
    new_orm[cloth,1] = np.maximum(new_orm[cloth,1],.86)
    new_orm[cloth,2] *= .24
    cloth_mask = np.zeros_like(covered)
    cloth_mask[covered] = cloth
    orm = pad_edits(orm, new_orm, cloth_mask, covered)
    jacket_base = lighten(base)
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

def lighten(base):
    """A lighter color map whose exposure the jacket materials' factor cancels.

    The game replaces that factor to dye every jacket material for the red outfit."""
    lighter = base.copy()
    rgb = base[:, :, :3]
    linear = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
    linear = np.minimum(1, linear/JACKET_FACTOR)
    lighter[:, :, :3] = np.where(linear <= .0031308, linear*12.92, 1.055*linear**(1/2.4)-.055)
    return lighter


def jacket_material(label, color, orm, normal):
    atlas = TextureAtlas.__new__(TextureAtlas)
    atlas.images = (color, orm, normal)
    material = atlas.make_material(label, 0)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    socket = nodes.get("Principled BSDF").inputs["Base Color"]
    texture = socket.links[0].from_socket
    multiply = nodes.new("ShaderNodeMix")
    multiply.data_type = "RGBA"
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1
    multiply.inputs[7].default_value = (JACKET_FACTOR,)*3 + (1,)
    links.new(texture, multiply.inputs[6])
    links.new(multiply.outputs[2], socket)
    return material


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
    return body_material, jacket_material("jacket", jacket, orm, normal), bracer_material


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
    imported, maps = source_maps(body)
    remove_head(body)
    points, _, faces, uv = geometry(body)
    arm = arm_components(body, points)
    images, band, jacket, gear_faces = textures(body, imported, maps, points, faces, uv, arm)
    head = load_head(TRIANGLES-len(faces))
    head_material(*head)
    head = head[0]
    # Put the origin between the centers of the soles.
    sole = points[points[:, 2] < .024]
    left, right = sole[sole[:, 0] > 0], sole[sole[:, 0] < 0]
    centers = [(foot.min(axis=0)+foot.max(axis=0))*.5 for foot in (left,right)]
    origin = np.mean(centers,axis=0)
    origin[2] = points[:, 2].min()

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
    activate(body)
    head.select_set(True)
    bpy.ops.object.join()
    positions = np.array([v.co[:] for v in body.data.vertices])
    scale = HEIGHT/np.ptp(positions[:,2])

    def transform(point):
        return (point-origin)*scale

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
