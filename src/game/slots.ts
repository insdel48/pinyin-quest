// 拼音格（四线三格）：战斗和新手关共用。一个音的格子建好后原地更新——放进字母、变金、变红都是过渡，
// 不再整排重画（重画会让已经放好的字母每次都重新弹一下）。
import { DUR, EASE, enter, play, shake } from "./motion";
import { h } from "./ui";

export type SlotLook = "" | "ok" | "bad" | "hl" | "toned";
const SVG_NS = "http://www.w3.org/2000/svg";
const LINES = [26, 56, 86, 116];
/** 格子里字母的字号（和 styles.css 的 .slot text 一致），飞进来的字母按它缩放 */
export const SLOT_FONT = 60;

interface Cell { el: HTMLDivElement; svg: SVGSVGElement; rect: SVGRectElement; lines: SVGLineElement[]; text: SVGTextElement; ghost: SVGTextElement; part: string; val: string; w: number }

export class SlotRow {
  private cells: Cell[] = [];
  constructor(readonly el: HTMLDivElement, private onTap?: (i: number) => void) {}

  /** 换一个音：建新的一排格子，从下方淡入 */
  build(parts: string[]) {
    this.el.replaceChildren();
    this.cells = parts.map((part, i) => {
      if (i) this.el.append(h("span", "plus", "+"));
      const el = h("div", "slot");
      const svg = document.createElementNS(SVG_NS, "svg");
      const rect = document.createElementNS(SVG_NS, "rect"); rect.setAttribute("class", "bgr"); rect.setAttribute("x", "1"); rect.setAttribute("y", "1"); rect.setAttribute("height", "130"); rect.setAttribute("rx", "6");
      const lines = LINES.map(y => { const l = document.createElementNS(SVG_NS, "line"); l.setAttribute("class", "ln"); l.setAttribute("x1", "10"); l.setAttribute("y1", String(y)); l.setAttribute("y2", String(y)); return l; });
      const ghost = document.createElementNS(SVG_NS, "text"); ghost.setAttribute("class", "ghost"); ghost.setAttribute("y", "86");
      const text = document.createElementNS(SVG_NS, "text"); text.setAttribute("y", "86");
      svg.setAttribute("height", "132");
      svg.append(rect, ...lines, ghost, text);
      el.append(svg);
      el.addEventListener("click", () => this.onTap?.(i));
      this.el.append(el);
      const c: Cell = { el, svg, rect, lines, text, ghost, part, val: "", w: 0 };
      this.size(c);
      return c;
    });
    [...this.el.children].forEach((c, i) => enter(c, i * 30, 12));
  }

  /** 格子宽度跟着里面最长的字母走 */
  private size(c: Cell) {
    const w = 72 + 30 * Math.max(c.part.length, c.val.length, 1);
    if (w === c.w) return;
    c.w = w;
    c.svg.setAttribute("width", String(w)); c.svg.setAttribute("viewBox", `0 0 ${w} 132`);
    c.rect.setAttribute("width", String(w - 2));
    c.lines.forEach(l => l.setAttribute("x2", String(w - 10)));
    c.text.setAttribute("x", String(w / 2)); c.ghost.setAttribute("x", String(w / 2));
  }

  /**
   * 更新第 i 格：字母、样子、影子提示。
   * arrive = 字母是飞进来的，等它快落地再显出来；字母被拿走时直接淡掉（飞回卡片由调用方画）。
   */
  set(i: number, val: string, look: SlotLook = "", ghost = "", arrive = false) {
    const c = this.cells[i];
    if (!c) return;
    const was = c.val;
    c.val = val; this.size(c);
    c.el.classList.toggle("ok", look === "ok" || look === "toned");
    c.el.classList.toggle("bad", look === "bad");
    c.el.classList.toggle("hl", look === "hl");
    c.text.classList.toggle("toned", look === "toned");
    c.ghost.textContent = !val && ghost ? ghost : "";
    if (val === was) return;
    c.text.textContent = val;
    if (val && arrive) play(c.text, [{ opacity: 0 }, { opacity: 1 }], DUR.quick, EASE.out, DUR.base * .7);
    else if (val && !was) play(c.text, [{ opacity: 0, transform: "scale(.7)" }, { opacity: 1, transform: "none" }], DUR.base, EASE.pop);
    else if (val) play(c.text, [{ opacity: 0 }, { opacity: 1 }], DUR.quick); // 换了声调或换了字母
  }

  /** 所有格子一起换样子（全对变金、教的时候清空） */
  looks(look: SlotLook) { this.cells.forEach((c, i) => this.set(i, c.val, look)); }
  shake(i: number) { const c = this.cells[i]; if (c) shake(c.el); }
  /** 拖着卡片靠近这一格 */
  hover(i: number, on: boolean) { this.cells[i]?.el.classList.toggle("near", on); }

  /** 第 i 格字母中心在舞台上的位置（用来画字母飞进飞出） */
  center(i: number, toStage: (p: { clientX: number; clientY: number }) => { x: number; y: number }) {
    const r = this.cells[i].el.getBoundingClientRect();
    const p = toStage({ clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 });
    return { x: p.x, y: p.y + 2 };
  }
  /** 第几格最接近舞台上的点（拖卡片用）；超过 maxD 返回 null */
  nearest(p: { x: number; y: number }, toStage: (p: { clientX: number; clientY: number }) => { x: number; y: number }, maxD = 110): number | null {
    let best: number | null = null, bestD = maxD;
    this.cells.forEach((_, i) => { const c = this.center(i, toStage); const d = Math.hypot(p.x - c.x, p.y - c.y); if (d < bestD) { bestD = d; best = i; } });
    return best;
  }
}
