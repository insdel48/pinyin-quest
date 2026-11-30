// 全项目唯一的一套动效语言：曲线和时长只在这里定义，CSS 通过同名变量（--ease-*、--dur-*）取用，
// 脚本通过下面的函数取用。motion.test.ts 守着：样式和脚本里不许再写别的曲线和时长。
// 规则：出现用 out（快起慢停）、离开用 in 且更短、在两点之间移动用 move、落定和得到东西用 pop（轻微回弹）。
// 孩子反复做的操作（放卡片、按按钮）用最短的那档。

export const EASE = {
  out: "cubic-bezier(.22, 1, .36, 1)",
  in: "cubic-bezier(.5, 0, .75, 0)",
  move: "cubic-bezier(.65, 0, .35, 1)",
  pop: "cubic-bezier(.34, 1.4, .64, 1)",
} as const;

/** 毫秒：press 按下；quick 颜色、图标、数字等小变化；base 元素出现、离开、卡片飞行；page 换画面、换场景 */
export const DUR = { press: 90, quick: 180, base: 260, page: 380 } as const;

/** 写到根元素上，CSS 里用 var(--ease-out)、var(--dur-base) 等 */
export function installMotionVars(root: HTMLElement = document.documentElement) {
  for (const [k, v] of Object.entries(EASE)) root.style.setProperty(`--ease-${k}`, v);
  for (const [k, v] of Object.entries(DUR)) root.style.setProperty(`--dur-${k}`, `${v}ms`);
}

const mq = typeof matchMedia !== "undefined" ? matchMedia("(prefers-reduced-motion: reduce)") : null;
/** 系统开了“减少动态效果”：位移、缩放都不做，只保留短暂的淡入淡出 */
export const reducedMotion = () => !!mq?.matches;

type Kf = Keyframe[];
/** 跑一段动画；减少动态效果时只保留透明度变化。返回 Animation，可以 cancel 打断 */
export function play(el: Element, frames: Kf, dur: number, ease: string = EASE.out, delay = 0): Animation {
  const reduce = reducedMotion();
  const kf = reduce ? frames.map(f => { const { transform: _t, ...rest } = f; return rest; }) : frames;
  return el.animate(kf, { duration: reduce ? Math.min(dur, DUR.quick) : dur, easing: ease, delay: reduce ? 0 : delay, fill: "backwards" });
}

/** 出现：淡入并从下方一点点升起 */
export function enter(el: Element, delay = 0, dy = 10, dur: number = DUR.base) {
  return play(el, [{ opacity: 0, transform: `translateY(${dy}px) scale(.985)` }, { opacity: 1, transform: "none" }], dur, EASE.out, delay);
}

/** 离开：淡出并稍微缩小，结束后移除元素 */
export function leave(el: HTMLElement | SVGElement, dur: number = DUR.quick): Promise<void> {
  const a = el.animate([{ opacity: getComputedStyle(el).opacity }, { opacity: 0, transform: reducedMotion() ? "none" : "scale(.98)" }], { duration: dur, easing: EASE.in, fill: "forwards" });
  return a.finished.then(() => el.remove(), () => el.remove());
}

/** 得到、落定：轻微回弹地放大到原样 */
export function pop(el: Element, from = 0.6, dur: number = DUR.base) {
  return play(el, [{ opacity: 0, transform: `scale(${from})` }, { opacity: 1, transform: "none" }], dur, EASE.pop);
}

/** 出错：小幅、快速衰减的左右晃动 */
export function shake(el: Element) {
  if (reducedMotion()) return null;
  el.getAnimations().forEach(a => { if ((a as Animation & { id: string }).id === "shake") a.cancel(); });
  const a = el.animate([{ transform: "none" }, { transform: "translateX(-7px)" }, { transform: "translateX(6px)" }, { transform: "translateX(-3px)" }, { transform: "none" }], { duration: DUR.base + 60, easing: EASE.out });
  a.id = "shake";
  return a;
}

/** 数字跳动：从旧值滚到新值，同时轻轻弹一下 */
const ticking = new WeakMap<HTMLElement, number>();
export function tick(el: HTMLElement, from: number, to: number) {
  cancelAnimationFrame(ticking.get(el) ?? 0);
  if (from === to || reducedMotion()) { el.textContent = String(to); return; }
  const t0 = performance.now(), dur = Math.min(700, DUR.base + Math.abs(to - from) * 40);
  const step = (now: number) => {
    const k = Math.min(1, (now - t0) / dur), e = 1 - (1 - k) ** 3;
    el.textContent = String(Math.round(from + (to - from) * e));
    if (k < 1) ticking.set(el, requestAnimationFrame(step));
  };
  ticking.set(el, requestAnimationFrame(step));
  play(el, [{ transform: "scale(1.25)" }, { transform: "none" }], DUR.base, EASE.pop);
}

/** 已经在的东西被强调一下（连击数变了、点了字册里的字） */
export function bump(el: Element, k = 1.18) {
  return play(el, [{ transform: `scale(${k})` }, { transform: "none" }], DUR.base, EASE.pop);
}

/**
 * 显示 / 隐藏，带淡入淡出；隐藏到一半又要显示，就从当前透明度倒回去，不闪。
 * dy：从哪个方向来、往哪个方向走（像素，正数在下方）。
 */
const hiding = new WeakMap<HTMLElement | SVGElement, Animation>();
export function setShown(el: HTMLElement | SVGElement, show: boolean, dy = 0) {
  const fading = hiding.get(el);
  if (show) {
    if (fading) { hiding.delete(el); fading.reverse(); fading.finished.then(() => fading.cancel(), () => {}); return; }
    if (!el.hasAttribute("hidden")) return;
    el.removeAttribute("hidden");
    enter(el, 0, dy, DUR.quick);
    return;
  }
  if (el.hasAttribute("hidden") || fading) return;
  const a = el.animate([{ opacity: 1 }, { opacity: 0, transform: dy && !reducedMotion() ? `translateY(${dy}px)` : "none" }], { duration: DUR.quick, easing: EASE.in, fill: "forwards" });
  hiding.set(el, a);
  a.finished.then(() => { if (hiding.get(el) === a) { hiding.delete(el); el.setAttribute("hidden", ""); a.cancel(); } }, () => {});
}

export interface Pt { x: number; y: number }
/**
 * 一个字母从 from 飞到 to（都是舞台坐标，指字母中心），大小从 s0 变到 s1（字号像素）。
 * 落地前一点点开始淡出，好和落点上出现的字母接上。返回飞完的 Promise。
 */
export function fly(layer: HTMLElement, text: string, from: Pt, to: Pt, s0: number, s1: number, dur: number = DUR.base): Promise<void> {
  const f = document.createElement("div");
  f.className = "flyer"; f.textContent = text; f.style.fontSize = `${s1}px`; f.style.lineHeight = "1";
  layer.append(f);
  const at = (p: Pt, s: number) => `translate(${p.x}px, ${p.y}px) translate(-50%, -50%) scale(${s / s1})`;
  if (reducedMotion()) { f.remove(); return Promise.resolve(); }
  const a = f.animate([{ transform: at(from, s0), opacity: 1 }, { transform: at(to, s1), opacity: 1, offset: .8 }, { transform: at(to, s1), opacity: 0 }], { duration: dur, easing: EASE.out });
  return a.finished.then(() => f.remove(), () => f.remove());
}
