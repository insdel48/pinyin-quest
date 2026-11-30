"""Pack clean sculpt-space relief into the Chapter 2 castings' game textures."""
from dataclasses import dataclass

import numpy as np

from bake import bleed, rasterize, recess_and_ao
from bronze import unwrap
from common import TextureAtlas
from sculpt_bake import SCULPT_MATERIAL


@dataclass(frozen=True)
class Finish:
    base: tuple
    recess: tuple
    edge: tuple
    inlay: tuple
    roughness: float
    metalness: float
    inlay_metalness: float
    groove_depth: float = .012
    edge_height: float = .014


def sampled_field(field, coordinates):
    return field(*coordinates[..., :6].transpose(2,0,1))


def emboss(obj, field, *, amount=.32, ground=.16):
    """Carry wide texture relief onto existing vertices without changing the budget."""
    mesh=obj.data
    world=obj.matrix_world
    data=np.array([[*(world@v.co),*(world.to_3x3()@v.normal)] for v in mesh.vertices])
    height,_=sampled_field(field,data[None])
    fade=np.clip((data[:,2]-ground)/.22,0,1)
    normals=[v.normal.copy() for v in mesh.vertices]
    for vert,normal,lift in zip(mesh.vertices,normals,height[0]*amount*fade,strict=True):
        vert.co+=normal*float(np.clip(lift,-.008,.008))
    mesh.update()


def relief_normals(height, xyz, normal, occupied):
    """Convert height in sculpt units to tangent slopes using the UV islands' metric."""
    xyz=bleed(xyz,occupied,2)
    height=bleed(height,occupied,2)
    dpdt,dpds=np.gradient(xyz,axis=(0,1))
    dhdt,dhds=np.gradient(height)
    dpds-=normal*(dpds*normal).sum(axis=2)[...,None]
    length=np.linalg.norm(dpds,axis=2)
    tangent=dpds/np.maximum(length[...,None],1e-6)
    bitangent=np.cross(normal,tangent)
    step=(dpdt*bitangent).sum(axis=2)
    own=np.power(np.clip(length/.0017,0,1),2)*np.power(np.clip(abs(step)/.0017,0,1),2)
    # Ignore centered differences that span two islands or a padded border.
    own*=np.clip((.052-length)*33,0,1)*np.clip((.052-abs(step))*33,0,1)
    sx=np.clip(dhds/np.maximum(length,.0017),-2.6,2.6)*own
    sy=np.clip((dhdt-sx*(dpdt*tangent).sum(axis=2))/
               (np.where(step<0,-1,1)*np.maximum(abs(step),.0017)),-2.6,2.6)*own
    vector=np.stack((-sx,-sy,np.ones_like(sx)),axis=2)
    return .5+.5*vector/np.linalg.norm(vector,axis=2)[...,None]


def bake_relief(atlas,name,sections,*,tile=1024):
    """Share one color, ORM and tangent normal atlas. Pigment follows the sculpted height."""
    material=atlas.make_material(SCULPT_MATERIAL,0)
    images=[np.ones((tile,tile*len(sections),4),dtype=np.float32) for _ in range(3)]
    for index,(obj,palette,field) in enumerate(sections):
        unwrap(obj)
        mesh=obj.data
        uv=mesh.uv_layers.active.data
        # Rasterize at the same padded texel coordinates the sampler will use.
        for item in uv:
            u,v=item.uv
            item.uv=((3+u*(tile-6))/tile,(3+v*(tile-6))/tile)
        world=obj.matrix_world
        coords=np.array([[*(world@v.co),*(world.to_3x3()@v.normal)] for v in mesh.vertices])
        ao=recess_and_ao(mesh,.095)[:,1]
        maps,occupied=rasterize(mesh,tile,np.column_stack((coords,ao)).astype(np.float32))
        normal=maps[...,3:6]
        normal/=np.maximum(np.linalg.norm(normal,axis=2)[...,None],1e-6)
        height,inlay=sampled_field(field,maps)
        valley=np.clip(-height/palette.groove_depth,0,1)
        edge=np.clip(height/palette.edge_height,0,1)
        inlay=np.clip(inlay,0,1)
        base=np.asarray(palette.base,dtype=np.float32)
        color=base+valley[...,None]*(np.asarray(palette.recess)-base)
        color+=edge[...,None]*(np.asarray(palette.edge)-base)
        color=color+(np.asarray(palette.inlay)-color)*inlay[...,None]
        color*=1-.25*maps[...,6,None]
        rough=np.clip(palette.roughness+.15*valley-.19*edge-.095*inlay,.17,.94)
        metal=np.clip(palette.metalness+.08*edge-.17*valley+
                     (palette.inlay_metalness-palette.metalness)*inlay,0,1)
        orm=np.stack((1-np.minimum(.61,.39*maps[...,6]+.28*valley),rough,metal),axis=2)
        relief=relief_normals(height,maps[...,:3],normal,occupied)
        cols=slice(index*tile,(index+1)*tile)
        for atlas_pixels,source in zip(images,(color,orm,relief),strict=True):
            atlas_pixels[:,cols,:3]=bleed(np.clip(source,0,1).astype(np.float32),occupied,10)
        for item in uv:
            u,v=item.uv
            item.uv=((index+u)/len(sections),v)
        mesh.materials.clear()
        mesh.materials.append(material)
        for face in mesh.polygons:
            face.material_index=0
    nodes=[n for n in material.node_tree.nodes if n.type=="TEX_IMAGE"]
    for node,pixels,label,space in zip(nodes,images,("Cast color","Cast ORM","Relief normal"),
                                       ("sRGB","Non-Color","Non-Color"),strict=True):
        node.image=TextureAtlas.pack_image(f"{name} {label}",pixels,space)
