// 守住“全项目一套动效语言”：曲线和时长只能来自 motion.ts（CSS 里是 var(--ease-*) / var(--dur-*)）。
// 3D 场景里的出招、净化等编排（world3d.ts 的 anim(毫秒, …)）是物理节奏，不在此列；它们的淡入淡出照样用 DUR。
import { expect, it } from "vitest";
import { DUR, EASE } from "./motion";
import css from "../styles.css?raw";

const files = import.meta.glob<string>(["./*.ts", "!./*.test.ts", "!./motion.ts"], { query: "?raw", import: "default", eager: true });
const scripts = Object.entries(files).map(([f, src]) => ({ f: f.slice(2), src }));

it("样式表的过渡和动画只用统一的曲线；过渡时长只用统一的几档", () => {
  const bad: string[] = [];
  for (const m of css.matchAll(/(transition|animation)(-[a-z-]+)?\s*:\s*([^;}]+)/g)) {
    const [decl, kind, sub = "", raw] = m;
    const value = raw.replace(/var\([^)]*\)/g, "");
    if (/cubic-bezier\(|\bease(-in|-out|-in-out)?\b/.test(value)) bad.push(`${decl}  ← 曲线改用 var(--ease-out / in / move / pop)`);
    if (kind === "transition" && (sub === "" || sub === "-duration" || sub === "-delay") && /(^|[\s,])\d*\.?\d+m?s\b/.test(value)) bad.push(`${decl}  ← 时长改用 var(--dur-press / quick / base / page)`);
  }
  expect(bad).toEqual([]);
});

it("样式表里用到的动效变量都在 motion.ts 里有定义", () => {
  const missing = [...css.matchAll(/var\(--(ease|dur)-([a-z]+)\)/g)].filter(([, k, n]) => !(n in (k === "ease" ? EASE : DUR))).map(m => m[0]);
  expect(missing).toEqual([]);
});

it("确实检查到了脚本", () => expect(scripts.map(x => x.f)).toContain("battle.ts"));

it("脚本里的动画只用 EASE / DUR，不硬写曲线和时长，也不用强制重排来重播动画", () => {
  const bad: string[] = [];
  for (const { f, src } of scripts) {
    src.split("\n").forEach((line, i) => {
      const at = `${f}:${i + 1}`;
      if (/cubic-bezier|["'`]ease(-in|-out|-in-out)?["'`\s]|ease-in-out/.test(line)) bad.push(`${at} 曲线改用 EASE.*`);
      if (/\.style\.transition\s*=/.test(line)) bad.push(`${at} 过渡改用 motion.ts 的 play / enter / setShown`);
      if (/void\s+[\w.?!()]+\.offsetWidth/.test(line)) bad.push(`${at} 不要用 offsetWidth 强制重排来重播动画，改用 motion.ts 的 bump / shake / pop`);
      for (const m of line.matchAll(/easing:\s*([^,}]+)/g)) if (!/^EASE\./.test(m[1].trim())) bad.push(`${at} easing 改用 EASE.*`);
      for (const m of line.matchAll(/duration:\s*([^,}]+)/g)) if (!/DUR\./.test(m[1]) && !/iterations:/.test(line)) bad.push(`${at} duration 改用 DUR.*（循环动画写 iterations 的除外）`);
    });
  }
  expect(bad).toEqual([]);
});
