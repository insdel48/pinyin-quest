# 神兽建模套件

## 构建与检查

在仓库根目录用 Blender 5.2 和 uv 运行。把命令里的 `c1e3` 换成神兽编号。

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P tools/blender-real/build.py -- c1e3
uv run --with pillow python tools/blender-real/check.py c1e3
npx vite --port 5179 --strictPort
uv run --with pillow --with playwright==1.60.0 python tools/blender-real/check.py c1e3 --viewer http://127.0.0.1:5179
```

构建会写入 `public/models/foes/<id>.glb`、`art-work/blend/<id>.blend` 和 `art-work/real/<id>/` 下的摄影棚渲染。概念图放在 `art-work/concepts/<id>.png`，有图就自动生成 `comparison.png`。等待概念图时可以照常构建。用 `--reference 文件路径` 指定已有裁图，用 `--no-render` 快速重导 GLB 和 Blender 源文件。只重做并排图可运行 `uv run --with pillow python tools/blender-real/compare.py <id>`。

网页检查需要 Playwright 1.60.0 的 Chromium。首次安装用 `uv run --with playwright==1.60.0 playwright install chromium`。检查输出每个动作的两个时刻、拆甲前后和小乐同框画面，照片都在 `art-work/real/<id>/`。省略检查命令的编号会检查所有已有规格的神兽。

## 新增一只神兽

每只新增 `beasts/<id>.py` 和 `beasts/<id>.json`。以 `src/data/story.json` 的 `look` 为材质和形体依据，概念图用来核对剪影、比例、位置和配色。四足可参照天禄，单脚鸟可参照毕方。

1. 在 JSON 写下 `sockets`、`armor`、`feet`、`yaw` 和 `distance`。挂点格式为 `"Core": ["Chest", [x, y, z]]`。`armor` 从第一块到最后一块依次写父骨，普通 3 块，章末大神兽 5 块，狻猊沿用 5 块。按需要设 `lift` 指定动作中抬起的脚，`airborne` 指定离地时间段，`frames` 调整截图时刻。游动体可用空的 `feet`。可加 `height`、`length` 和 `attack` 收严本只的验收规格。
2. 在 `skeleton(root)` 用 `guardian_rig` 接骨。躯干及附肢骨用 `(名称, 起点, 终点, 父骨)` 表示。四足用四条腿链，鸟可用一条腿链和左右翼链，龟可用四条外展腿链及背甲骨，龙蛇用 `joint_chain` 按连续控制点定义脊柱和尾部。腿链是三个骨名和四个关节点，按髋、膝、踝、脚尖排序。坐标以米计，朝 −X，Z 朝上，足底在 Z=0。
3. 在 `sculpt(rig)` 雕刻完整身体，再覆盖 `armor(rig, atlas, 编号, 父骨, ...)`。单块甲可以用预置边框、自定义轮廓、浮雕和裂纹。石、玉、陶、砂岩和青铜可用 `guardian_palette` 选材。用 `bake_sculpt` 把几何凹处、刻纹、磨损烘成底色、法线和 AO。返回 `(atlas, 独立烘焙网格列表, 烘焙函数)`，其余网格共用材质图集。双眼使用同一 `glow`，`HAZE` 提供骨名、雾的起点、转折点、终点和宽度，构建时自动镜像。按米设置 `STUDIO_SIZE` 作为灯光尺度，用 `CAMERAS` 写机位。每个机位是（名称、看向的位置、水平角、仰角、取景宽度），角度为弧度。给并排图保留一个叫 `concept` 的机位。
4. 在 `animate(rig)` 使用 `animate_clips`。每个关键帧是 `(骨姿态字典, 腿链首骨名到踝位偏移的字典)`。骨姿态用 `rotation(轴, 角度, 位移)`，同一动作内每帧使用同一组关节和旋转轴。脚偏移默认为零，套件按 20 帧每秒解算踝位并锁定支撑脚方向。移动支撑重心时平移 `Master`，身体俯仰写在下一级。Idle 3 秒首尾相同，Roar 1.6 秒，Attack 1 秒，Hit 0.5 秒，Defeat 1.8 秒并在最后至少 0.2 秒保持伏地姿势。

对着概念图检查头尾、武器或翼的位置和材质，逐张检查抬脚、扑击与伏地，以及拆甲截图里身体的完整性。确认游戏同框头尾全在画面内，普通神兽高 1.8–2.6 米，GLB 最多 60,000 三角面和 3,000,000 字节。后续并行建模只提交各自的 `beasts/<id>.*` 和 `public/models/foes/<id>.glb`。`art-work/` 中的图、参考和 Blender 源文件留在本地。

## 雕刻常用件

`form.py` 的部件返回网格，由神兽模块合并、蒙皮或挂骨。路径节点使用 `(坐标, 厚度半径, 展宽半径)`，`normal` 指向羽片或发绺的正面。

| 工具 | 用法 |
| --- | --- |
| `fluted_ribbon` | 沿路径扫出一片有中脊和凹沟的薄羽，用于覆羽、鳞片和眉骨。 |
| `curl_tip` 和 `lock_bundle` | 给路径尾端指定卷曲方向、半径和角度，再给每束指定各条发绺的材质。天禄用在鬃毛和尾簇，毕方用在冠羽和尾羽。 |
| `feather_row` | 传入等长的羽根和羽尖坐标序列，为每片指定材质。一层一层排翼，分别调整羽片宽度、拱度和弯曲。 |
| `spiral_relief` | 在两条面内轴指定的平面中雕出一个涡卷。可用两条深浅不同的涡卷刻出翼根的凹槽和翻边。 |
| `jointed_limb` 和 `cloven_hoof` | 用关节点和每段的截面塑出关节及肌腱。截面为 `(段号, 段内比例, 横向半径, 纵向半径)`。分趾蹄可单独设宽、长、高，合并后挂到脚骨。 |
| `feline_skull` | 用原点、三轴尺寸和材质生成圆颅、短口鼻、颧骨和眼眶的基础体块。用 `cast_union` 融合，再各自雕眼、耳和下颌。 |

`armor` 的 `pattern` 可直接传入多条归一化浮雕路径，`depth_scale` 控制浮雕及板边的厚度。需要额外的材质细节时，在 `guardian_palette` 传入 `customize(name, base, orm, normal)` 对指定图集色块烘焙。毕方的彩陶羽片用它把黑釉、红色火纹、粗糙度与法线放在同一套贴图里。天禄的豹纹用 `bake_sculpt` 在模型表面烘焙。比较剪影时把并排图缩小，检查头、肩、翼尖、尾端和脚底的相对位置。
