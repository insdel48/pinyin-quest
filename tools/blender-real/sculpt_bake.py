"""Bake object-space staining, lit edges, cavities and engraved relief into UV maps."""
import numpy as np

from bake import bleed, normal_from_height, rasterize, recess_and_ao
from bronze import unwrap
from common import TextureAtlas, value_noise
from materials import FAMILIES

SCULPT_MATERIAL = "Sculpt with baked recesses"


def bake_sculpt(atlas, name, pieces, *, tile=512):
    """Bake each (mesh, material family, relief field); fields return depth and lip."""
    material = atlas.make_material(SCULPT_MATERIAL, 0)
    columns = 2
    rows = (len(pieces)+1)//columns
    if not 1 <= rows <= 4 or tile * max(columns, rows) > 2048:
        raise ValueError("Pack up to eight sculpt sections in one atlas")
    width, height = columns*tile, rows*tile
    textures = [np.ones((height,width,4), dtype=np.float32) for _ in range(3)]
    for index, (obj, family, design) in enumerate(pieces):
        unwrap(obj)
        mesh = obj.data
        positions = [tuple(obj.matrix_world @ v.co) for v in mesh.vertices]
        normals = [tuple(obj.matrix_world.to_3x3() @ v.normal) for v in mesh.vertices]
        fields = np.column_stack((positions, normals, recess_and_ao(mesh, .13))).astype(np.float32)
        maps, occupied = rasterize(mesh, tile, fields)
        x,y,z,nx,ny,nz,curvature,occlusion = maps.transpose(2,0,1)
        groove, edge = design(x,y,z,nx,ny,nz) if design else (np.zeros_like(x), np.zeros_like(x))
        rng = np.random.default_rng(941+index)
        broad = value_noise(rng,tile,13)
        grain = .68*value_noise(rng,tile,109) + .32*value_noise(rng,tile,229)
        # Object-space strata align through the smart UV seams.
        mineral = np.sin(18*z + 3*np.sin(7*x) + 2*np.cos(y*13))
        dark, bright, stain, rough, metal = FAMILIES[family]
        edge_wear = np.clip(-curvature*5 + edge*.57 + np.maximum(nz,0)*.12,0,.64)
        recess = np.clip(curvature*5 + .62*occlusion + groove*.86 + .31*broad,0,.94)
        rgb = np.array(dark) + edge_wear[...,None]*(np.subtract(bright,dark))
        rgb += recess[...,None]*(np.subtract(stain,dark))
        rgb *= (1 + broad*.24 + grain*.31 + mineral*.055)[...,None]
        granite = family == "granite"
        if granite:
            # Soft stone bands and small mineral crystals, with darker pigment only in recesses.
            pigment = np.clip(.48*occlusion + groove*.84,0,.88)
            rgb = np.array(dark) + pigment[...,None]*np.subtract(stain,dark)
            mica = np.clip((grain-.026)*.59,0,.18)
            quartz = np.clip((-grain-.072)*.57,0,.11)
            rgb *= (1-mica+quartz+.036*broad-.42*groove)[...,None]
        ambient = np.clip(1-.66*occlusion-.26*groove,.38,1)
        orm = np.stack((ambient, np.clip(rough+.10*recess-.17*edge_wear+.10*grain,0,1),
                        np.broadcast_to(metal,x.shape)), axis=-1)
        relief_height = .18*grain + edge*.14 - groove*.20
        normal = normal_from_height(relief_height + (.012 if granite else .073)*mineral,
                                    1.2 if granite else 3.5)
        left, bottom = index%columns*tile, index//columns*tile
        for dest, layer in zip(textures,(rgb,orm,normal)):
            dest[bottom:bottom+tile,left:left+tile,:3] = bleed(
                np.clip(layer,0,1).astype(np.float32), occupied, 9)
        for loop in mesh.uv_layers.active.data:
            u,v = loop.uv
            loop.uv = ((left+3+(tile-6)*u)/width,(bottom+3+(tile-6)*v)/height)
        mesh.materials.clear()
        mesh.materials.append(material)
        for polygon in mesh.polygons:
            polygon.material_index = 0
    nodes = [node for node in material.node_tree.nodes if node.type == "TEX_IMAGE"]
    for node, image, label, space in zip(nodes, textures, ("Stain", "Cavity ORM", "Relief normal"),
                                        ("sRGB", "Non-Color", "Non-Color")):
        node.image = TextureAtlas.pack_image(f"{name} {label}", image, space)
