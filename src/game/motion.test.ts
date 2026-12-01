// 守住“全项目一套动效语言”：曲线和时长只能来自 motion.ts（CSS 里是 var(--ease-*) / var(--dur-*)）。
// 3D 场景里的出招、净化等编排（world3d.ts 的 anim(毫秒, …)）是物理节奏，不在此列；它们的淡入淡出照样用 DUR。
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { DUR, EASE } from "./motion";

const css = readFileSync(new URL("../styles.css", import.meta.url), "utf8");

const files = import.meta.glob<string>(["./*.ts", "!./*.test.ts", "!./motion.ts"], { query: "?raw", import: "default", eager: true });
const scripts = Object.entries(files).map(([f, src]) => ({ f: f.slice(2), src }));

// 去掉注释，免得注释里的字被当成代码
const code = (src: string) => src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`])\/\/.*$/gm, "$1");

/** 样式表里不合规的动效写法 */
function cssProblems(text: string): string[] {
  const bad: string[] = [];
  const src = code(text);
  for (const m of src.matchAll(/(transition|animation)(-[a-z-]+)?\s*:\s*([^;}]+)/g)) {
    const [decl, kind, sub = "", raw] = m;
    if (/var\(--(ease|dur)-[a-z-]+\s*,/.test(raw)) bad.push(`${decl}  ← 动效变量不要写备用值，名字写错时会悄悄用上备用值`);
    const value = raw.replace(/var\([^)]*\)/g, "");
    if (/cubic-bezier\(|steps\(|\bease(-in|-out|-in-out)?\b/.test(value)) bad.push(`${decl}  ← 曲线改用 var(--ease-out / in / move / pop)`);
    if (sub === "" && raw.trim() !== "none") {
      // 简写里每一段都要写明曲线（不写就是浏览器默认的 ease）；动画可以用 linear 做匀速循环
      for (const part of raw.split(/,(?![^(]*\))/)) if (!/var\(--ease-/.test(part) && !(kind === "animation" && /\blinear\b/.test(part))) bad.push(`${decl}  ← “${part.trim()}”没写曲线，加上 var(--ease-*)`);
    }
    if (kind === "transition" && (sub === "" || sub === "-duration" || sub === "-delay") && /(^|[\s,])\d*\.?\d+m?s\b/.test(value)) bad.push(`${decl}  ← 时长改用 var(--dur-press / quick / base / page)`);
  }
  // 关键帧只动透明度、位移缩放旋转和描线：阴影、滤镜、颜色、尺寸每帧都要重画，平板上会掉帧
  for (const m of src.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}/g)) {
    for (const p of m[2].matchAll(/([a-z-]+)\s*:/g)) if (!["opacity", "transform", "translate", "scale", "rotate", "stroke-dashoffset", "offset"].includes(p[1])) bad.push(`@keyframes ${m[1]} 里的 ${p[1]}  ← 只动 opacity / transform；要发光就在伪元素上放好阴影，只动它的透明度`);
  }
  // 变量名要完整对上（--ease-out-typo 这种浏览器会整条丢掉）
  for (const m of src.matchAll(/var\(--(ease|dur)-([a-z0-9-]+)\s*[,)]/g)) if (!(m[2] in (m[1] === "ease" ? EASE : DUR))) bad.push(`${m[0]}  ← motion.ts 里没有这个名字`);
  return bad;
}

/** 脚本里不合规的动效写法 */
function scriptProblems(f: string, src: string): string[] {
  const bad: string[] = [];
  const c = code(src);
  const at = (i: number) => `${f}:${c.slice(0, i).split("\n").length}`;
  const arg = String.raw`(?:\[[^\]]*\]|[^,()\[\]]+)`; // 一个参数：关键帧数组或一个变量名
  for (const m of c.matchAll(/cubic-bezier|["'`]ease(-in|-out|-in-out)?["'`\s]|ease-in-out/g)) bad.push(`${at(m.index!)} 曲线改用 EASE.*`);
  for (const m of c.matchAll(/\.style\.(transition|animation|transitionDuration|animationDuration)\s*=/g)) bad.push(`${at(m.index!)} 过渡改用 motion.ts 的 play / enter / setShown`);
  for (const m of c.matchAll(/void\s+[\w.?!()]+\.offset(Width|Height)/g)) bad.push(`${at(m.index!)} 不要用强制重排来重播动画，改用 motion.ts 的 bump / shake / pop`);
  // el.animate(帧, 数字) 和 play(el, 帧, 数字)：时长直接写成数字
  for (const m of c.matchAll(new RegExp(String.raw`\.animate\(\s*${arg}\s*,\s*\d`, "g"))) bad.push(`${at(m.index!)} animate 的时长写成选项并用 DUR.*`);
  for (const m of c.matchAll(new RegExp(String.raw`\b(play|playKeep)\(\s*[^,()]+,\s*${arg}\s*,\s*\d`, "g"))) bad.push(`${at(m.index!)} ${m[1]} 的时长改用 DUR.*`);
  // .animate 的选项里：曲线只能是 EASE.*，时长只能用 DUR.*
  for (const m of c.matchAll(new RegExp(String.raw`\.animate\(\s*${arg}\s*,\s*\{([^}]*)\}`, "g"))) {
    const opt = m[1];
    const ease = /easing:\s*([^,}]+)/.exec(opt), dur = /duration:\s*([^,}]+)/.exec(opt);
    if (!ease || !/^EASE\./.test(ease[1].trim())) bad.push(`${at(m.index!)} animate 要写 easing: EASE.*`);
    if (!dur || !/DUR\./.test(dur[1])) bad.push(`${at(m.index!)} animate 的 duration 要用 DUR.*`);
  }
  return bad;
}

it("检查本身能拦住常见的绕过写法", () => {
  expect(cssProblems(".a { transition: opacity var(--dur-quick); }")).toHaveLength(1);
  expect(cssProblems(".a { transition: opacity var(--dur-oops, 200ms) var(--ease-out); }").length).toBeGreaterThan(0);
  expect(cssProblems(".a { transition: opacity var(--dur-quick) var(--ease-out-typo); }").length).toBeGreaterThan(0);
  expect(cssProblems(".a { animation: spin 2s infinite; }")).toHaveLength(1);
  expect(cssProblems("@keyframes glow { 50% { box-shadow: 0 0 9px red; transform: scale(1.1); } }")).toHaveLength(1);
  expect(cssProblems("@keyframes ok { from { opacity: 0; transform: none; } to { opacity: 1; } }")).toEqual([]);
  expect(cssProblems(".a { transition: opacity .2s var(--ease-out); }")).toHaveLength(1);
  expect(cssProblems("/* transition: opacity .2s ease; */ .a { animation: march 1s linear infinite; }")).toEqual([]);
  expect(scriptProblems("x.ts", "el.animate(frames, 999);")).toHaveLength(1);
  expect(scriptProblems("x.ts", "play(el, frames, 999);")).toHaveLength(1);
  expect(scriptProblems("x.ts", "el.animate([{ opacity: 0 }], { duration: 200, easing: \"ease-out\" });").length).toBeGreaterThan(1);
  expect(scriptProblems("x.ts", "el.style.transition = \"opacity .2s\";")).toHaveLength(1);
  expect(scriptProblems("x.ts", "void el.offsetWidth;")).toHaveLength(1);
  expect(scriptProblems("x.ts", "// duration: 200, easing: 'ease'\nplay(el, frames, DUR.base);")).toEqual([]);
});

it("样式表的过渡和动画都写明统一的曲线；过渡时长只用统一的几档；变量名都在 motion.ts 里", () => {
  expect(cssProblems(css)).toEqual([]);
});

it("确实读到了样式表", () => expect(css).toContain(".slot"));

it("确实检查到了脚本", () => expect(scripts.map(x => x.f)).toEqual(expect.arrayContaining(["battle.ts", "app.ts", "tutorial.ts", "world3d.ts", "slots.ts"])));

it("脚本里的动画只用 EASE / DUR，不硬写曲线和时长，也不用强制重排来重播动画", () => {
  expect(scripts.flatMap(({ f, src }) => scriptProblems(f, src))).toEqual([]);
});
