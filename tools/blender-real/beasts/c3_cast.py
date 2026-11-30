"""Chapter-three finish. Pigment and gloss follow the carved height and casting cavities."""
import numpy as np

from bake import bleed, normal_from_height, rasterize, recess_and_ao
from bronze import line_distance, unwrap
from common import TextureAtlas

# Ground metal, rubbed ridges, oxidized cuts, roughness, metallic response.
DARK_BRONZE = ((.215,.235,.216),(.433,.381,.287),(.087,.139,.117),.64,.55)
GREEN_BRONZE = ((.231,.333,.278),(.566,.464,.311),(.063,.160,.124),.60,.58)
JADE_BRONZE = ((.236,.366,.313),(.511,.478,.328),(.054,.151,.112),.57,.54)


def groove_lip(distance, cut, edge, spread):
    return np.exp(-np.square(distance/cut)),np.exp(-np.square((distance-edge)/spread))


def bake_cast(atlas, label, pieces, *, tile=512):
    """Pack position-driven engravings and geometric recesses without mottling."""
    material=atlas.make_material("Sculpt with baked recesses",0)
    textures=[np.ones(((len(pieces)+1)//2*tile,2*tile,4),dtype=np.float32)
              for _ in range(3)]
    height,width=textures[0].shape[:2]
    for index,(obj,finish,design) in enumerate(pieces):
        unwrap(obj)
        mesh=obj.data
        pos=[tuple(obj.matrix_world@v.co) for v in mesh.vertices]
        norm=[tuple(obj.matrix_world.to_3x3()@v.normal) for v in mesh.vertices]
        maps,mask=rasterize(mesh,tile,np.column_stack((pos,norm,recess_and_ao(mesh,.11))).astype(np.float32))
        x,y,z,nx,ny,nz,curve,ao=maps.transpose(2,0,1)
        cut,rim = design(x,y,z,nx,ny,nz) if design else (np.zeros_like(z),np.zeros_like(z))
        cut=np.clip(cut,0,1)
        rim=np.clip(rim,0,1)
        # Signed bend of the real casting and the etched profile are the only colour inputs.
        recess=np.clip(np.maximum(0,curve-.009)*4.7+ao*.68+cut*.71,0,.92)
        wear=np.clip(np.maximum(0,-curve-.016)*3.7+rim*.57,0,.76)*(1-recess*.8)
        ground,bright,stain=map(np.asarray,finish[:3])
        rough,metal=finish[3:]
        rgb=ground+wear[...,None]*(bright-ground)+recess[...,None]*(stain-ground)
        orm=np.stack((1-.59*ao-.27*cut,
                      rough+.18*recess-.23*wear,metal-.22*recess+.12*wear),axis=-1)
        etched=bleed((rim*.145-cut*.24)[...,None].astype(np.float32),mask,8)[:,:,0]
        normal=normal_from_height(etched,3.6)
        left,bottom=index%2*tile,index//2*tile
        for image,layer in zip(textures,(rgb,orm,normal)):
            image[bottom:bottom+tile,left:left+tile,:3]=bleed(np.clip(layer,0,1).astype(np.float32),mask,9)
        for loop in mesh.uv_layers.active.data:
            u,v=loop.uv
            loop.uv=((left+3+(tile-6)*u)/width,(bottom+3+(tile-6)*v)/height)
        mesh.materials.clear()
        mesh.materials.append(material)
        for polygon in mesh.polygons:
            polygon.material_index=0
    nodes=[n for n in material.node_tree.nodes if n.type=="TEX_IMAGE"]
    for node, image, name, space in zip(nodes,textures,("Cavity patina","Edge polish ORM","Engraved normal"),
                                      ("sRGB","Non-Color","Non-Color"),strict=True):
        node.image=TextureAtlas.pack_image(f"{label} {name}",image,space)


CLOUD=[(.09,.32),(.23,.43),(.37,.40),(.46,.49),(.43,.64),(.52,.77),
       (.70,.77),(.84,.64),(.83,.49),(.69,.44),(.60,.54),(.65,.63),(.73,.61)]
CLOUD_BASE=[(.10,.23),(.26,.31),(.43,.28),(.61,.21),(.82,.25),(.92,.38)]


def cloud_incisions(x,y,z,nx,ny,nz, *, pitch=.31):
    """Repeated paired thunder-cloud rolls impressed along the body in model space."""
    row=(z+.07*np.sin(4*x)+.09*np.abs(y))/(pitch*.77)
    v=row%1
    u=((x+.24*np.abs(y))/pitch+.50*(np.floor(row)%2))%1
    distance=np.minimum(line_distance(u,v,CLOUD),line_distance(u,v,CLOUD_BASE))
    groove,lip=groove_lip(distance,.043,.072,.027)
    side=np.clip((abs(ny)-.19)*2.9,0,1)
    foot=np.clip((z-.13)*4.0,0,1)
    return groove*side*foot,lip*side*foot


def scale_incisions(x,y,z,nx,ny,nz, *, pitch=.13, depth=1):
    """Alternating overlapping rows with a polished lower edge."""
    row=(z+.029*np.sin(7*x)+.043*np.abs(y))/(pitch*.76)
    band=np.floor(row)
    u=((x+.43*np.abs(y))/pitch+.5*(band%2))%1
    arc=.18+.52*abs(2*u-1)**1.8
    distance=np.abs(row-band-arc)
    groove,lip=groove_lip(distance,.076,.132,.064)
    return groove*depth,lip*depth
