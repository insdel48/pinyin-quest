"""Check exported game contracts, and optionally capture Blender's exports in the game viewer."""
import argparse
from io import BytesIO
import json
import math
import struct
from urllib.parse import urlencode

from PIL import Image

from specs import DIRECTORY, ROOT, STORY, guardian_spec

HERO = dict(
        model="models/hero.glb", root="Hero", triangles=72000, byte_limit=8_000_000, yaw=-55, distance=3.12,
        attachments={"Muzzle":"hand_l", "Bracer":"hand_l"},
        action_frames={
            "Idle": (3, .50, 2.30), "Cast": (.7, .15, .35), "Hit": (.6, .15, .35),
            "Victory": (1.5, .35, 1.15), "Charge": (1, .15, .70),
        },
)


def spec_for(name):
    return HERO if name == "hero" else guardian_spec(name)


def inspect(spec):
    path = ROOT / "public" / spec["model"]
    data = path.read_bytes()
    magic, version, length, json_bytes, chunk = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, length, chunk) == (b"glTF", 2, len(data), b"JSON")
    assert length <= spec["byte_limit"], f"{length} bytes exceeds {spec['byte_limit']:,}"
    doc = json.loads(data[20:20+json_bytes])
    bin_start = 28 + json_bytes
    nodes, accessors = doc["nodes"], doc["accessors"]
    by_name = {n["name"]: n for n in nodes}
    scene = doc["scenes"][doc["scene"]]
    assert [nodes[i]["name"] for i in scene["nodes"]] == [spec["root"]]
    roots = [nodes[i] for i in scene["nodes"]]
    assert roots[0].get("translation", [0,0,0]) == [0,0,0]
    assert any("mesh" in node and "skin" in node for node in nodes), "Expected a skeletal mesh"
    parents = {nodes[i]["name"]: node["name"] for node in nodes for i in node.get("children", ())}
    joint_indices = set().union(*(skin["joints"] for skin in doc["skins"]))
    joint_names = {nodes[i]["name"] for i in joint_indices}
    for child, parent in spec["attachments"].items():
        assert parents.get(child) == parent and parent in joint_names, (child, parents.get(child))
        is_mesh = child.startswith("Armor") or child == "Bracer"
        assert ("mesh" in by_name[child]) == is_mesh, child
    materials={m["name"]:m for m in doc["materials"]}
    if spec["root"] == "Hero":
        # The game dyes every material named jacket*; the hood strip comes with the head scan.
        assert {"jacket", "jacket hood"} <= materials.keys()
        # Blender +90° around Z is glTF +90° around Y. q and -q are equivalent.
        x, y, z, w = roots[0]["rotation"]
        assert abs(x)+abs(z) < 1e-6 and abs(abs((y+w)*math.sqrt(.5))-1) < 1e-6
        expected = {"spine_01", "spine_03", "head"}
        expected |= {f"{part}_{side}" for part in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot")
                     for side in ("l", "r")}
        assert expected <= joint_names, expected-joint_names
        bracer = doc["meshes"][by_name["Bracer"]["mesh"]]
        assert all(doc["materials"][p["material"]]["name"] == "glow" for p in bracer["primitives"])
    else:
        assert materials["Violet haze"].get("alphaMode") == "BLEND"
        assert {"Armor"+str(i) for i in range(1, len(spec["armor"])+1)} == {
            name for name in by_name if name.startswith("Armor")}
        for name in spec["attachments"]:
            if name.startswith("Armor"):
                assert "skin" not in by_name[name], name
        assert any("recessed patina" in name or "baked recesses" in name for name in materials)
        assert roots[0].get("rotation", [0,0,0,1]) == [0,0,0,1]
    glow = [m for m in doc["materials"] if m.get("name") == "glow"]
    assert len(glow) == 1 and "emissiveTexture" in glow[0]
    for material in doc["materials"]:
        assert "baseColorTexture" in material["pbrMetallicRoughness"]
        if material.get("alphaMode", "OPAQUE") == "OPAQUE":
            assert "metallicRoughnessTexture" in material["pbrMetallicRoughness"]
            assert "normalTexture" in material
            assert "occlusionTexture" in material
    primitives = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    assert all("KHR_draco_mesh_compression" in p.get("extensions", {}) for p in primitives)
    tris = sum(accessors[p["indices"]]["count"]//3 for p in primitives)
    assert tris <= spec["triangles"], f"{tris} triangles exceeds {spec['triangles']}"
    images = doc["images"]
    assert 0 < len(images) <= 10
    sizes = []
    for image in images:
        assert image["mimeType"]=="image/webp"
        view = doc["bufferViews"][image["bufferView"]]
        start = bin_start + view.get("byteOffset",0)
        with Image.open(BytesIO(data[start:start+view["byteLength"]])) as tex:
            assert max(tex.size) <= 2048
            sizes.append(tex.size)
    animations = {a["name"]:a for a in doc["animations"]}
    assert animations.keys() == spec["action_frames"].keys(), animations.keys()
    for name, (duration, _, _) in spec["action_frames"].items():
        anim = animations[name]
        times = [accessors[s["input"]] for s in anim["samplers"]]
        assert abs(min(t["min"][0] for t in times)) < 1e-5
        assert abs(max(t["max"][0] for t in times) - duration) < 1e-5, name
        if name in ("Idle","Charge"):
            for sampler in anim["samplers"]:
                out = accessors[sampler["output"]]
                view = doc["bufferViews"][out["bufferView"]]
                components = {"VEC3":3,"VEC4":4}[out["type"]]
                fmt = "<" + "f"*components
                start = bin_start + view.get("byteOffset",0) + out.get("byteOffset",0)
                end = start+4*components*(out["count"]-1)
                first, last = struct.unpack_from(fmt,data,start), struct.unpack_from(fmt,data,end)
                if spec["root"] == "Hero":
                    assert first == last, (name, first, last)
                else:
                    assert max(abs(a-b) for a,b in zip(first,last)) < 1e-4, (name, first, last)
    print(f"{path.name}: {tris:,} tris, {length:,} bytes, {len(images)} images {sizes}")
    print("  " + ", ".join(animations))


def instrument_viewer(route):
    response = route.fetch(timeout=6500, max_retries=1)
    body = response.text()
    marker = "window.__ready = true;"
    assert marker in body, "Viewer no longer has a readiness marker"
    body = body.replace(marker, "window.__assetCheck = {THREE, root, mixer, gltf, camera, ground}; " + marker)
    route.fulfill(response=response, body=body)


def check_hero_poses(page):
    data = page.evaluate("""() => {
        const {THREE, root, mixer, gltf} = window.__assetCheck;
        const nodes = new Map();
        root.traverse(node => {
            nodes.set(node.name, node);
            if (node.userData.name) nodes.set(node.userData.name, node);
        });
        const pos = name => nodes.get(name).getWorldPosition(new THREE.Vector3()).toArray();
        const yaw = root.rotation.y;
        root.rotation.y = 0;
        root.updateMatrixWorld(true);
        root.traverse(o => { if (o.isSkinnedMesh) o.skeleton.update(); });
        const box = new THREE.Box3().setFromObject(root, true);
        const length = box.max.x-box.min.x;
        const height = box.max.y-box.min.y;
        const ground = box.min.y;
        const feet = ["foot_l","foot_r"];
        const stand = feet.map(pos);
        const moveName = "Cast";
        const weapon = "Muzzle";
        const peakTime = .35;
        const swing = [];
        const supportDrift = {};
        for (const clip of gltf.animations) {
            const action = mixer.clipAction(clip).reset();
            action.setLoop(THREE.LoopOnce,1);
            action.clampWhenFinished = true;
            action.play();
            function sample(t) {
                mixer.setTime(t);
                root.updateMatrixWorld(true);
            }
            sample(peakTime);
            const peak = pos(weapon)[0];
            let drift = 0;
            for (let i=0;i<=40;i++) {
                sample(clip.duration*i/40);
                if (clip.name === moveName) swing.push(pos(weapon)[0]);
                drift = Math.max(drift, ...feet.map((name,j) =>
                    Math.hypot(...pos(name).map((coord,k) => coord-stand[j][k]))));
            }
            supportDrift[clip.name] = drift;
            action.stop();
            if (clip.name === moveName) swing.push(peak);
        }
        const peak = swing.pop();
        root.rotation.y = yaw;
        return {height, length, ground, supportDrift, peak, start:swing[0], maxSwing:Math.max(...swing)};
    }""")
    assert abs(data["height"]-1.22) <= .005, data
    assert abs(data["ground"]) < .005, data
    assert max(data["supportDrift"].values()) < .005, data
    assert data["peak"] > .30 and data["peak"]-data["start"] > .18, data
    assert data["maxSwing"]-data["peak"] < .028, data
    print(f"hero rest bounds, stance drift and attack peak · {data}")


def viewer_url(server, params):
    base = server.rstrip("/")
    if not base.endswith("/pinyin-quest"):
        base += "/pinyin-quest"
    return f"{base}/viewer.html?{urlencode(params)}"


def capture_red_jacket(page, result):
    page.evaluate("""() => {
        const {root} = window.__assetCheck;
        root.rotation.y = -Math.PI * .42;
        const jackets = new Set();
        root.traverse(object => {
            if (!object.isMesh) return;
            for (const material of [object.material].flat()) {
                if (material.name.startsWith("jacket")) jackets.add(material);
            }
        });
        if (jackets.size !== 2) throw new Error("Viewer expected the jacket and jacket hood materials");
        for (const material of jackets) material.color.setHex(0x8e2a22);
        document.getElementById("info").style.display = "none";
    }""")
    page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    page.screenshot(path=result)


def capture_hero_scale(page, server, result):
    params={"m":HERO["model"],"yaw":-60,"bg":"bg/c1.jpg","dist":5.4}
    proxy="**/viewer.html?html-proxy*"
    page.route(proxy,instrument_viewer)
    page.goto(viewer_url(server, params))
    page.wait_for_function("window.__ready === true",timeout=15000)
    pixels=page.evaluate("""() => {
        const {THREE, root, camera, ground}=window.__assetCheck;
        ground.material=new THREE.ShadowMaterial({opacity:.22});
        document.getElementById("info").style.display="none";
        root.updateMatrixWorld(true);
        root.traverse(o => { if(o.isSkinnedMesh) o.skeleton.update(); });
        const box=new THREE.Box3().setFromObject(root,true);
        const points=[new THREE.Vector3(),new THREE.Vector3()];
        function projectedHeight(){
            const bounds=[-Infinity,Infinity];
            root.traverse(mesh => {
                if(!mesh.isMesh || !mesh.visible) return;
                const pos=mesh.geometry.attributes.position;
                for(let i=0; i<pos.count; i++){
                    mesh.getVertexPosition(i,points[0]);
                    points[1].copy(points[0]).applyMatrix4(mesh.matrixWorld).project(camera);
                    bounds[0]=Math.max(bounds[0],points[1].y);
                    bounds[1]=Math.min(bounds[1],points[1].y);
                }
            });
            return (bounds[0]-bounds[1])*.5*innerHeight;
        }
        let distance=5.4;
        for(let i=0;i<3;i++){
            camera.position.set(0,1.12,distance);
            camera.lookAt(0,.92,0);
            camera.updateMatrixWorld(true);
            distance*=projectedHeight()/300;
        }
        return projectedHeight();
    }""")
    assert abs(pixels-300)<3,pixels
    print(f"Hero scene height: {pixels:.2f} px, 30 degrees off front")
    page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    page.screenshot(path=result)
    page.unroute(proxy,instrument_viewer)


def check_guardian_poses(page, name, spec):
    data = page.evaluate("""spec => {
        const {THREE, root, mixer, gltf} = window.__assetCheck;
        const nodes = new Map();
        root.traverse(node => nodes.set(node.userData.name || node.name, node));
        const get = name => nodes.get(name).getWorldPosition(new THREE.Vector3());
        const boxOf = () => {
            root.traverse(o => { if (o.isSkinnedMesh) o.skeleton.update(); });
            return new THREE.Box3().setFromObject(root, true);
        };
        const yaw = root.rotation.y;
        root.rotation.y = 0;
        root.updateMatrixWorld(true);
        const box = boxOf();
        const stand = spec.feet.map(get);
        const restMouth = get("Mouth");
        const facesLeft = restMouth.x < get("Core").x;
        const posed = {};
        for (const clip of gltf.animations) {
            const action = mixer.clipAction(clip).reset();
            action.setLoop(THREE.LoopOnce,1);
            action.clampWhenFinished = true;
            action.play();
            // Set action time directly so that visiting the final frame never wraps to rest.
            const sample = t => {
                action.time = t;
                mixer.update(0);
                root.updateMatrixWorld(true);
            };
            let drift = 0, contactDrift = 0, minimum = 0, attack = 0;
            const startSwing = spec.attack ? get(spec.attack.bone).getComponent(spec.attack.axis) : 0;
            for (let i=0; i<=80; i++) {
                const time = clip.duration*i/80;
                sample(time);
                const lifted = spec.lift?.[clip.name] || [];
                for (const [j,foot] of spec.feet.entries()) {
                    const point = get(foot);
                    minimum = Math.min(minimum, point.y - stand[j].y);
                    if (!lifted.includes(foot)) drift = Math.max(drift, point.distanceTo(stand[j]));
                    const flight = spec.airborne?.[clip.name];
                    if (flight && (time < flight[0] || time > flight[1]) && point.y < stand[j].y + .012)
                        contactDrift = Math.max(contactDrift, point.distanceTo(stand[j]));
                }
                if (clip.name === "Attack" && spec.attack)
                    attack = Math.max(attack, spec.attack.direction *
                        (get(spec.attack.bone).getComponent(spec.attack.axis)-startSwing));
            }
            const end = get("Mouth").y;
            let settle = 0;
            if (clip.name === "Defeat") {
                const joints = [...nodes.values()].filter(o=>o.isBone);
                const held = joints.map(o=>o.matrixWorld.elements.slice());
                sample(clip.duration-.2);
                settle = Math.max(...joints.flatMap((node,j) =>
                    node.matrixWorld.elements.map((value,k) => Math.abs(value-held[j][k]))));
            }
            posed[clip.name] = {drift, contactDrift, minimum, attack, end, settle};
            action.stop();
            root.updateMatrixWorld(true);
        }
        root.rotation.y = yaw;
        root.updateMatrixWorld(true);
        return {height:box.max.y-box.min.y,length:box.max.x-box.min.x,ground:box.min.y,
                facesLeft, restMouth:restMouth.y, clips:posed};
    }""", spec)
    minimum, maximum = (2.60, math.inf) if spec["boss"] else (1.8, 2.6)
    authored_min, authored_max = spec.get("height", (minimum, maximum))
    assert max(minimum, authored_min) <= data["height"] <= min(maximum, authored_max), data
    if "length" in spec:
        assert spec["length"][0] <= data["length"] <= spec["length"][1], data
    assert abs(data["ground"]) <= .012 and data["facesLeft"], data
    for clip, values in data["clips"].items():
        assert values["drift"] < .006 and values["contactDrift"] < .016, (name,clip,values)
        assert values["minimum"] >= -.012 or not spec["feet"], (name,clip,values)
    if spec.get("attack"):
        assert data["clips"]["Attack"]["attack"] > spec["attack"]["min"], data
    defeat = data["clips"]["Defeat"]
    assert data["restMouth"] - defeat["end"] >= spec.get("defeat_head", .15), data
    assert defeat["settle"] < .002, defeat
    print(f"{name}: {data['height']:.3f} m high, {data['ground']:.4f} m rest base; "
          f"stance drift {max(v.get('drift', 0) for v in data['clips'].values())*1000:.2f} mm")


def capture_battle(page, server, name, result, spec):
    # Exercise the actual game's model loader, camera, actor and armor removal.
    url = viewer_url(server, {"battle-check": name})
    # Use a clean document so the viewer's separate WebGL loop does not contend with World.
    page.route(url, lambda route: route.fulfill(
        content_type="text/html",
        body="<!doctype html><html><body style='margin:0'><canvas></canvas></body></html>",
    ), times=1)
    page.goto(url)
    page.evaluate("""async ({asset, chapter}) => {
        const {World} = await import("./src/game/world3d.ts");
        window.__battle = new World(document.querySelector("canvas"));
        window.__battle.setScene(chapter);
        window.__battle.setMonster(asset);
    }""", {"asset": name, "chapter": spec["chapter"]})
    page.wait_for_function("""() => {
        const world = window.__battle;
        return world.foe && world.heroActor && world.bg.material.map?.image?.complete;
    }""", timeout=30000)
    page.evaluate("""() => {
        const world = window.__battle;
        // Complete the entry and draw a fixed sample using the game's own tick.
        world.gt = 1;
        world.frame(world.last+16);
        world.clearDrops();
        world.foe.actor.loop("Idle",0);
        world.frame(world.last+16);
        if (Math.abs(world.foe.root.position.x-world.foeXTarget) > .001)
            throw new Error("Battle capture did not reach the normal position");
    }""")
    bounds = page.evaluate("""() => {
        const {foe, hero, camera} = window.__battle;
        const points = {};
        for (const [name, root] of [["hero", hero], ["foe", foe.root]]) {
            const bounds = [Infinity,Infinity,-Infinity,-Infinity];
            camera.updateMatrixWorld(true);
            root.updateMatrixWorld(true);
            root.traverse(mesh => {
                if (!mesh.isMesh || !mesh.visible) return;
                if (mesh.isSkinnedMesh) mesh.skeleton.update();
                const vector = mesh.position.clone();
                for (let i=0; i<mesh.geometry.attributes.position.count; i++){
                    mesh.getVertexPosition(i,vector).applyMatrix4(mesh.matrixWorld).project(camera);
                    bounds[0]=Math.min(bounds[0],vector.x);
                    bounds[1]=Math.min(bounds[1],vector.y);
                    bounds[2]=Math.max(bounds[2],vector.x);
                    bounds[3]=Math.max(bounds[3],vector.y);
                }
            });
            points[name] = bounds;
        }
        return points;
    }""")
    assert all(-.99 < v < .99 for box in bounds.values() for v in box), bounds
    page.locator("canvas").screenshot(path=result)
    detached = page.evaluate("""count => {
        const world = window.__battle;
        const foe = world.foe;
        const steps = [];
        for (let i=1; i<=count; i++) {
            world.setDamage(i/count);
            steps.push(foe.armor.filter(plate=>!foe.root.getObjectById(plate.id)).length);
        }
        return {steps, glow:foe.glow.length};
    }""", len(spec["armor"]))
    assert detached["steps"] == list(range(1, len(spec["armor"])+1)), detached
    assert detached["glow"] == 1, detached
    page.evaluate("asset => window.__battle.showcase(asset)", name)
    page.wait_for_function("window.__battle.foe?.glow[0]?.emissive.getHex() === 0xffc15a",
                           timeout=4000)
    print(f"{name}: full battle framing, gold purification and {len(detached['steps'])} detachable plates")


def after_draw(page):
    page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")


def capture(names, server):
    from playwright.sync_api import sync_playwright

    results = ROOT/"art-work"/"real"
    proxy = "**/viewer.html?html-proxy*"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        try:
            page = browser.new_page(service_workers="block",viewport={"width":1280,"height":800},
                                    device_scale_factor=1,reduced_motion="reduce")
            errors = []
            page.on("pageerror",lambda error: errors.append(str(error)))
            for name in names:
                spec = spec_for(name)
                hero = name == "hero"
                directory = results if hero else results/name
                directory.mkdir(parents=True, exist_ok=True)
                page.route(proxy, instrument_viewer)
                params = {"m":spec["model"],"yaw":spec["yaw"],"dist":spec["distance"],"t":0}
                page.goto(viewer_url(server, params))
                try:
                    page.wait_for_function("window.__ready === true",timeout=15000)
                except Exception as error:
                    raise RuntimeError(f"Viewer failed: {page.url}, {errors}") from error
                info = page.locator("#info").inner_text()
                assert all(a+"(" in info for a in spec["action_frames"]), info
                prefix = "hero-web-" if hero else ""
                page.screenshot(path=directory/f"{prefix}rest.png")
                if hero:
                    check_hero_poses(page)
                else:
                    check_guardian_poses(page, name, spec)
                    page.evaluate("""count => {
                        const {root} = window.__assetCheck;
                        window.__plates = Array.from({length:count}, (_,i) => root.getObjectByName("Armor"+(i+1)));
                        window.__plates.forEach(plate => plate.visible = false);
                    }""", len(spec["armor"]))
                    after_draw(page)
                    page.screenshot(path=directory/"armor-hidden.png")
                    page.evaluate("window.__plates.forEach(plate => plate.visible = true)")
                for action, (_, first, second) in spec["action_frames"].items():
                    for seconds in (first,second):
                        page.evaluate("""([name, seconds]) => {
                            const {THREE, mixer, gltf} = window.__assetCheck;
                            mixer.stopAllAction();
                            const action = mixer.clipAction(THREE.AnimationClip.findByName(gltf.animations,name));
                            action.setLoop(THREE.LoopOnce,1);
                            action.clampWhenFinished = true;
                            action.play();
                            action.time = seconds;
                            mixer.update(0);
                        }""", [action, seconds])
                        after_draw(page)
                        page.screenshot(path=directory/f"{prefix}{action}-{seconds:.2f}s.png")
                if hero:
                    page.evaluate("window.__assetCheck.mixer.stopAllAction()")
                    capture_red_jacket(page, results/"hero-web-red-jacket.png")
                page.unroute(proxy, instrument_viewer)
                print(f"{name} viewer · {info.replace(chr(10), ' · ')}")
                if hero:
                    capture_hero_scale(page,server,results/"hero-third-game-scale.png")
                else:
                    capture_battle(page,server,name,directory/"game-scale.png",spec)
                assert not errors, errors
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", nargs="*", metavar="ASSET", help="hero or a guardian id (default: all authored guardians)")
    parser.add_argument("--viewer", metavar="SERVER")
    args = parser.parse_args()
    assets = args.assets or sorted(path.stem for path in DIRECTORY.glob("*.json"))
    for asset in assets:
        if asset != "hero" and (asset not in STORY or not (DIRECTORY/f"{asset}.json").is_file()):
            parser.error(f"No guardian spec for {asset}")
        inspect(spec_for(asset))
    if args.viewer:
        capture(assets, args.viewer)


if __name__ == "__main__":
    main()
