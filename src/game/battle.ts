// 一场战斗：放卡拼音、划声调、出招。一只怪物一道题；首领有好几道题。
import { classifyTone } from "../core/gesture";
import { analyze, compose, itemSyllables, makeCards } from "../core/pinyin";
import { battleMonsters, pickQuestion, recordAnswer, type AnswerResult } from "../core/progress";
import { palFull, palGain, palReady, palUse, type PalSkill } from "../core/pal";
import { bossQuestions, monsterDistance, onAnswer, startBattle, useHint } from "../core/run";
import type { HintId, Item, MonsterKind, Syllable, Tone } from "../core/types";
import { hasVoice, preload, say, sfx, stopVoice, wait } from "./audio";
import type { Game } from "./app";
import { picSvg } from "./pics";
import { bump, DUR, EASE, enter, fadeStroke, fly, leave, play, playKeep, pop, reducedMotion, setShown, shake, type Pt } from "./motion";
import { SLOT_FONT, SlotRow, type SlotLook } from "./slots";
import { h, HINT_INFO, ICON, mouthSvg, PAL_SKILL, ruby, TONE_PATH } from "./ui";
import { foeFor } from "./world3d";

type Kind = "battle" | "elite" | "boss";

/** 一道题：一个字、一个词、一个成语，或者一句长句子里的几个重点字 */
export interface Question {
  id: string; // 记录对错用
  voice: string; // 整题读音
  chars: string[]; // 显示的字（长句子含标点）
  targets: number[]; // 要拼的字在 chars 里的位置
  syls: Syllable[]; // 每个要拼的字的音节
  pic?: string;
  sentence: boolean;
}
export function itemQuestion(item: Item): Question {
  const chars = [...item.hanzi];
  return { id: item.id, voice: "i:" + item.id, chars, targets: chars.map((_, i) => i), syls: itemSyllables(item), pic: item.pic, sentence: false };
}
export function sentenceQuestion(id: string, text: string, targets: number[], pinyin: string[]): Question {
  return { id, voice: "t:" + id, chars: [...text], targets, syls: pinyin.map(analyze), sentence: true };
}
/** 冒险故事里的一个敌人：用哪种怪物模型，出哪几道题 */
export interface StoryFoe { kind: MonsterKind; model: string; questions: Question[]; mischief: boolean }
/** 带着出战的伙伴：哪只神兽、什么本事、觉醒没有 */
export interface PalInfo { id: string; name: string; namePy: string; skill: PalSkill; awake: boolean }
/** 一场打完交给外面的：错了几次（评星用） */
export interface BattleResult { mistakes: number }
type Phase = "intro" | "spell" | "tone" | "busy" | "done";
/** fog：盖在卡片上的黑雾还剩多少（0 = 没有），擦干净才能拖 */
type Card = { text: string; used: boolean; gone: boolean; el: HTMLDivElement; fog: number };

const CHECK_DELAY = 700; // 放满格子后等一会儿再判，期间还能点格子把卡拿回来

export class Battle {
  private root = h("div", "battle");
  private strip = h("div", "strip");
  private stripInner = h("div", "inner");
  private weakTag = h("div", "weak-tag");
  private bubble = h("button", "bubble");
  private seals = h("div", "seals");
  private bossHp = h("div", "bosshp");
  private slotsEl = h("div", "slots");
  private row = new SlotRow(this.slotsEl, i => this.tapSlot(i));
  private hand = h("div", "hand");
  private zone: HTMLDivElement | null = null;
  private stroke: SVGSVGElement | null = null;
  private guide: SVGSVGElement | null = null;
  private extras: Element[] = [];

  private monsters: MonsterKind[] = [];
  private bossQueue: { q: Question; weak: boolean }[] = [];
  private bossHpNow = 0; private bossHpMax = 0;
  private q!: Question; private weak = false;
  private syls: Syllable[] = []; private si = 0;
  private slots: (string | null)[] = [];
  private cards: Card[] = [];
  private distance = 2; private total = 2;
  private hits = 0; private totalHits = 1; // 打碎神兽护甲的进度
  private combo = 0; private comboEl = h("div", "combo"); // 连着拼对几个音，3 个起每一下都是重击
  private phase: Phase = "intro";
  private failed = false; private assisted = false; private wrongCalled = false;
  private teaching = false;
  private pendingTrace = false;
  private ghostAt: number | null = null;
  private checkTimer = 0;
  private alive = true;
  private tutorial: boolean;
  /** 这一场错了几次（拼错、划错各算一次），这一个音有没有错过（一次就对算“完美”） */
  private mistakes = 0; private sylWrong = false; private qMistakes = 0;
  private pal: PalInfo | null;
  private palBtn: HTMLButtonElement | null = null;
  private palBusy = false;
  private cancelStroke: (() => void) | null = null;
  /** 神兽捣乱（黑雾盖卡片）：这一场会不会来、来过没有、已经发过几手牌 */
  private mischief: boolean; private mischiefDone = false; private dealt = 0;

  constructor(private g: Game, private kind: Kind, private onEnd: (r: BattleResult) => void, private story: StoryFoe | null = null) {
    // 跳过了新手关的孩子，第一道题还是给最基本的手指提示
    this.tutorial = !g.tips.tutorial && g.profile.runsCompleted === 0 && Object.keys(g.profile.items).length < 2;
    this.strip.append(this.stripInner);
    this.root.append(this.strip, this.seals, this.bossHp, this.weakTag, this.slotsEl, this.hand, this.comboEl, this.bubble);
    this.comboEl.hidden = true;
    this.bossHp.innerHTML = "<b></b><i></i>"; // b：受击后慢半拍追上来的残影，看得出这一下掉了多少
    this.bossHp.hidden = true;
    this.bubble.addEventListener("click", () => this.replay());
    this.pal = g.palInfo();
    g.world.setPal(this.pal?.id ?? null); // 上次没加载出来的伙伴模型，每场开打时再试一次
    this.mischief = !this.tutorial && (story ? story.mischief : kind !== "battle");
    if (this.pal) {
      const info = PAL_SKILL[this.pal.skill];
      const b = h("button", "palbtn" + (this.pal.awake ? " awake" : ""), `<svg class="ring" viewBox="0 0 120 120"><circle cx="60" cy="60" r="54"/><circle class="fg" cx="60" cy="60" r="54"/></svg><span class="ic">${info.icon}</span><b>${ruby(this.pal.name, this.pal.namePy)}</b>`);
      b.setAttribute("aria-label", `叫伙伴${this.pal.name}出招：${info.desc}`);
      b.addEventListener("click", () => this.summon());
      this.root.insertBefore(b, this.bubble); this.palBtn = b;
      this.paintPal();
    }
    g.present("battle", this.root);
    g.hud.setHint(id => this.useHint(id));
    requestAnimationFrame(() => this.track());
    void this.start();
  }

  destroy() { this.alive = false; clearTimeout(this.checkTimer); this.g.hud.setHint(null); stopVoice(); this.endDrag()?.remove(); }

  // ---------- 流程 ----------
  private async start() {
    const { run, profile } = this.g;
    startBattle(run);
    this.g.hud.update(); // 竹盾等每场重置的东西马上显示成可用
    if (this.story) {
      // 冒险故事：一个敌人，几句话打完它
      this.bossQueue = this.story.questions.map(q => ({ q, weak: false }));
      this.bossHpMax = this.bossHpNow = this.bossQueue.length;
      this.monsters = [this.story.kind];
      this.bossHp.hidden = this.bossHpMax < 2; this.updateBossHp();
      this.totalHits = this.story.questions.reduce((n, q) => n + q.syls.length, 0);
    } else if (this.kind === "boss") {
      this.bossQueue = bossQuestions(run, this.g.items, profile, this.g.rng).map(b => ({ q: itemQuestion(b.item), weak: b.weak }));
      this.bossHpMax = this.bossHpNow = this.bossQueue.length;
      this.monsters = ["ding"];
      this.bossHp.hidden = false; this.updateBossHp();
    } else {
      this.monsters = battleMonsters(profile.level, this.kind, this.g.rng);
    }
    await this.nextMonster();
  }

  private async nextMonster() {
    if (!this.alive) return;
    const kind = this.monsters.shift();
    if (!kind) return this.finish();
    this.g.world.setMonster(this.story?.model ?? foeFor(kind, this.g.world.sceneId));
    sfx("step");
    await wait(700);
    if (this.queued) return this.nextBossQuestion();
    const item = pickQuestion({ items: this.g.items, profile: this.g.profile, monster: kind, level: this.g.profile.level, rng: this.g.rng, exclude: new Set(this.g.run.usedItems), recycle: this.g.run.recycle, layer: this.g.run.layer });
    await this.beginItem(itemQuestion(item), false);
  }

  /** 首领和冒险故事的敌人：一只怪物连着出好几道题 */
  private get queued() { return !!this.story || this.kind === "boss"; }

  private async nextBossQuestion() {
    const q = this.bossQueue.shift();
    if (!q || this.bossHpNow <= 0) {
      this.phase = "busy";
      await new Promise<void>(r => this.g.world.defeat(r));
      this.g.world.cheer();
      return this.finish();
    }
    if (this.story && this.kind === "boss" && this.bossQueue.length === 0 && this.bossHpMax > 1) {
      // 大怪最后一句：它蓄力要反击，一口气拼对就能挡住
      this.counterTry = true;
      this.g.world.bossCharge();
      const c = h("div", "counter", "<span>镇守神兽要反击了！一口气拼对，挡住它！</span>");
      this.root.append(c); setTimeout(() => c.remove(), 2700);
      await wait(1600);
    }
    await this.beginItem(q.q, q.weak);
  }
  private counterTry = false;

  private setCombo(n: number) {
    this.combo = n;
    setShown(this.comboEl, n >= 2, 12);
    if (n < 2) return;
    this.comboEl.innerHTML = `<small>连击</small>×${n}`;
    bump(this.comboEl, 1.25);
  }

  private targetEls: HTMLElement[] = [];
  private stripBottom = 200; private sealsW = 0;
  private async beginItem(item: Question, weak: boolean) {
    this.q = item; this.weak = weak; this.qMistakes = this.mistakes;
    if (!this.story) { this.hits = 0; this.totalHits = item.syls.length; } // 闯关模式一只怪一道题；首领按每道题重新算
    this.syls = item.syls; this.si = 0;
    this.failed = this.assisted = this.wrongCalled = false;
    this.weakTag.innerHTML = weak ? "<span>大招题！打中掉两格血</span>" : "";
    // 注音条：要拼的字放大、上面留拼音格；长句子里其他字小一号
    this.strip.classList.toggle("sentence", item.sentence);
    this.stripInner.innerHTML = item.chars.map((c, i) => item.targets.includes(i)
      ? `<div class="ch tgt ${i === item.targets[0] ? "cur" : "todo"}"><span class="p hide"></span><span class="h">${c}</span></div>`
      : `<div class="ch plain"><span class="p"></span><span class="h">${c}</span></div>`).join("");
    this.targetEls = [...this.stripInner.querySelectorAll<HTMLElement>(".ch.tgt")];
    enter(this.stripInner, 0, 8);
    if (weak) pop(this.weakTag.firstElementChild!, .8); // 外层每帧跟着神兽移动，只让里面的标签弹出来
    this.seals.innerHTML = this.syls.map(() => "<i></i>").join("");
    [...this.seals.children].forEach((s, i) => play(s, [{ opacity: 0, transform: "rotate(45deg) scale(.4)" }, { opacity: 1, transform: "rotate(45deg)" }], DUR.base, EASE.pop, 60 * i));
    // 句子条和护甲格的尺寸只在换题时量一次，跟随神兽的位置每帧只写不读
    this.stripBottom = this.strip.offsetTop + this.stripInner.offsetHeight + 30;
    this.sealsW = this.seals.offsetWidth;
    const pic = picSvg(item.pic, 68);
    this.bubble.className = "bubble" + (pic ? "" : " nopic");
    this.bubble.setAttribute("aria-label", "再听一遍");
    this.bubble.innerHTML = `<svg class="frame" viewBox="0 0 168 104"><path d="M8 8H140V38L162 50 140 62V96H8Z" fill="#f8f2e3" stroke="#2b2a26" stroke-width="2.4" stroke-linejoin="round"/></svg>${pic ? `<span class="pic">${pic}</span>` : ""}<span class="spk">${ICON.speaker}</span>`;
    play(this.bubble.querySelector(".pic") ?? this.bubble.querySelector(".spk")!, [{ opacity: 0, transform: "scale(.8)" }, { opacity: 1, transform: "none" }], DUR.base, EASE.pop);
    preload([item.voice, ...this.syls.map(s => "s:" + s.written), ...this.syls.flatMap(s => s.parts.map(p => "p:" + p))]);
    this.beginSyllable();
    await this.talk(() => say(item.voice));
    if (this.multi) { await wait(250); await this.sayCurrent(); }
    if (this.tutorial && this.si === 0 && this.phase === "spell" && this.slots.every(s => s === null)) { await wait(300); await say("v:spell"); }
    else if (this.phase === "spell") { await wait(400); this.g.teachHint(); }
  }

  private beginSyllable() {
    const syl = this.syls[this.si];
    this.teaching = false; this.sylWrong = false;
    this.total = this.distance = monsterDistance(this.g.run);
    this.g.world.setApproach(this.distance, this.total);
    this.slots = syl.parts.map(() => null);
    const texts = makeCards(syl, this.g.rng, syl.kind === "three" ? 6 : 5);
    const fogNow = this.mischief && !this.mischiefDone && this.dealt > 0 && !this.tutorial; // 第二手牌起，神兽会用黑雾盖住两张卡（一场一次）
    this.dealt++;
    this.endDrag()?.remove();
    this.inbound.forEach(f => f?.cancel()); this.inbound = []; this.flights.clear();
    this.hand.replaceChildren(); this.hand.classList.remove("rest");
    this.cards = texts.map((text, i) => {
      const el = h("div", "card", text);
      el.setAttribute("role", "button"); el.setAttribute("aria-label", `卡片 ${text}`);
      const c: Card = { text, used: false, gone: false, el, fog: 0 };
      this.bindCard(c);
      this.hand.append(el);
      enter(el, 30 * i, 18); // 新的一手牌从下面依次发上来
      return c;
    });
    this.targetEls.forEach((el, i) => {
      el.classList.toggle("cur", i === this.si); el.classList.toggle("todo", i > this.si);
      if (i === this.si && this.si > 0) bump(el.querySelector(".h")!);
    });
    this.clearExtras();
    this.row.build(syl.parts);
    this.paint();
    this.phase = "spell";
    if (this.tutorial && this.si === 0) void this.demoTap();
    if (fogNow) this.fogCards();
  }

  // ---------- 神兽捣乱：黑雾盖住卡片，用手指擦掉 ----------
  /** 发牌的同时神兽喷一口黑雾：盖住一张要用的卡（不擦就拼不出来）和另一张，孩子碰到卡之前就已经盖好 */
  private fogCards() {
    const syl = this.syls[this.si];
    const need = this.cards.filter(c => syl.parts.includes(c.text)), other = this.cards.filter(c => !need.includes(c));
    const pickOne = (list: Card[]) => list.length ? list[Math.floor(this.g.rng() * list.length)] : null;
    const a = pickOne(need), b = pickOne(other.length ? other : need.filter(c => c !== a));
    if (!a) return;
    this.mischiefDone = true;
    this.g.world.spew();
    for (const c of [a, b]) {
      if (!c) continue;
      c.fog = 1; c.el.classList.add("fog"); c.el.style.setProperty("--fog", "1");
      c.el.setAttribute("aria-label", "被黑雾盖住的卡片，用手指擦一擦");
      c.el.append(h("i", "mist"));
    }
    sfx("nope");
    this.g.toast("黑雾盖住卡片啦！用手指擦一擦");
  }
  /** 擦黑雾：在卡片上来回划，划够了雾就散（卡片拖不起来，直到擦干净） */
  private rubFog(c: Card, d: number) {
    if (c.fog <= 0) return;
    c.fog = Math.max(0, c.fog - d / 260);
    c.el.style.setProperty("--fog", c.fog.toFixed(2));
    if (c.fog > 0) return;
    c.el.classList.remove("fog");
    c.el.setAttribute("aria-label", `卡片 ${c.text}`);
    const m = c.el.querySelector(".mist"); if (m) void leave(m as HTMLElement, DUR.quick);
    sfx("chime"); pop(c.el, .25);
  }
  private clearFog() { this.cards.forEach(c => { if (c.fog > 0) this.rubFog(c, 1e6); }); }

  /** 读当前这个音（词语里逐字读；没有单字读音就读整个词） */
  private sayCurrent(rate = 1) {
    const syl = this.syls[this.si];
    return this.talk(() => hasVoice("s:" + syl.written) ? say("s:" + syl.written, rate) : say(this.q.voice, rate));
  }

  private replay() {
    if (this.phase === "intro" || this.phase === "done" || !this.q) return;
    void this.talk(async () => { await say(this.q.voice); if (this.multi) { await wait(200); await this.sayCurrent(); } });
  }

  /** 不止一个字要拼（词语、成语、长句子）：整题读完再单读当前这个字 */
  private get multi() { return this.q.chars.length > 1;
  }

  /** 喇叭在读的时候一跳一跳；连点几次只由最后一次读完来停 */
  private talkN = 0;
  private async talk(fn: () => Promise<void>) {
    const me = ++this.talkN;
    this.bubble.classList.add("talk");
    try { await fn(); } finally { if (me === this.talkN) this.bubble.classList.remove("talk"); }
  }

  // ---------- 拼音格和卡片 ----------
  /** state：每格的样子，ok / bad / hl / toned / ghost:字母；arrive = 这一格的字母正从卡片飞过来 */
  private paint(state: Record<number, string> = this.ghostState(), arrive = -1) {
    const syl = this.syls[this.si];
    syl.parts.forEach((_, i) => {
      const st = state[i] ?? "";
      const ghost = st.startsWith("ghost:") ? st.slice(6) : "";
      const look = (ghost ? "" : st) as SlotLook;
      const val = look === "toned" ? syl.lastToned : this.slots[i] ?? "";
      this.row.set(i, val, look, ghost, i === arrive);
    });
    this.remeasureDrag();
  }
  private toStage = (p: { clientX: number; clientY: number }) => this.g.toStage(p);
  private cardCenter(c: Card): Pt {
    const r = c.el.getBoundingClientRect();
    return this.toStage({ clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 });
  }

  /**
   * 拖卡片：整场同时只有一次拖拽（第二根手指拖不起别的卡）。卡片外层直接跟着手指（显示在手指上方，不被挡住），
   * “拿起来”的那一下用独立的位移叠在上面再收回，不会挡住跟手；靠近哪一格，哪一格先亮。
   * 松手放进最近的格子，离得远就飞回原位。换手牌、离开拼卡、战斗结束时由 endDrag 统一收掉。
   */
  private drag: { c: Card; id: number; x: number; y: number; moved: boolean; ghost: HTMLDivElement | null; near: number | null; centers: Pt[]; at: Pt } | null = null;
  /** 拖着的卡片（舞台坐标，卡片中心）离哪一格最近，就让哪一格亮 */
  private dragHover() {
    const d = this.drag;
    if (!d) return;
    let best: number | null = null, bd = 110;
    d.centers.forEach((q, i) => { const dd = Math.hypot(d.at.x - q.x, d.at.y - q.y); if (dd < bd) { bd = dd; best = i; } });
    if (best !== d.near) { if (d.near !== null) this.row.hover(d.near, false); d.near = best; if (best !== null) this.row.hover(best, true); }
  }
  /** 格子变了（另一根手指取走了长字母，整排重新居中）：拖着的命中位置和高亮马上跟着更新 */
  private remeasureDrag() { const d = this.drag; if (!d?.ghost) return; d.centers = this.syls[this.si].parts.map((_, i) => this.row.center(i, this.toStage)); this.dragHover(); }
  private endDrag(): HTMLDivElement | null {
    const d = this.drag;
    if (!d) return null;
    this.drag = null;
    d.c.el.classList.remove("lifted");
    if (d.near !== null) this.row.hover(d.near, false);
    return d.ghost;
  }
  private bindCard(c: Card) {
    const s = () => this.g.scale;
    const at = (x: number, y: number) => `translate3d(${x - 50 * s()}px, ${y - 150 * s()}px, 0)`;
    const mine = (e: PointerEvent) => this.drag?.c === c && this.drag.id === e.pointerId ? this.drag : null;
    let rub: { id: number; x: number; y: number; d: number } | null = null; // 擦黑雾的这一根手指
    c.el.addEventListener("pointerdown", e => {
      if (c.fog > 0) {
        if (rub || this.phase !== "spell") return;
        rub = { id: e.pointerId, x: e.clientX, y: e.clientY, d: 0 };
        try { c.el.setPointerCapture(e.pointerId); } catch { /* 有的浏览器不支持 */ }
        return;
      }
      if (this.phase !== "spell" || c.used || c.gone || this.drag) return;
      this.drag = { c, id: e.pointerId, x: e.clientX, y: e.clientY, moved: false, ghost: null, near: null, centers: [], at: { x: 0, y: 0 } };
      try { c.el.setPointerCapture(e.pointerId); } catch { /* 有的浏览器不支持 */ }
    });
    c.el.addEventListener("pointermove", e => {
      if (rub && e.pointerId === rub.id) {
        const step = Math.hypot(e.clientX - rub.x, e.clientY - rub.y) / s();
        rub.x = e.clientX; rub.y = e.clientY; rub.d += step;
        this.rubFog(c, step);
        return;
      }
      const d = mine(e);
      if (!d) return;
      if (!d.moved && Math.hypot(e.clientX - d.x, e.clientY - d.y) > 12) {
        if (this.phase !== "spell") { this.endDrag(); return; }
        d.moved = true;
        // 外层只管跟着手指走；里面的卡片做“拿起来”（从原位过来、放大、歪一点），两者互不干扰
        const g = h("div", "drag-ghost"), card = c.el.cloneNode(true) as HTMLDivElement;
        card.className = "card";
        card.style.width = `${100 * s()}px`; card.style.height = `${112 * s()}px`; card.style.fontSize = `${46 * s()}px`;
        g.append(card); g.style.transform = at(e.clientX, e.clientY);
        document.body.append(g); d.ghost = g;
        c.el.classList.add("lifted");
        d.centers = this.syls[this.si].parts.map((_, i) => this.row.center(i, this.toStage)); // 拖之前量一次，格子变了由 remeasureDrag 更新
        const r = c.el.getBoundingClientRect();
        play(card, [{ translate: `${r.left - (e.clientX - 50 * s())}px ${r.top - (e.clientY - 150 * s())}px`, scale: "1", rotate: "0deg" }, { translate: "0 0", scale: "1.08", rotate: "-3deg" }], DUR.quick);
      }
      if (!d.ghost) return;
      d.ghost.style.transform = at(e.clientX, e.clientY);
      const p = this.toStage(e); p.y -= 92;
      d.at = p; this.dragHover();
    });
    c.el.addEventListener("pointerup", e => {
      if (rub && e.pointerId === rub.id) {
        const tapped = rub.d < 20; rub = null;
        if (tapped && c.fog > 0 && this.phase === "spell") { shake(c.el); this.g.toast("在卡片上来回擦一擦"); void say("v:fog"); }
        return;
      }
      const d = mine(e);
      if (!d) return;
      const g = this.endDrag();
      const can = this.phase === "spell" && !c.used && !c.gone;
      if (!d.moved) { if (can) this.place(c, null); return; }
      const p = this.toStage(e); p.y -= 92; // 卡片中心在手指上方
      const target = can ? this.row.nearest(p, this.toStage) : null;
      if (target !== null) { if (g) void leave(g); this.place(c, target, p); return; }
      sfx("back");
      if (!g) return;
      if (reducedMotion()) { g.remove(); return; }
      const r = c.el.getBoundingClientRect(), from = g.style.transform, card = g.firstElementChild as HTMLElement;
      g.style.transform = `translate3d(${r.left}px, ${r.top}px, 0)`; card.style.scale = "1"; card.style.rotate = "0deg";
      card.animate([{ scale: "1.08", rotate: "-3deg" }, { scale: "1", rotate: "0deg" }], { duration: DUR.base, easing: EASE.out });
      g.animate([{ transform: from }, { transform: g.style.transform }], { duration: DUR.base, easing: EASE.out }).finished.then(() => g.remove(), () => g.remove());
    });
    const cancel = (e: PointerEvent) => { if (rub?.id === e.pointerId) rub = null; if (mine(e)) this.endDrag()?.remove(); };
    c.el.addEventListener("pointercancel", cancel);
    c.el.addEventListener("lostpointercapture", cancel);
  }

  /** 放卡片：字母从卡片（或拖到的地方）飞进格子 */
  private place(c: Card, at: number | null, from?: Pt) {
    if (c.fog > 0) return; // 被黑雾盖住的卡要先擦干净
    const i = at ?? this.slots.findIndex(s => s === null);
    if (i < 0) return;
    const prev = this.slots[i];
    if (prev !== null) this.returnCard(prev, i);
    this.slots[i] = c.text; c.used = true; c.el.classList.add("used");
    if (this.ghostAt === i) this.ghostAt = null;
    sfx("snap");
    if (hasVoice("p:" + c.text)) void say("p:" + c.text);
    this.paint(undefined, i); // 先换好格子（宽度可能变），再量落点
    this.inbound[i]?.cancel();
    this.inbound[i] = this.flyCard(c, from ?? this.cardCenter(c), this.row.center(i, this.toStage), 46, SLOT_FONT);
    this.hideDemo();
    this.scheduleCheck();
  }

  private scheduleCheck() {
    clearTimeout(this.checkTimer);
    // 放满了：整排格子边框亮起来，表示马上要判了（这时还能点格子拿回卡片）
    this.slotsEl.classList.toggle("full", this.slots.every(s => s !== null));
    if (this.slots.every(s => s !== null)) this.checkTimer = window.setTimeout(() => { if (this.phase === "spell") { this.phase = "busy"; void this.checkParts(); } }, CHECK_DELAY);
  }

  private tapSlot(i: number) {
    if (this.phase !== "spell" || this.slots[i] === null) return;
    clearTimeout(this.checkTimer);
    this.returnCard(this.slots[i]!, i); this.slots[i] = null; sfx("back");
    this.slotsEl.classList.remove("full");
    this.paint();
  }

  /** 字母从第 from 格飞回它的卡片，卡片重新亮起来；还在往这一格飞的字母直接收掉 */
  private inbound: ({ cancel(): void } | null)[] = [];
  /** 一张卡同一时间只有一个字母在飞：新的一段开始时，上一段（不管飞向哪）直接收掉 */
  private flights = new Map<Card, { cancel(): void }>();
  private flyCard(c: Card, from: Pt, to: Pt, s0: number, s1: number) {
    this.flights.get(c)?.cancel();
    const f = fly(this.root, c.text, from, to, s0, s1);
    this.flights.set(c, f);
    return f;
  }
  private returnCard(text: string, from: number) {
    this.inbound[from]?.cancel(); this.inbound[from] = null;
    const c = this.cards.find(k => k.used && !k.gone && k.text === text);
    if (!c) return;
    c.used = false; c.el.classList.remove("used");
    this.flyCard(c, this.row.center(from, this.toStage), this.cardCenter(c), SLOT_FONT, 46);
  }

  private ghostState(): Record<number, string> {
    const syl = this.syls[this.si];
    return this.ghostAt !== null && this.slots[this.ghostAt] === null ? { [this.ghostAt]: "ghost:" + syl.parts[this.ghostAt] } : {};
  }

  private allState(v: string, lastToned = false): Record<number, string> {
    const st: Record<number, string> = {};
    this.syls[this.si].parts.forEach((_, i) => { st[i] = v; });
    if (lastToned) st[this.syls[this.si].parts.length - 1] = "toned";
    return st;
  }

  // ---------- 判断 ----------
  private async checkParts() {
    this.slotsEl.classList.remove("full");
    this.endDrag()?.remove();
    const syl = this.syls[this.si];
    const chosen = this.slots as string[];
    if (chosen.every((p, i) => p === syl.parts[i])) {
      this.paint(this.allState("ok"));
      sfx("chime");
      await wait(300);
      return this.enterTone();
    }
    // 拼错了：对的格子亮一下，错的抖一下；读出孩子拼的这个音，墨打偏，再读一遍正确的
    const spelled = compose(chosen, syl.tone);
    const st: Record<number, string> = {};
    chosen.forEach((p, i) => { st[i] = p === syl.parts[i] ? "ok" : "bad"; if (st[i] === "bad") this.row.shake(i); });
    this.paint(st);
    sfx("nope");
    this.mistakes++; this.sylWrong = true;
    this.setCombo(0);
    this.g.world.attack(false, () => sfx("miss"));
    if (spelled && spelled !== syl.written) {
      this.echo(spelled, true);
      if (hasVoice("s:" + spelled)) await say("s:" + spelled); else await wait(500);
    } else await wait(500);
    await wait(300);
    chosen.forEach((p, i) => { if (p !== syl.parts[i]) { this.returnCard(p, i); this.slots[i] = null; } });
    this.paint();
    const bitten = await this.wrongStep();
    if (!bitten && this.alive) { this.phase = "spell"; await wait(200); void this.sayCurrent(); }
  }

  private async enterTone() {
    if (!this.alive) return;
    this.phase = "tone";
    const syl = this.syls[this.si];
    const neutral = syl.tone === 0;
    this.hand.classList.add("rest"); // 拼完了，手牌退到一边
    const zone = h("div", "tonezone");
    const tip = neutral ? "这是轻声，点一下就行" : "听一听，划出声调：ˉ ˊ ˇ ˋ";
    zone.innerHTML = `<div class="tip">${tip}</div>${this.tutorial || neutral ? `<span class="finger">${ICON.finger}</span>` : ""}`;
    const stroke = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    stroke.setAttribute("class", "stroke"); stroke.setAttribute("viewBox", "0 0 1280 800");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path"); stroke.append(path);
    this.root.insertBefore(zone, this.bubble); this.root.insertBefore(stroke, this.bubble); // 喇叭气泡保持在最上层
    enter(zone, 0, 0);
    this.zone = zone; this.stroke = stroke;
    if (this.pendingTrace || this.teaching) this.showGuide();
    let pts: { x: number; y: number; t: number }[] = [], pid: number | null = null; // 只认第一根手指划的这一笔
    // 划到一半叫了伙伴：这一笔作废、线擦掉，等伙伴回来重新划
    this.cancelStroke = () => { pid = null; pts = []; path.getAnimations().forEach(a => a.cancel()); path.setAttribute("d", ""); };
    zone.addEventListener("pointerdown", e => {
      if (this.phase !== "tone" || pid !== null) return;
      pid = e.pointerId;
      try { zone.setPointerCapture(e.pointerId); } catch { /* 同上 */ }
      pts = [{ ...this.g.toStage(e), t: e.timeStamp }];
      path.getAnimations().forEach(a => a.cancel()); // 上一笔还在淡出，新的一笔立刻接上
      path.setAttribute("d", "");
    });
    zone.addEventListener("pointermove", e => {
      if (!pts.length || this.phase !== "tone" || e.pointerId !== pid) return;
      pts.push({ ...this.g.toStage(e), t: e.timeStamp });
      path.setAttribute("d", "M" + pts.map(p => `${p.x.toFixed(0)} ${p.y.toFixed(0)}`).join(" L"));
    });
    zone.addEventListener("pointercancel", e => { if (e.pointerId === pid) { pid = null; pts = []; path.setAttribute("d", ""); } });
    zone.addEventListener("pointerup", e => {
      if (e.pointerId !== pid) return;
      pid = null;
      if (!pts.length || this.phase !== "tone") return;
      pts.push({ ...this.g.toStage(e), t: e.timeStamp });
      const tone = classifyTone(pts);
      const len = pts.reduce((n, p, i) => i ? n + Math.hypot(p.x - pts[i - 1].x, p.y - pts[i - 1].y) : 0, 0);
      pts = [];
      void this.onTone(tone, path, len < 60);
    });
    // 进入划声调时再读一遍，孩子听着声调来划（教的时候 teach() 已经读过了）
    if (this.teaching) return;
    await wait(150);
    if (this.tutorial || neutral) await say(neutral ? "v:neutral" : "v:tone");
    if (this.phase === "tone") await this.sayCurrent();
  }

  private async onTone(tone: Tone | null, path: SVGPathElement, short = false) {
    const syl = this.syls[this.si];
    if (tone === null) {
      sfx("nope"); if (this.zone) shake(this.zone);
      // 没认出来：轻声是按太久了，其他是划太短或形状不清楚
      const say2 = syl.tone === 0 ? "轻轻点一下就行" : short ? "再划长一点" : "照着声调的样子，慢慢划清楚";
      const tip = this.zone?.querySelector(".tip"); if (tip && tip.textContent !== say2) { tip.textContent = say2; play(tip, [{ opacity: 0 }, { opacity: 1 }], DUR.quick); }
      void say("v:again");
      fadeStroke(path, 250);
      return;
    }
    if (tone === syl.tone) {
      this.phase = "busy";
      sfx("swish");
      this.closeTone(); // 孩子划的这一笔跟着划声调区一起淡掉，标准声调线在上面一笔划出
      this.drawTrail(tone);
      this.paint(this.allState("ok", true));
      await wait(450);
      return this.hit();
    }
    // 声调错了：读出这个调，再读一遍正确的
    this.phase = "busy";
    if (!this.teaching) { this.mistakes++; this.sylWrong = true; }
    const spelled = compose(syl.parts, tone);
    this.setCombo(0);
    this.g.world.attack(false, () => sfx("miss"));
    if (spelled) {
      this.echo(spelled, true);
      if (hasVoice("s:" + spelled)) await say("s:" + spelled); else await wait(500);
    }
    fadeStroke(path, 100);
    if (this.teaching) { await wait(200); await this.sayCurrent(); this.phase = "tone"; return; } // 教的时候划错不再扣
    const bitten = await this.wrongStep();
    if (!bitten && this.alive) { this.phase = "tone"; await wait(200); void this.sayCurrent(); }
  }

  private closeTone() {
    for (const el of [this.zone, this.stroke, this.guide]) if (el) void leave(el);
    this.zone = this.stroke = this.guide = null; this.pendingTrace = false;
  }

  private drawTrail(tone: Tone) {
    const t = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    t.setAttribute("class", "trail"); t.setAttribute("viewBox", "0 0 340 64");
    t.innerHTML = `<path d="${TONE_PATH[tone]}"/>`;
    this.root.append(t); this.extras.push(t);
    setTimeout(() => void leave(t, DUR.base), 1100);
  }

  private showGuide() {
    this.guide?.remove();
    const syl = this.syls[this.si];
    const t = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    t.setAttribute("class", "trail guide"); t.setAttribute("viewBox", "0 0 340 64");
    t.innerHTML = syl.tone === 0 ? `<circle cx="170" cy="32" r="14"/>` : `<path d="${TONE_PATH[syl.tone]}"/>`;
    this.root.insertBefore(t, this.zone ?? this.bubble); this.guide = t;
    enter(t, 0, 0);
  }

  /** 怪物往前走一步；走到面前就咬一口（返回 true），然后把这个音教一遍 */
  private async wrongStep(): Promise<boolean> {
    this.distance--;
    this.g.world.setApproach(this.distance, this.total);
    sfx("step");
    if (this.distance > 0) { await wait(300); return false; }
    this.phase = "busy";
    this.closeTone();
    let blocked: "shield" | "pal" | null = null;
    await new Promise<void>(res => this.g.world.lunge(() => {
      sfx("bite");
      let hurt = false;
      if (!this.wrongCalled) {
        this.wrongCalled = true; this.failed = true;
        const r = onAnswer(this.g.run, this.q.id, "wrong", this.g.rng);
        recordAnswer(this.g.profile, this.q.id, "wrong", this.g.run.runNo);
        this.g.hud.update();
        this.g.save();
        hurt = r.heartLost; blocked = r.blocked;
      }
      setTimeout(res, 0);
      return hurt;
    }));
    if (blocked === "shield") { sfx("chime"); this.g.toast("竹盾挡住啦！"); void say("v:shield"); }
    if (blocked === "pal") { sfx("chime"); this.g.toast("伙伴的石盾挡住啦！"); void say("v:pal-block"); }
    if (this.g.run.over === "lost") { this.phase = "done"; await wait(900); this.alive = false; this.g.runLost(); return true; }
    await wait(700);
    await this.teach();
    return true;
  }

  /** 咬过之后，把卡片一张张放好给孩子看，最后照着虚线自己划声调 */
  private async teach() {
    const syl = this.syls[this.si];
    this.phase = "busy"; this.teaching = true;
    this.hand.classList.remove("rest");
    this.distance = this.total; this.g.world.setApproach(this.distance, this.total);
    this.g.toast("看我怎么拼");
    this.clearFog();
    await say("v:teach");
    this.slots.forEach((v, i) => { if (v !== null) this.returnCard(v, i); });
    this.slots = syl.parts.map(() => null);
    this.cards.forEach(c => { c.used = false; c.el.classList.remove("used"); });
    this.paint({});
    await wait(DUR.base);
    for (let i = 0; i < syl.parts.length; i++) {
      this.slots[i] = syl.parts[i];
      const c = this.cards.find(k => !k.used && !k.gone && k.text === syl.parts[i]);
      this.paint({ [i]: "hl" }, c ? i : -1);
      if (c) { c.used = true; c.el.classList.add("used"); this.inbound[i] = this.flyCard(c, this.cardCenter(c), this.row.center(i, this.toStage), 46, SLOT_FONT); }
      if (hasVoice("p:" + syl.parts[i])) await say("p:" + syl.parts[i]); else await wait(500);
      await wait(250);
    }
    this.paint(this.allState("ok"));
    await this.sayCurrent();
    await this.enterTone();
  }

  private async hit() {
    if (!this.alive) return;
    const syl = this.syls[this.si];
    // 一个音打一下；整题最后一个音出大招（冲上去连打再挑飞）
    const last = this.si === this.syls.length - 1;
    this.setCombo(this.combo + 1);
    const perfect = !this.sylWrong;
    if (perfect) { this.echo("完美！", false); sfx("coin"); }
    let palFullNow = false;
    if (this.pal) { palFullNow = palGain(this.g.run, perfect, this.pal.awake); this.paintPal(true); }
    await new Promise<void>(res => this.g.world.attack(true, () => {
      if (!this.alive) { res(); return; } // 已经离开这场战斗：不再动新画面和新神兽
      sfx("seal");
      this.seals.children[this.si]?.classList.add("broken");
      const p = this.targetEls[this.si]?.querySelector(".p");
      if (p) { p.classList.remove("hide"); p.textContent = syl.written; p.classList.add("reveal"); }
      res();
      this.hits++; this.g.world.setDamage(this.hits / this.totalHits);
    }, last && (!this.queued || this.bossHpNow <= (this.weak && !this.failed && !this.assisted ? 2 : 1)) ? "finisher" : last || this.combo >= 3 ? "heavy" : "light", syl.written, this.q.chars[this.q.targets[this.si]] ?? ""));
    void this.sayCurrent();
    // 这个音打完了：手里的牌收走，下一手再发
    this.cards.forEach(c => playKeep(c.el, [{ opacity: getComputedStyle(c.el).opacity, translate: "0 0" }, { opacity: 0, translate: "0 18px" }], DUR.base, EASE.in, 300));
    await wait(1000);
    if (palFullNow && this.alive) this.palCall();
    this.si++;
    if (this.si < this.syls.length) { this.beginSyllable(); if (this.multi) await this.sayCurrent(); return; }
    await this.finishItem();
  }

  private async finishItem() {
    const { run, profile } = this.g;
    const result: AnswerResult = this.failed ? "wrong" : this.assisted ? "assisted" : "correct";
    if (!this.wrongCalled) {
      const r = onAnswer(run, this.q.id, result, this.g.rng);
      recordAnswer(profile, this.q.id, result, run.runNo);
      if (r.stars > 0) this.g.toast(`${ICON.star} +${r.stars}`);
      if (r.hintGained) { const got = r.hintGained; setTimeout(() => { this.g.toast(`连对啦！送你 ${HINT_INFO[got].icon} ${HINT_INFO[got].name}`); void say("v:streak"); }, 700); }
      this.g.hud.update();
    }
    this.g.save();
    if (this.counterTry && result === "correct") this.g.toast("完美反击！");
    if (this.multi) { await wait(300); await say(this.q.voice); }
    if (this.mistakes === this.qMistakes && this.alive) { await wait(150); await say(`v:yay${1 + Math.floor(this.g.rng() * 3)}`); } // 整题一次没错：夸一句
    await wait(400);
    if (this.queued) {
      this.bossHpNow -= this.weak && result === "correct" ? 2 : 1;
      this.updateBossHp();
      return this.nextBossQuestion();
    }
    this.phase = "busy";
    await new Promise<void>(r => this.g.world.defeat(r));
    this.g.world.clearDrops();
    this.g.world.cheer();
    await this.nextMonster();
  }

  private updateBossHp() { const k = `scaleX(${Math.max(0, this.bossHpNow / this.bossHpMax)})`; this.bossHp.querySelectorAll<HTMLElement>("b, i").forEach(e => { e.style.transform = k; }); }

  private finish() {
    if (!this.alive) return;
    this.phase = "done"; this.alive = false;
    this.g.hud.setHint(null);
    this.g.world.setPalPower(0);
    this.onEnd({ mistakes: this.mistakes });
  }

  // ---------- 伙伴 ----------
  /** 伙伴按钮：外圈金线是攒的力气，攒满了整个按钮亮起来一跳一跳 */
  private paintPal(gained = false) {
    const b = this.palBtn, p = this.pal;
    if (!b || !p) return;
    const full = palFull(p.awake), now = Math.min(full, this.g.run.pal ?? 0);
    b.style.setProperty("--k", (now / full).toFixed(3));
    b.classList.toggle("ready", now >= full);
    this.g.world.setPalPower(now / full);
    if (gained) bump(b, now >= full ? 1.15 : 1.06);
  }
  /** 刚攒满：第一次手指指着伙伴按钮教一下，以后只亮起来、响一声 */
  private palCall() {
    sfx("chime");
    if (this.g.tips.pal || !this.palBtn) return;
    this.g.tips.pal = true; this.g.saveTips();
    const r = this.palBtn.getBoundingClientRect();
    const p = this.g.toStage({ clientX: r.left + r.width / 2, clientY: r.bottom });
    const f = h("div", "tfinger pulse up", ICON.finger);
    f.style.transform = `translate(${p.x - 18}px, ${p.y - 6}px)`;
    this.root.append(f); enter(f.firstElementChild!, 0, 16);
    void say("v:pal-ready");
    setTimeout(() => void leave(f), 4500);
  }
  /** 叫伙伴出招：拼卡或划声调的时候都能叫，出招这一会儿先停一下手 */
  private summon() {
    const p = this.pal, b = this.palBtn;
    if (!p || !b) return;
    if (!palReady(this.g.run, p.awake)) { shake(b); this.g.toast(`${p.name}还在攒力气，拼对一个音攒一点`); return; }
    if ((this.phase !== "spell" && this.phase !== "tone") || this.teaching || this.palBusy) { shake(b); this.g.toast("等一下再叫它"); return; }
    this.palBusy = true;
    const fx = palUse(this.g.run, p.skill, this.g.rng);
    this.paintPal(); this.g.save();
    const was = this.phase; this.phase = "busy";
    clearTimeout(this.checkTimer);
    if (was === "tone") this.cancelStroke?.();
    this.endDrag()?.remove();
    sfx("chime"); void say("v:pal-go");
    this.g.world.palStrike(PAL_SKILL[p.skill].shout, () => {
      if (!this.alive) return;
      if (fx.armor) this.g.world.chip();
      this.distance = this.total; this.g.world.setApproach(this.distance, this.total); // 神兽被撞回原处
      this.g.hud.update();
      const what = fx.heart ? "回了一颗心" : fx.hint ? `送你 ${HINT_INFO[fx.hint].icon} ${HINT_INFO[fx.hint].name}` : fx.stars ? `${ICON.star} +${fx.stars}` : fx.armor && fx.guard ? "撞碎铜甲，石盾护着你" : fx.armor ? "撞碎一块铜甲！" : "石盾护着你，能挡一口";
      this.g.toast(`${p.name}：${what}`);
      setTimeout(() => {
        this.palBusy = false;
        if (!this.alive || this.phase !== "busy") return;
        this.phase = was;
        if (was === "spell") this.scheduleCheck(); // 叫伙伴前已经放满的格子，接着判
      }, 500);
    });
  }

  // ---------- 提示道具 ----------
  /** 用道具：用上了返回 true，用不了返回给孩子看的原因 */
  useHint(id: HintId): true | string {
    const syl = this.syls[this.si];
    if (!syl || this.teaching || (this.phase !== "spell" && this.phase !== "tone")) return "等一下再用";
    if ((id === "sweep" || id === "ghost") && this.phase !== "spell") return "拼卡片的时候才能用";
    if (id === "trace" && (this.pendingTrace || this.guide)) return "声调线已经画好啦";
    if (id === "sweep" && !this.cards.some(c => !c.used && !c.gone && !syl.parts.includes(c.text))) return "错卡已经扫光啦";
    const ghostAt = this.slots.findIndex((v, k) => v === null || v !== syl.parts[k]);
    if (id === "ghost" && ghostAt < 0) return "格子都放对啦";
    if (!useHint(this.g.run, id)) return "";
    this.assisted = true;
    sfx("chime");
    if (id === "slow") void this.slowRead();
    if (id === "sweep") {
      this.cards.filter(c => !c.used && !c.gone && !syl.parts.includes(c.text)).slice(0, 2).forEach((c, i) => { c.gone = true; c.el.classList.add("gone"); playKeep(c.el, [{ opacity: 1, translate: "0 0", rotate: "0deg" }, { opacity: 0, translate: "0 40px", rotate: "12deg" }], DUR.base, EASE.in, i * 60); });
    }
    if (id === "ghost") {
      const i = ghostAt;
      if (this.slots[i] !== null) { this.returnCard(this.slots[i]!, i); this.slots[i] = null; }
      this.ghostAt = i; this.paint();
      this.scheduleCheck(); // 拿掉了一张：满格的金边和待判定一起撤掉
    }
    if (id === "trace") {
      if (this.phase === "tone") this.showGuide();
      else { this.pendingTrace = true; this.g.toast(`${HINT_INFO.trace.icon} 划声调时会画出线`); }
    }
    return true;
  }

  private async slowRead() {
    const syl = this.syls[this.si];
    const last = syl.parts[syl.parts.length - 1];
    const mouth = h("div", "mouth", mouthSvg(syl.kind === "whole" ? syl.base.replace(/^(zh|ch|sh|[rzcsyw])/, "") : last));
    mouth.style.left = "598px"; mouth.style.top = "400px"; // 拼音格上方
    this.root.append(mouth); this.extras.push(mouth);
    const inSpell = () => this.phase === "spell";
    for (let i = 0; i < syl.parts.length; i++) {
      if (!this.alive) return;
      if (inSpell()) this.paint({ ...this.ghostState(), [i]: "hl" });
      if (hasVoice("p:" + syl.parts[i])) await say("p:" + syl.parts[i], 0.9); else await wait(400);
      await wait(250);
    }
    if (inSpell()) this.paint();
    await this.sayCurrent(0.85);
    setTimeout(() => void leave(mouth), 1500);
  }

  // ---------- 小效果 ----------
  private echo(text: string, grey: boolean) {
    const [x, y] = this.g.world.foeTopAnchor();
    const e = h("div", "echo" + (grey ? " grey" : ""), text);
    e.style.left = `${Math.min(1160, Math.max(120, x))}px`; e.style.top = `${Math.max(150, y - 70)}px`; // 用 left/top，transform 留给飘起动画
    this.root.append(e);
    setTimeout(() => e.remove(), 1700);
  }

  private clearExtras() { this.extras.forEach(e => e.remove()); this.extras = []; this.ghostAt = null; }

  private demoEl: HTMLElement | null = null;
  private async demoTap() {
    await wait(1800);
    if (!this.alive || this.phase !== "spell" || this.slots.some(s => s !== null)) return;
    const f = h("div", "demo-finger", ICON.finger);
    this.root.append(f); this.demoEl = f;
    // 手指从手牌那里往拼音格推，示意“把卡片放上去”；推 6 次或孩子动手就收起
    f.style.transform = "translate(560px, 560px)"; // 减少动态效果时手指就停在格子上
    play(f, [{ transform: "translate(620px, 700px)", opacity: 0 }, { transform: "translate(620px, 700px)", opacity: 1, offset: .1 }, { transform: "translate(560px, 560px)", opacity: 1, offset: .7 }, { transform: "translate(560px, 560px)", opacity: 0 }], DUR.page * 4, EASE.move, 0, 6).finished.then(() => this.hideDemo(), () => {});
  }
  private hideDemo() { if (this.demoEl) void leave(this.demoEl); this.demoEl = null; }

  /** 气泡、封印、血条跟着怪物走 */
  private track() {
    if (!this.alive) return;
    const w = this.g.world;
    const [bx] = w.foeAnchor(0.7);
    const bubX = Math.min(1100, Math.max(560, bx - 280)); // 气泡跟着怪物在它左边，高度固定在拼音格上方
    this.bubble.style.transform = `translate(${bubX}px, 196px)`;
    const [sx, sy] = w.foeTopAnchor();
    const top = Math.max(this.stripBottom, sy + 4); // 高大的神兽头顶会碰到句子条，血条一律放在句子条下面
    this.seals.style.transform = `translate(${sx - this.sealsW / 2}px, ${top}px)`;
    this.bossHp.style.transform = `translate(${sx - 110}px, ${top - 22}px)`;
    this.weakTag.style.transform = `translate(${sx - 120}px, ${top + 34}px)`;
    requestAnimationFrame(() => this.track());
  }
}
