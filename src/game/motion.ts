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
// 位移和缩放一律用独立的 translate / scale / rotate 属性：它们叠加在元素自己的 transform 上，
// 所以靠 transform 定位的东西（跟着神兽的气泡、指示手、拖着的卡片）做动画时不会被拽回原点。
const MOVES = ["transform", "translate", "scale", "rotate"] as const;
/** 跑一段动画；减少动态效果时去掉位移和缩放，只留透明度变化。返回 Animation，可以 cancel 打断 */
export function play(el: Element, frames: Kf, dur: number, ease: string = EASE.out, delay = 0, iterations = 1): Animation {
  const reduce = reducedMotion();
  const kf = reduce ? frames.map(f => { const g = { ...f }; for (const k of MOVES) delete g[k]; return g; }) : frames;
  return el.animate(kf, { duration: reduce ? Math.min(dur, DUR.quick) : dur, easing: ease, delay: reduce ? 0 : delay, fill: "backwards", iterations: reduce ? 1 : iterations });
}

/** 和 play 一样，但动画结束后停在最后一帧（收起、扫走这类不再回来的变化） */
export function playKeep(el: Element, frames: Kf, dur: number, ease: string = EASE.in, delay = 0): Animation {
  const a = play(el, frames, dur, ease, delay);
  a.effect?.updateTiming({ fill: "both" });
  return a;
}

/** 出现：淡入并从下方一点点升起 */
export function enter(el: Element, delay = 0, dy = 10, dur: number = DUR.base) {
  return play(el, [{ opacity: 0, translate: `0 ${dy}px`, scale: ".985" }, { opacity: 1, translate: "0 0", scale: "1" }], dur, EASE.out, delay);
}

/** 离开：立刻不再接收点击，淡出并稍微缩小，结束后移除元素 */
export function leave(el: HTMLElement | SVGElement, dur: number = DUR.quick): Promise<void> {
  el.style.pointerEvents = "none";
  if ("inert" in el) el.inert = true;
  const a = playKeep(el, [{ opacity: getComputedStyle(el).opacity, scale: "1" }, { opacity: 0, scale: ".98" }], dur, EASE.in);
  return a.finished.then(() => el.remove(), () => el.remove());
}

/** 得到、落定：轻微回弹地放大到原样 */
export function pop(el: Element, from = 0.6, dur: number = DUR.base) {
  return play(el, [{ opacity: 0, scale: String(from) }, { opacity: 1, scale: "1" }], dur, EASE.pop);
}

/** 出错：小幅、快速衰减的左右晃动（减少动态效果时不晃，靠变红交代） */
export function shake(el: Element) {
  if (reducedMotion()) return null;
  el.getAnimations().forEach(a => { if (a.id === "shake") a.cancel(); });
  const a = play(el, [{ translate: "0 0" }, { translate: "-7px 0" }, { translate: "6px 0" }, { translate: "-3px 0" }, { translate: "0 0" }], DUR.base);
  a.id = "shake";
  return a;
}

/** 数字跳动：从现在显示的数滚到新值，同时轻轻弹一下；滚到一半又变，就从当前显示的数接着滚 */
const ticking = new WeakMap<HTMLElement, { raf: number; to: number }>();
export function tick(el: HTMLElement, to: number) {
  const cur = ticking.get(el);
  if (cur?.to === to) return;
  cancelAnimationFrame(cur?.raf ?? 0); ticking.delete(el);
  const from = Number(el.textContent) || 0;
  if (from === to || reducedMotion()) { el.textContent = String(to); return; }
  const t0 = performance.now(), dur = Math.min(DUR.page * 2, DUR.base + Math.abs(to - from) * 40);
  const step = (now: number) => {
    const k = Math.min(1, (now - t0) / dur), e = 1 - (1 - k) ** 3;
    el.textContent = String(Math.round(from + (to - from) * e));
    if (k < 1) ticking.set(el, { raf: requestAnimationFrame(step), to }); else ticking.delete(el);
  };
  ticking.set(el, { raf: requestAnimationFrame(step), to });
  play(el, [{ scale: "1.25" }, { scale: "1" }], DUR.base, EASE.pop);
}

/** 已经在的东西被强调一下（连击数变了、点了字册里的字） */
export function bump(el: Element, k = 1.18) {
  return play(el, [{ scale: String(k) }, { scale: "1" }], DUR.base, EASE.pop);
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
  const a = playKeep(el, [{ opacity: 1, translate: "0 0" }, { opacity: 0, translate: `0 ${dy}px` }], DUR.quick, EASE.in);
  hiding.set(el, a);
  a.finished.then(() => { if (hiding.get(el) === a) { hiding.delete(el); el.setAttribute("hidden", ""); a.cancel(); } }, () => {});
}

export interface Pt { x: number; y: number }
/**
 * 一个字母从 from 飞到 to（都是舞台坐标，指字母中心），大小从 s0 变到 s1（字号像素）。
 * 落地前一点点开始淡出，好和落点上出现的字母接上。返回的 cancel() 会立刻收掉这个飞行的字母。
 */
export function fly(layer: HTMLElement, text: string, from: Pt, to: Pt, s0: number, s1: number, dur: number = DUR.base): { cancel(): void } {
  if (reducedMotion()) return { cancel() {} };
  const f = document.createElement("div");
  f.className = "flyer"; f.textContent = text; f.style.fontSize = `${s1}px`; f.style.lineHeight = "1";
  layer.append(f);
  const at = (p: Pt, s: number) => `translate(${p.x}px, ${p.y}px) translate(-50%, -50%) scale(${s / s1})`;
  const a = f.animate([{ transform: at(from, s0), opacity: 1 }, { transform: at(to, s1), opacity: 1, offset: .8 }, { transform: at(to, s1), opacity: 0 }], { duration: dur, easing: EASE.out });
  a.finished.then(() => f.remove(), () => f.remove());
  return { cancel: () => { a.cancel(); f.remove(); } };
}

/** 划出来的那一笔淡掉再清空；孩子马上又划时，pointerdown 里取消这个动画就能接着划 */
export function fadeStroke(path: SVGPathElement, delay: number) {
  playKeep(path, [{ opacity: 1 }, { opacity: 0 }], DUR.quick, EASE.in, delay).finished.then(a => { path.setAttribute("d", ""); a.cancel(); }, () => {});
}
