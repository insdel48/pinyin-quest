# 拼音闯关

给一年级小朋友玩的拼音闯关游戏（网页版，按安卓平板 16:10 横屏设计）。写实 3D 东方神话画风：冒险故事《山海寻字记》里，孩子把句子里的重点字用声母、韵母卡片拼起来、划出声调，拼对的字化成金光，打碎失控神兽身上的护甲、把它净化；另有随机路线的闯关模式。主角用 Tripo 由概念图生成两份 3D：全身一份、头肩特写一份（脸更精细），在 Blender 里把特写的头换到全身上，再绑骨骼、做动作；神兽由 Codex 在 Blender 里建模（流程脚本在 tools/blender-real/，主角原始模型放 art-work/tripo/（全身 xiaole-raw.glb、头肩 xiaole-head-raw.glb），模型检查页 viewer.html），背景由 Codex 绘制。

在线玩：https://insdel48.github.io/pinyin-quest/ ——用平板上的 Chrome 打开，菜单里选“添加到主屏幕”，以后从桌面图标打开就是全屏、断网也能玩。

## 开发

```bash
npm install
npm run dev      # 本机预览
npm test         # 逻辑和题库检查
npm run build
```

## 改题库和读音

1. 改 `tools/content.py` 里的字、词、成语（拼音不对就在 `OVERRIDE` 里改），运行 `tools/.venv/bin/python tools/content.py` 生成 `src/data/items.json`。
2. 运行 `tools/.venv/bin/python tools/audio_jobs.py` 列出要生成的读音。
3. 用本机 Qwen3-TTS 生成并自动核对：`~/.local/share/uv/tools/mlx-audio/bin/python tools/tts_batch.py`。读不准的会列在 `tools/.cache/failed.json`，这些题游戏里不出。

`tools/.venv` 需要 `pypinyin`（`uv venv tools/.venv && uv pip install --python tools/.venv/bin/python pypinyin`）。
