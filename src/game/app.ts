// 游戏外壳：舞台缩放、存档、顶部状态、各个画面（首页、路线、宝箱、小游戏、火堆、结算、换礼物、字册）。
import itemsData from "../data/items.json";
import storyData from "../data/story.json";
import { pairsEvent, statueEvent } from "../core/events";
import { compose } from "../core/pinyin";
import { buy, loadProfile, saveProfile, SHOP } from "../core/progress";
import { makeRng, pick, shuffle } from "../core/rng";
import { palSkill, rankFor } from "../core/pal";
import { campHeal, chestChoices, endBattle, finishRun, moveTo, newRun, takeChoice, type RunState } from "../core/run";
import type { HintId, Item, MapNode, OutfitId, Profile, SceneId, Syllable } from "../core/types";
import { hasVoice, say, sfx, unlockAudio, wait } from "./audio";
import { Battle, sentenceQuestion, type PalInfo } from "./battle";
import { Tutorial } from "./tutorial";
import { bump, DUR, EASE, enter, installMotionVars, leave, play, pop, setShown, shake, tick } from "./motion";
import { picSvg } from "./pics";
import { BOON_INFO, h, HINT_INFO, ICON, NODE_INFO, PAL_SKILL, ruby } from "./ui";
import { SCENE_IDS, STAGE_H, STAGE_W, World } from "./world3d";

// NODE_KEY：进了还没打完的节点；PATH_KEY：这一局走过的节点；TIPS_KEY：教过的东西（新手关、道具）
// PAL_KEY：带着出战的伙伴；RANK_KEY：每只神兽打出过的最好星数（三颗星的伙伴觉醒）
const PROFILE_KEY = "pq-profile", RUN_KEY = "pq-run", NODE_KEY = "pq-node", PATH_KEY = "pq-path", TIPS_KEY = "pq-tips", STORY_KEY = "pq-story", BEAST_KEY = "pq-beasts", PAL_KEY = "pq-pal", RANK_KEY = "pq-rank";

// 冒险故事（Gemini 写的《山海寻字记》，tools/story.py 整理）
interface StorySentence { text: string; targets: number[]; pinyin: string[] }
interface StoryEnemy { id: string; title: string; titlePy: string; name: string; namePy: string; boss: boolean; says: string; defeat: string; defeatPy: string; sentences: StorySentence[] }
interface StoryChapter { id: string; title: string; titlePy: string; intro: string; outro: string; enemies: StoryEnemy[] }
const STORY = storyData as { hero: string; chapters: StoryChapter[]; ending: string };
const store = {
  get(k: string) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k: string, v: string) { try { localStorage.setItem(k, v); } catch { /* 存不了就算了 */ } },
  del(k: string) { try { localStorage.removeItem(k); } catch { /* 同上 */ } },
};

class Hud {
  root = h("div", "hud");
  private hearts = h("div", "pill hearts");
  private stars = h("div", "pill stars");
  private boons = h("div", "boons");
  private route = h("div", "pill route");
  private right = h("div", "hud-right");
  private streak = h("div", "streak");
  private items = h("div", "items");
  /** 用道具：用上了返回 true，用不了返回原因（空字符串 = 只介绍道具） */
  private onHint: ((id: HintId) => true | string) | null = null;
  /** 上一次显示的数值：只给变了的那一格做动画（丢心、回心、星星滚动、新道具） */
  private prev: { hearts: number; max: number; stars: number; boons: number; streak: number; need: number; hints: (HintId | undefined)[] } | null = null;
  constructor(private g: Game) {
    const left = h("div", "hud-left"); left.append(this.hearts, this.stars, this.boons);
    this.right.append(this.streak, this.items);
    this.root.append(left, this.route, this.right);
    this.root.hidden = true;
  }
  /** 顶部状态栏从上方淡入、往上淡出；藏起来以后下次出现不再补播变化 */
  show(v: boolean) { setShown(this.root, v, -10); if (!v) this.prev = null; }
  /** 战斗里才能用道具；其他画面道具按钮变暗 */
  setHint(fn: ((id: HintId) => true | string) | null) { this.onHint = fn; this.items.classList.toggle("off", !fn); }
  update() {
    const r = this.g.run, p = this.prev;
    // 心：数量没变就只换状态；丢的那颗缩一下、整排晃一下，回来的那颗弹出来
    if (!p || p.max !== r.maxHearts) this.hearts.innerHTML = Array.from({ length: r.maxHearts }, () => `<i>${ICON.heart}</i>`).join("");
    [...this.hearts.children].forEach((el, i) => {
      el.classList.toggle("off", i >= r.hearts);
      if (p && p.max === r.maxHearts && i >= r.hearts && i < p.hearts) { play(el, [{ transform: "scale(1.35)" }, { transform: "none" }], DUR.base, EASE.pop); shake(this.hearts); }
      if (p && p.max === r.maxHearts && i < r.hearts && i >= p.hearts) pop(el, .4);
    });
    this.hearts.setAttribute("aria-label", `还剩 ${r.hearts} 颗心`);
    if (!p) this.stars.innerHTML = `${ICON.star}<span>${r.stars}</span>`;
    else if (p.stars !== r.stars) tick(this.stars.querySelector("span")!, r.stars);
    this.boons.innerHTML = r.boons.map(b => `<i title="${BOON_INFO[b].name}" class="${b === "shield" && r.shieldUsed ? "used" : ""}">${BOON_INFO[b].icon}</i>`).join("");
    if (p && r.boons.length > p.boons) pop(this.boons.lastElementChild!);
    this.route.innerHTML = Array.from({ length: 8 }, (_, i) => `${i ? '<i class="l"></i>' : ""}<i class="n${i + 1 < r.layer ? " done" : i + 1 === r.layer ? " now" : i === 7 ? " boss" : ""}"></i>`).join("");
    this.route.setAttribute("aria-label", `第 ${Math.max(1, r.layer)} 站，共 8 站`);
    this.route.hidden = this.g.inStory; // 冒险故事里没有路线图
    const need = r.boons.includes("wick") ? 2 : 3;
    if (!p || p.need !== need) this.streak.innerHTML = "<i></i>".repeat(need);
    [...this.streak.children].forEach((el, i) => { const on = i < r.streak; if (p && on && !el.classList.contains("on")) pop(el, .3); el.classList.toggle("on", on); });
    this.streak.hidden = r.hints.length >= r.hintCap;
    // 道具格：没变的按钮原样留着（孩子可能正按着它），只换变了的格子
    const gained = p && r.hints.length > p.hints.filter(Boolean).length ? r.hints.length - 1 : -1;
    for (let i = 0; i < r.hintCap; i++) {
      const id = r.hints[i];
      const old = this.items.children[i] as HTMLButtonElement | undefined;
      if (old && old.dataset.id === (id ?? "")) continue;
      const b = h("button", "it" + (id ? "" : " empty"));
      b.dataset.id = id ?? "";
      if (id) {
        b.innerHTML = HINT_INFO[id].icon; b.setAttribute("aria-label", HINT_INFO[id].name);
        b.addEventListener("click", () => {
          const why = this.onHint ? this.onHint(id) : "打怪的时候才能用";
          if (why === true) this.update();
          else { shake(b); this.g.toast(`${HINT_INFO[id].icon} ${HINT_INFO[id].name}：${why || HINT_INFO[id].desc}`); }
        });
      } else b.disabled = true;
      if (old) old.replaceWith(b); else this.items.append(b);
      // 新得到的道具弹出来；用掉以后后面的道具从右边挪过来、空格淡入
      if (p) { if (i === gained) pop(b, .3); else play(b, [{ opacity: 0, translate: "24px 0" }, { opacity: 1, translate: "0 0" }], DUR.base); }
    }
    while (this.items.children.length > r.hintCap) this.items.lastElementChild!.remove();
    this.prev = { hearts: r.hearts, max: r.maxHearts, stars: r.stars, boons: r.boons.length, streak: r.streak, need, hints: Array.from({ length: r.hintCap }, (_, i) => r.hints[i]) };
  }
}

export class Game {
  readonly items: Item[];
  profile: Profile;
  run!: RunState;
  rng = makeRng(Date.now() % 2147483647);
  world: World;
  hud: Hud;
  screen: HTMLDivElement;
  scale = 1;
  private stage: HTMLDivElement;
  private battle: Battle | null = null;
  private path: string[] = [];
  private collectedAtStart = 0;
  private tutorial: Tutorial | null = null;
  /** 教过的东西：tutorial = 新手关走完或跳过，hint = 第一场战斗里教过道具，pal = 第一次攒满时教过叫伙伴 */
  tips: { tutorial?: boolean; hint?: boolean; pal?: boolean } = (() => { try { return JSON.parse(store.get(TIPS_KEY) ?? "{}"); } catch { return {}; } })();
  saveTips() { store.set(TIPS_KEY, JSON.stringify(this.tips)); }

  constructor(root: HTMLElement) {
    this.items = (itemsData as Item[]).filter(i => hasVoice("i:" + i.id)); // 读音没核对通过的题不出、不进字册
    this.profile = loadProfile(store.get(PROFILE_KEY));
    installMotionVars();
    root.innerHTML = `<div id="vp"><div id="stage"><canvas id="gl" width="${STAGE_W}" height="${STAGE_H}" aria-label="战斗场景"></canvas>
      <div id="screen"></div></div></div><div class="rotate"><div><svg viewBox="0 0 64 64" width="96" height="96" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><rect x="20" y="6" width="24" height="40" rx="4"/><path d="M10 54c10 6 34 6 44 0M48 50l6 4-4 6"/></svg><p>横过来玩</p></div></div>`;
    this.stage = root.querySelector("#stage")!;
    this.screen = root.querySelector("#screen")!;
    this.world = new World(root.querySelector("#gl")!);
    this.world.setOutfit(this.profile.meta.outfit);
    this.world.setPal(this.palId()); // 伙伴一直跟在小乐身后（首页、路线图、战斗里都在）
    this.world.start();
    this.hud = new Hud(this);
    this.stage.append(this.hud.root);
    const fit = () => {
      const s = Math.min(innerWidth / STAGE_W, innerHeight / STAGE_H);
      this.scale = s; this.ox = (innerWidth - STAGE_W * s) / 2; this.oy = (innerHeight - STAGE_H * s) / 2;
      this.stage.style.transform = `translate(${this.ox}px, ${this.oy}px) scale(${s})`;
    };
    addEventListener("resize", fit); fit();
    document.addEventListener("pointerdown", () => unlockAudio(), { capture: true });
    this.home();
  }

  /** 屏幕坐标 → 舞台坐标（舞台原点在缩放时算好，拖动时不用每次去量布局） */
  private ox = 0; private oy = 0;
  toStage(e: { clientX: number; clientY: number }) {
    return { x: (e.clientX - this.ox) / this.scale, y: (e.clientY - this.oy) / this.scale };
  }

  save() {
    store.set(PROFILE_KEY, saveProfile(this.profile));
    // 冒险里的“局”只活在这一章，不写进闯关的存档（不然“继续闯关”会接到冒险的进度）
    if (this.run && !this.run.over && !this.storyRun) { store.set(RUN_KEY, JSON.stringify(this.run)); store.set(PATH_KEY, JSON.stringify(this.path)); }
  }

  private toasts = h("div", "toast");
  toast(html: string) {
    if (!this.toasts.isConnected) this.stage.append(this.toasts);
    const t = h("span", "", html);
    this.toasts.append(t);
    setTimeout(() => {
      // 上面那条走了，下面的平滑地补上来，不是一下跳上去
      const rest = [...this.toasts.children].filter(x => x !== t) as HTMLElement[];
      const before = rest.map(x => x.offsetTop);
      t.remove();
      rest.forEach((x, i) => { const d = before[i] - x.offsetTop; if (d) play(x, [{ transform: `translateY(${d}px)` }, { transform: "none" }], DUR.base); });
    }, 1900);
  }

  /**
   * 换画面：旧画面原地淡出，新画面淡入并稍微升起。view 是画面名字：
   * 同一个画面里刷新（换礼物买了东西、图鉴换一只）不做整页动画，由调用方只动变了的地方。
   * 动画进行中又换画面也能接上：正在淡出的旧层继续淡完，正在升起的新内容从当前透明度开始淡出。
   */
  private view = "";
  /** 每换一次画面加一；延时要进下一个画面的地方先记下它，到时候对不上就说明孩子已经去别处了 */
  nav = 0;
  present(view: string, ...els: HTMLElement[]) {
    const same = view === this.view && this.screen.childElementCount > 0;
    this.view = view; this.nav++;
    if (same) { this.screen.replaceChildren(...els); return; }
    if (this.screen.childElementCount) {
      const old = h("div", "leaving");
      old.inert = true;
      old.append(...this.screen.childNodes);
      this.stage.insertBefore(old, this.screen);
      void leave(old, DUR.quick);
    }
    this.screen.replaceChildren(...els);
    els.forEach((el, i) => enter(el, DUR.press + 40 * Math.min(i, 3), 14, DUR.page));
  }
  private show(view: string, ...els: HTMLElement[]) { this.battle?.destroy(); this.battle = null; this.tutorial?.destroy(); this.tutorial = null; this.hud.setHint(null); this.present(view, ...els); }
  /** 点一下就锁住，防止孩子连点 */
  private once(b: HTMLButtonElement, fn: () => void) { b.addEventListener("click", () => { if (b.dataset.done) return; b.dataset.done = "1"; fn(); }); }

  // ---------- 首页 ----------
  home() {
    this.hud.show(false);
    this.world.setScene("c1"); this.world.setMonster(null);
    const title = h("div", "home-title", `<h1>拼音闯关</h1><div class="seal">山海寻字记</div>`);
    const saved = store.get(RUN_KEY);
    const adv = h("button", "btn primary", `${ICON.play}<span>冒险</span>`);
    adv.addEventListener("click", () => { void tryFullscreen(); if (!this.tips.tutorial) return this.learn(() => this.chapters()); this.chapters(); });
    const go = h("button", "btn", `${ICON.play}<span>${saved ? "继续闯关" : "闯关"}</span>`);
    go.addEventListener("click", () => {
      void tryFullscreen();
      if (saved) {
        try {
          this.chapter = null; this.storyRun = false;
          this.run = JSON.parse(saved) as RunState;
          this.run.pal ??= 0; this.run.palGuard ??= 0; // 旧存档里没有伙伴
          this.run.map.scenes = this.run.map.scenes.map(s => SCENE_IDS.includes(s) ? s : "c2"); // 旧版存档里的水墨场景
          this.rng = makeRng(this.run.seed + this.run.layer * 7919 + 1);
          try { this.path = JSON.parse(store.get(PATH_KEY) ?? "[]") as string[]; } catch { this.path = []; }
          this.collectedAtStart = this.profile.collected.length;
          return this.resume();
        } catch { store.del(RUN_KEY); }
      }
      if (!this.tips.tutorial) return this.learn(() => this.startRun());
      this.startRun();
    });
    const actions = h("div", "home-actions"); actions.append(adv, go);
    const shop = h("button", "btn", `${ICON.star}<span>换礼物</span>`); shop.addEventListener("click", () => this.shop());
    const book = h("button", "btn", `${BOOK_ICON}<span>字册</span>`); book.addEventListener("click", () => this.book());
    actions.append(shop, book);
    const how = h("button", "btn small howto", `${ICON.finger}<span>怎么玩</span>`); how.addEventListener("click", () => { void tryFullscreen(); this.learn(() => this.home()); });
    const els: HTMLElement[] = [title, actions, how, h("div", "pill stars home-stars", `${ICON.star}<span>${this.profile.stars}</span>`)];
    if (saved) {
      // 从头玩要点两次，免得孩子误点把这一局清掉
      const fresh = h("button", "btn small fresh", "从头玩");
      fresh.addEventListener("click", () => {
        if (!fresh.classList.contains("sure")) {
          fresh.classList.add("sure"); fresh.textContent = "再点一次就从头开始"; bump(fresh, 1.08); sfx("nope");
          setTimeout(() => { fresh.classList.remove("sure"); fresh.textContent = "从头玩"; }, 4000); // 几秒不点第二下就恢复原样
          return;
        }
        store.del(RUN_KEY); store.del(NODE_KEY); store.del(PATH_KEY); this.startRun();
      });
      els.push(fresh);
    }
    this.show("home", ...els);
  }

  /** 新手关；走完或跳过都记下来，以后不再自动出现 */
  private learn(next: () => void) {
    this.show("tutorial-in");
    this.hud.show(false);
    this.tutorial = new Tutorial(this, () => { this.tutorial = null; this.tips.tutorial = true; this.saveTips(); next(); });
  }

  /** 第一场战斗里，手指指着道具按钮教一次 */
  teachHint(): boolean {
    if (this.tips.hint || !this.run.hints.length) return false;
    const btn = this.hud.root.querySelector<HTMLElement>(".items .it:not(.empty)");
    if (!btn) return false;
    this.tips.hint = true; this.saveTips();
    const r = btn.getBoundingClientRect();
    const p = this.toStage({ clientX: r.left + r.width / 2, clientY: r.bottom });
    const f = h("div", "tfinger pulse up", ICON.finger);
    f.style.transform = `translate(${p.x - 18}px, ${p.y}px)`;
    this.stage.append(f);
    enter(f.firstElementChild!, 0, 16);
    btn.classList.add("glow");
    void say("v:t-hint");
    setTimeout(() => { void leave(f); btn.classList.remove("glow"); }, 4500);
    return true;
  }

  /** 现在这一局是冒险里开的（只活在那一章，不写进闯关存档） */
  private storyRun = false;
  private startRun() {
    this.chapter = null; this.storyRun = false;
    const seed = (Date.now() % 2147483646) + 1;
    this.run = newRun(this.profile, seed);
    this.rng = makeRng(seed + 17);
    this.path = [];
    this.collectedAtStart = this.profile.collected.length;
    this.save();
    this.map();
  }

  /** 继续上次的局：上次进了没打完的节点，重新进；否则回路线图 */
  private resume() {
    const pending = store.get(NODE_KEY);
    const node = pending && pending === this.run.nodeId ? this.run.map.layers[this.run.layer - 1]?.find(n => n.id === pending) : undefined;
    if (node) return this.open(node);
    this.map();
  }

  // ---------- 路线图 ----------
  map() {
    store.del(NODE_KEY);
    const run = this.run;
    this.hud.show(true); this.hud.update();
    this.world.setScene(run.map.scenes[Math.min(run.layer, 7)]); this.world.setMonster(null);
    const wrap = h("div", "panel mapwrap", `<h2>选下一站，点亮着的</h2>`);
    const grid = h("div", "mapgrid");
    const W = 1088, H = 440;
    const pos = (n: MapNode) => [40 + (n.layer - 1) * ((W - 80) / 7), 40 + n.lane * ((H - 80) / 2)] as const;
    const current = run.nodeId ? run.map.layers[run.layer - 1].find(n => n.id === run.nodeId) : null;
    const reachable = new Set(current ? current.next : run.map.layers[0].map(n => n.id));
    const walked = new Set(this.path.slice(1).map((id, i) => `${this.path[i]}>${id}`));
    let edges = "";
    for (const layer of run.map.layers) for (const n of layer) for (const nx of n.next) {
      const m = run.map.layers[n.layer].find(k => k.id === nx)!;
      const [x1, y1] = pos(n), [x2, y2] = pos(m);
      edges += `<path class="${walked.has(`${n.id}>${nx}`) ? "walked" : ""}" d="M${x1} ${y1} L${x2} ${y2}"/>`;
    }
    grid.innerHTML = `<svg class="edges" viewBox="0 0 ${W} ${H}">${edges}</svg>`;
    let going = false;
    const hat = h("div", "hatmark", ICON.kid);
    // 选了一站：小人沿路走过去，到了再进去（点了别的站不再理会）
    const go = (n: MapNode, b: HTMLButtonElement) => {
      if (going) return; going = true;
      b.classList.add("went");
      grid.querySelectorAll(".node.can").forEach(x => x.classList.remove("can"));
      const [x, y] = pos(n);
      if (current) {
        const [x0, y0] = pos(current);
        hat.style.left = `${x}px`; hat.style.top = `${y}px`;
        play(hat, [{ transform: `translate(${x0 - x}px, ${y0 - y}px)` }, { transform: "none" }], DUR.page, EASE.move);
      } else { hat.style.left = `${x}px`; hat.style.top = `${y}px`; grid.append(hat); pop(hat, .4); }
      const nav = this.nav;
      setTimeout(() => { if (this.nav === nav) this.enter(n); }, DUR.page + DUR.press);
    };
    for (const layer of run.map.layers) for (const n of layer) {
      const [x, y] = pos(n);
      const can = reachable.has(n.id);
      const b = h("button", "node" + (n.layer < run.layer ? " past" : "") + (n.id === run.nodeId ? " here" : "") + (can ? " can" : n.layer > run.layer ? " locked" : ""), NODE_INFO[n.type].icon + `<span class="lbl">${NODE_INFO[n.type].name}</span>`);
      b.style.left = `${x}px`; b.style.top = `${y}px`;
      b.setAttribute("aria-label", NODE_INFO[n.type].name);
      if (can) b.addEventListener("click", () => go(n, b)); else b.disabled = true;
      grid.append(b);
    }
    if (current) { const [x, y] = pos(current); hat.style.left = `${x}px`; hat.style.top = `${y}px`; grid.append(hat); }
    wrap.append(grid);
    const home = h("button", "btn small homebtn", `${ICON.home}<span>回首页</span>`); home.addEventListener("click", () => this.home());
    this.show("map", wrap, home);
    if (this.profile.runsCompleted === 0 && run.layer <= 1) void say("v:map");
  }

  private enter(n: MapNode) {
    if (!moveTo(this.run, n.id)) return;
    sfx("step");
    this.path.push(n.id);
    store.set(NODE_KEY, n.id);
    this.save();
    this.open(n);
  }

  private open(n: MapNode) {
    this.hud.show(true); this.hud.update();
    this.world.setScene(this.run.map.scenes[n.layer - 1]);
    switch (n.type) {
      case "battle": case "elite": case "boss": return this.fight(n.type);
      case "chest": return this.chest(false);
      case "event": return this.rng() < 0.5 ? this.statue() : this.pairs();
      case "camp": return this.camp();
    }
  }

  private fight(kind: "battle" | "elite" | "boss") {
    this.show("fight-in");
    this.battle = new Battle(this, kind, () => {
      this.battle = null;
      endBattle(this.run, kind);
      this.hud.update(); this.save();
      if (kind === "boss") return this.result(true);
      if (kind === "elite") return this.chest(true);
      this.toast(`${ICON.star} +2 打赢啦！`);
      const nav = this.nav;
      setTimeout(() => { if (this.nav === nav) this.map(); }, 1100);
    });
  }

  runLost() { if (this.chapter) this.chapterLost(); else this.result(false); }

  // ---------- 冒险故事 ----------
  private chapter: StoryChapter | null = null;
  get inStory() { return !!this.chapter; }
  private storyDone(): string[] { try { return JSON.parse(store.get(STORY_KEY) ?? "[]") as string[]; } catch { return []; } }
  /** 净化过的神兽（敌人编号），收进神兽图鉴 */
  private beasts(): string[] { try { return JSON.parse(store.get(BEAST_KEY) ?? "[]") as string[]; } catch { return []; } }
  /** 每只神兽打出过的最好星数 */
  private ranks(): Record<string, number> { try { const r = JSON.parse(store.get(RANK_KEY) ?? "{}"); return r && typeof r === "object" ? r as Record<string, number> : {}; } catch { return {}; } }
  /** 带着出战的伙伴（必须是净化过的；没选过就带第一只，老存档也马上能用上） */
  private palId(): string | null { const id = store.get(PAL_KEY), got = this.beasts(); return id && got.includes(id) ? id : got[0] ?? null; }
  private setPal(id: string) { store.set(PAL_KEY, id); this.world.setPal(id); }
  private foeById(id: string) { for (const c of STORY.chapters) for (const e of c.enemies) if (e.id === id) return { c, e }; return null; }
  palInfo(): PalInfo | null {
    const id = this.palId(), f = id ? this.foeById(id) : null;
    return f ? { id: f.e.id, name: f.e.name, namePy: f.e.namePy, skill: palSkill(f.e.title, f.e.boss), awake: this.ranks()[f.e.id] === 3 } : null;
  }

  /** 选章节：按顺序解锁 */
  chapters() {
    this.chapter = null;
    this.hud.show(false);
    this.world.setScene("c1"); this.world.setMonster(null);
    const done = new Set(this.storyDone());
    const panel = h("div", "panel chapters", `<h2>${ruby("山海寻字记", "shān hǎi xún zì jì")}</h2>`);
    const row = h("div", "chapter-row");
    const rank = this.ranks();
    STORY.chapters.forEach((c, i) => {
      const open = i === 0 || done.has(STORY.chapters[i - 1].id);
      // 每只神兽一颗菱形，按打出过的最好星数点亮；右下角是这一章拿到的星星（满分十二颗）
      const got = c.enemies.reduce((n, e) => n + (rank[e.id] ?? 0), 0);
      const b = h("button", "chapter" + (open ? "" : " locked") + (done.has(c.id) ? " done" : ""), `<span class="pic" style="background-image:url(${import.meta.env.BASE_URL}bg/${c.id}.jpg)"></span><span class="no">第 ${i + 1} 章</span><b>${ruby(c.title, c.titlePy)}</b><span class="foes">${c.enemies.map(e => `<i title="${e.name}" class="${e.boss ? "boss" : ""} r${rank[e.id] ?? 0}"></i>`).join("")}</span>${got ? `<span class="ok${got === c.enemies.length * 3 ? " full" : ""}">${ICON.star}${got}/${c.enemies.length * 3}</span>` : done.has(c.id) ? `<span class="ok">${ICON.star}</span>` : ""}`);
      if (open) this.once(b, () => this.playChapter(c)); else b.disabled = true;
      row.append(b);
    });
    const got = this.beasts().length, all = STORY.chapters.reduce((n, c) => n + c.enemies.length, 0);
    const book = h("button", "btn small beast-btn", `${BOOK_ICON}<span>${ruby("神兽图鉴", "shén shòu tú jiàn")} ${got} / ${all}</span>`); book.addEventListener("click", () => this.bestiary());
    const foot = h("div", "chapter-foot"); foot.append(book);
    const pal = this.palInfo();
    if (pal) {
      // 现在带着谁：点开图鉴就能换
      const chip = h("button", "btn small pal-chip", `<span class="ic">${PAL_SKILL[pal.skill].icon}</span><span>${ruby("伙伴", "huǒ bàn")}·${ruby(pal.name, pal.namePy)}${pal.awake ? `<em>${ruby("觉醒", "jué xǐng")}</em>` : ""}</span>`);
      chip.addEventListener("click", () => this.bestiary(pal.id)); foot.append(chip);
    }
    panel.append(row, foot);
    const back = h("button", "btn small back", `${ICON.back}<span>回去</span>`); back.addEventListener("click", () => this.home());
    this.show("chapters", back, panel);
  }

  /** 神兽图鉴：净化过的神兽可以点开看 3D 模型和来历，没净化的只显示剪影。换一只时只换模型和右边的介绍 */
  private bestiary(start?: string) {
    const got = new Set(this.beasts());
    const rank = this.ranks();
    const all = STORY.chapters.flatMap(c => c.enemies.map(e => ({ c, e })));
    const list = h("div", "panel beast-list", `<h2>${ruby("神兽图鉴", "shén shòu tú jiàn")}</h2>`);
    const grid = h("div", "beast-grid");
    const info = h("div", "panel beast-info");
    const btns = new Map<string, HTMLButtonElement>();
    const select = (cur: { c: StoryChapter; e: StoryEnemy } | null, first = false) => {
      btns.forEach((b, id) => b.classList.toggle("on", id === cur?.e.id));
      this.world.setScene((cur?.c.id ?? "c1") as SceneId);
      this.world.showcase(cur?.e.id ?? null);
      info.innerHTML = cur
        ? `<span class="title">${cur.e.boss ? ruby("镇守神兽", "zhèn shǒu shén shòu") : ruby("山海神兽", "shān hǎi shén shòu")} · ${ruby(cur.c.title, cur.c.titlePy)}</span><b>${ruby(cur.e.title, cur.e.titlePy)}·${ruby(cur.e.name, cur.e.namePy)}</b>${palBlock(cur.e)}<p>${ruby(cur.e.defeat, cur.e.defeatPy)}</p>`
        : `<b>${ruby("还没有神兽", "hái méi yǒu shén shòu")}</b><p>${ruby("去冒险里净化失控的神兽，它们会来到这里", "qù mào xiǎn lǐ jìng huà shī kòng de shén shòu tā men huì lái dào zhè lǐ")}</p>`;
      if (cur) {
        // 带它出战：换伙伴就在这里
        const take = h("button", "btn small take", "");
        const paint = () => { const on = this.palId() === cur.e.id; take.classList.toggle("primary", !on); take.disabled = on; take.innerHTML = on ? `${ICON.star}<span>${ruby("出战中", "chū zhàn zhōng")}</span>` : `${ICON.play}<span>${ruby("带它出战", "dài tā chū zhàn")}</span>`; };
        take.addEventListener("click", () => { this.setPal(cur.e.id); sfx("chime"); paint(); bump(take, 1.08); this.toast(`${cur.e.name} 跟你出发啦`); void say("v:pal-take"); });
        paint();
        info.querySelector(".skill")!.after(take);
      }
      if (!first) [...info.children].forEach((el, i) => enter(el, 30 * i, 6, DUR.base));
    };
    for (const c of STORY.chapters) {
      grid.append(h("span", "beast-ch", ruby(c.title, c.titlePy)));
      for (const e of c.enemies) {
        const has = got.has(e.id);
        const b = h("button", "beast" + (has ? "" : " locked") + (e.boss ? " boss" : "") + (rank[e.id] === 3 ? " awake" : ""), `<b>${has ? ruby(e.name, e.namePy) : "？"}</b>`);
        if (has) { btns.set(e.id, b); b.addEventListener("click", () => { if (!b.classList.contains("on")) select({ c, e }); }); } else b.disabled = true;
        grid.append(b);
      }
    }
    list.append(grid);
    // 星数和本事：没打满三颗星的提示还差几颗
    const palBlock = (e: StoryEnemy) => {
      const sk = PAL_SKILL[palSkill(e.title, e.boss)], r = rank[e.id] ?? 0;
      const stars = `<span class="rank">${[1, 2, 3].map(i => `<i class="${i <= r ? "on" : ""}">${ICON.star}</i>`).join("")}</span>`;
      return `<div class="skill"><span class="ic">${sk.icon}</span><span>${ruby(sk.name, sk.namePy)}：${ruby(sk.desc, sk.descPy)}</span>${stars}${r === 3 ? `<em>${ruby("已觉醒", "yǐ jué xǐng")}</em>` : ""}</div>`;
    };
    select(all.find(x => x.e.id === start && got.has(x.e.id)) ?? all.find(x => got.has(x.e.id)) ?? null, true);
    const back = h("button", "btn small back", `${ICON.back}<span>回去</span>`); back.addEventListener("click", () => { this.world.showcase(null); this.chapters(); });
    this.show("bestiary", back, list, info);
  }

  private async playChapter(c: StoryChapter) {
    this.chapter = c;
    const seed = (Date.now() % 2147483646) + 1;
    this.run = newRun(this.profile, seed); this.rng = makeRng(seed + 31); this.storyRun = true;
    this.collectedAtStart = this.profile.collected.length;
    this.world.setScene(c.id as SceneId);
    await this.narrate(ruby(c.title, c.titlePy), c.intro, `n:${c.id}-intro`);
    for (const [i, e] of c.enemies.entries()) {
      if (this.chapter !== c) return;
      await this.enemyIntro(e);
      const won = await this.storyFight(e, i > 0);
      if (!won) return;
    }
    const done = new Set(this.storyDone()); done.add(c.id); store.set(STORY_KEY, JSON.stringify([...done]));
    finishRun(this.profile, this.run); this.save();
    this.world.cheer();
    await this.narrate(ruby(c.title, c.titlePy), c.outro, `n:${c.id}-outro`, `${ICON.star}+${this.run.stars}`);
    if (c === STORY.chapters[STORY.chapters.length - 1]) await this.narrate(ruby("大结局", "dà jié jú"), STORY.ending, "");
    this.chapters();
  }

  /** 旁白：一段话配朗读，点“继续”往下走 */
  private narrate(title: string, text: string, voice: string, extra = ""): Promise<void> {
    return new Promise(resolve => {
      this.hud.show(false);
      this.world.setMonster(null);
      const card = h("div", "panel narration", `<h2>${title}</h2>${extra ? `<div class="bigstars">${extra}</div>` : ""}<p>${text.replace(/\n/g, "<br>")}</p>`);
      const row = h("div", "row");
      if (voice && hasVoice(voice)) { const again = h("button", "btn small", `${ICON.speaker}<span>再听一遍</span>`); again.addEventListener("click", () => void say(voice)); row.append(again); }
      const next = h("button", "btn primary", `${ICON.play}<span>继续</span>`); this.once(next, () => resolve());
      row.append(next); card.append(row);
      this.show(`narration:${voice || title}`, card);
      if (voice) void say(voice);
    });
  }

  /** 敌人登场：名字、口头禅 */
  private async enemyIntro(e: StoryEnemy) {
    this.hud.show(true); this.hud.update();
    this.world.setMonster(e.id);
    const card = h("div", "foe-card" + (e.boss ? " boss" : ""), `<span class="title">${e.boss ? ruby("镇守神兽", "zhèn shǒu shén shòu") : ruby("失控神兽", "shī kòng shén shòu")}</span><b>${ruby(e.title, e.titlePy)}·${ruby(e.name, e.namePy)}</b><p>“${e.says}”</p>`);
    this.show(`foe:${e.id}`, card);
    sfx("step");
    await wait(500);
    if (hasVoice(`n:${e.id}-says`)) await say(`n:${e.id}-says`); else await wait(1500);
    await wait(500);
  }

  /** mischief：这只神兽会用黑雾捣乱（每章第一只不会） */
  private storyFight(e: StoryEnemy, mischief: boolean): Promise<boolean> {
    const picks = e.boss ? e.sentences : shuffle(this.rng, e.sentences).slice(0, 2);
    const questions = picks.map(s => sentenceQuestion(`${e.id}-${e.sentences.indexOf(s)}`, s.text, s.targets, s.pinyin));
    return new Promise(resolve => {
      this.show("fight-in");
      this.hud.show(true); this.hud.update();
      this.storyResolve = resolve;
      this.battle = new Battle(this, e.boss ? "boss" : "battle", r => {
        this.battle = null; this.storyResolve = null;
        const fresh = !this.beasts().includes(e.id), hadPal = !!this.palId();
        this.addBeast(e.id);
        endBattle(this.run, e.boss ? "elite" : "battle"); this.hud.update(); this.save();
        const ranks = this.ranks(), before = ranks[e.id] ?? 0, stars = rankFor(r.mistakes);
        if (stars > before) { ranks[e.id] = stars; store.set(RANK_KEY, JSON.stringify(ranks)); }
        void this.winCard(e, stars, before, fresh, hadPal).then(() => resolve(true));
      }, { kind: e.boss ? "ding" : "blob", model: e.id, questions, mischief });
    });
  }
  private storyResolve: ((won: boolean) => void) | null = null;

  /**
   * 净化一只神兽后的结算：星星一颗颗亮起来；第一次净化的神兽成为伙伴（还没有伙伴就直接带上），
   * 第一次拿满三颗星的伙伴觉醒。点“继续”接着走。
   */
  private winCard(e: StoryEnemy, stars: 1 | 2 | 3, before: number, fresh: boolean, hadPal: boolean): Promise<void> {
    return new Promise(resolve => {
      const sk = PAL_SKILL[palSkill(e.title, e.boss)];
      if (fresh && !hadPal) this.setPal(e.id); // 第一只净化的神兽直接带上
      const awoke = stars === 3 && before < 3;
      const card = h("div", "panel center-card wincard", `<span class="title">${ruby("净化成功", "jìng huà chéng gōng")}</span><h2>${ruby(e.name, e.namePy)}</h2>
        <div class="rank big">${[1, 2, 3].map(() => `<i>${ICON.star}</i>`).join("")}</div>`);
      if (fresh) card.append(h("div", "newpal", `<span class="ic">${sk.icon}</span><p>${ruby(`${e.name}成了你的伙伴`, `${e.namePy} chéng le nǐ de huǒ bàn`)}<br><small>${ruby(sk.name, sk.namePy)}：${ruby(sk.desc, sk.descPy)}${hadPal ? "" : ` · ${ruby("跟你一起出发", "gēn nǐ yì qǐ chū fā")}`}</small></p>`));
      if (awoke) card.append(h("div", "awoke", `<span>${ruby(`${e.name}觉醒了`, `${e.namePy} jué xǐng le`)}</span><small>${ruby("当伙伴时，少攒一点力气就能出招", "dāng huǒ bàn shí shǎo zǎn yì diǎn lì qì jiù néng chū zhāo")}</small>`));
      else if (stars < 3) card.append(h("p", "tip3", `${ruby("一次都不错，就能拿三颗星", "yí cì dōu bú cuò jiù néng ná sān kē xīng")}`));
      const row = h("div", "row");
      if (hadPal && this.palId() !== e.id) {
        const take = h("button", "btn", `${sk.icon}<span>${ruby("带它出战", "dài tā chū zhàn")}</span>`);
        this.once(take, () => { this.setPal(e.id); sfx("chime"); take.innerHTML = `${ICON.star}<span>${ruby("出战中", "chū zhàn zhōng")}</span>`; bump(take, 1.08); });
        row.append(take);
      }
      const next = h("button", "btn primary", `${ICON.play}<span>继续</span>`); this.once(next, () => resolve());
      row.append(next); card.append(row);
      this.show(`win:${e.id}`, card);
      const nav = this.nav;
      // 星星一颗颗亮起来，拿到几颗亮几颗
      const slots = [...card.querySelectorAll<HTMLElement>(".rank.big i")];
      slots.forEach((el, i) => setTimeout(() => { if (this.nav !== nav || i >= stars) return; el.classList.add("on"); pop(el, .5); sfx(i === 2 ? "chime" : "coin"); }, DUR.page + 260 * i));
      void (async () => {
        await wait(DUR.page + 260 * stars + 200);
        if (this.nav !== nav) return;
        await say(`v:star${stars}`);
        if (this.nav !== nav) return;
        if (fresh) await say("v:pal-new");
        else if (awoke) await say("v:pal-awake");
      })();
    });
  }
  private addBeast(id: string) { const s = new Set(this.beasts()); s.add(id); store.set(BEAST_KEY, JSON.stringify([...s])); this.world.setPal(this.palId()); }

  /** 冒险里心用完了：这一章重来 */
  private chapterLost() {
    const c = this.chapter!;
    this.storyResolve?.(false); this.storyResolve = null;
    this.hud.show(false);
    this.world.setMonster(null);
    const card = h("div", "panel center-card", `<h2>差一点点！</h2><p>心用完啦，再来一次一定能行</p>`);
    const row = h("div", "row");
    const again = h("button", "btn primary", `${ICON.play}<span>这一章再来</span>`); this.once(again, () => void this.playChapter(c));
    const back = h("button", "btn", `${ICON.home}<span>选章节</span>`); back.addEventListener("click", () => this.chapters());
    row.append(again, back); card.append(row);
    this.show("lost", card);
    void say("v:lose");
  }

  // ---------- 宝箱 ----------
  private chest(elite: boolean) {
    this.world.setMonster(null);
    const full = this.run.hints.length >= this.run.hintCap;
    // 道具栏满了，道具选项只留一张，换成两颗星
    const choices = chestChoices(this.run, this.rng).filter((c, i, all) => !(full && c.type === "hint" && all.findIndex(x => x.type === "hint") !== i));
    const box = h("div", "choose", `<h2>${elite ? "打赢大怪啦！挑一个宝贝" : "挑一个宝贝"}</h2>`);
    const row = h("div", "choices");
    const all: HTMLButtonElement[] = [];
    for (const c of choices) {
      // 道具栏满了，道具换成两颗星，不会卡在宝箱里
      const info = c.type === "boon" ? BOON_INFO[c.id] : full ? { name: "两颗星", desc: "道具装满了，换成星星", icon: ICON.star } : HINT_INFO[c.id];
      const b = h("button", "panel choice", `<span class="ic${c.type === "hint" && full ? " gold" : ""}">${info.icon}</span><b>${info.name}</b><span>${info.desc}</span>`);
      b.addEventListener("click", () => {
        if (all.some(x => x.dataset.done)) return;
        b.dataset.done = "1"; b.classList.add("picked"); row.classList.add("decided");
        const ok = takeChoice(this.run, c);
        if (!ok) this.run.stars += 2;
        sfx("coin");
        this.hud.update(); this.save();
        const nav = this.nav;
        setTimeout(() => { if (this.nav === nav) this.map(); }, 700);
      });
      all.push(b); row.append(b);
    }
    box.append(row);
    this.show("chest", box);
    sfx("chime");
    void say(elite ? "v:elite" : "v:chest");
  }

  // ---------- 小游戏：石像 ----------
  private statue() {
    let ev: { target: Syllable; options: string[] } | null = null;
    for (let k = 0; k < 8 && !ev; k++) { const e = statueEvent(this.items.filter(i => i.kind === "char"), this.rng); if (hasVoice("s:" + e.target.written)) ev = e; }
    if (!ev) return this.pairs();
    const target = ev.target;
    this.quiz("石像说话啦", "听一听，点对的拼音", "s:" + target.written, ev.options, target.written, ok => {
      if (ok) {
        const hint = pick(this.rng, ["slow", "sweep", "ghost", "trace"] as HintId[]);
        if (takeChoice(this.run, { type: "hint", id: hint })) { this.toast(`送你 ${HINT_INFO[hint].icon} ${HINT_INFO[hint].name}`); this.hud.update(); }
        else { this.run.stars += 2; this.toast(`${ICON.star} +2`); this.hud.update(); }
      }
      this.save();
    }, `<svg class="statue" viewBox="0 0 64 64" fill="none" stroke="#2b2a26" stroke-width="2.6" stroke-linejoin="round"><path d="M14 58V30c0-12 8-20 18-20s18 8 18 20v28z" fill="#b9b7b0"/><path d="M22 30h6M36 30h6M26 44q6 4 12 0"/><path d="M10 58h44"/></svg>`, "v:statue");
  }

  /** 听音选拼音（石像和火堆练错题共用） */
  private quiz(title: string, ask: string, voice: string, options: string[], answer: string, done: (ok: boolean) => void, art = "", intro = "") {
    this.world.setMonster(null);
    const card = h("div", "panel center-card", `<h2>${title}</h2>${art}<p>${ask}</p>`);
    const hear = h("button", "btn small", `${ICON.speaker}<span>再听一遍</span>`);
    let auto = true; // 孩子自己点了“再听一遍”或已经作答，还没开始的自动朗读就不再念
    hear.addEventListener("click", () => { auto = false; void say(voice); });
    const row = h("div", "row");
    let answered = false;
    for (const o of options) {
      const b = h("button", "btn opt", o);
      b.addEventListener("click", async () => {
        if (answered) return; answered = true; auto = false;
        const ok = o === answer;
        b.classList.add(ok ? "right" : "wrong");
        if (!ok) shake(b);
        row.querySelectorAll("button").forEach(x => { if (x.textContent === answer) x.classList.add("right"); else if (x !== b) x.classList.add("dim"); });
        sfx(ok ? "coin" : "nope");
        done(ok);
        await say(voice);
        await wait(500);
        reveal(cont);
      });
      row.append(b);
    }
    const cont = h("button", "btn primary", `${ICON.play}<span>继续</span>`); cont.style.visibility = "hidden"; this.once(cont, () => this.map());
    card.append(hear, row, cont);
    this.show(`quiz:${voice}`, card);
    void (async () => { if (intro) { await wait(300); if (auto) await say(intro); } await wait(300); if (auto) await say(voice); })();
  }

  // ---------- 小游戏：左右配对 ----------
  private pairs() {
    this.world.setMonster(null);
    const ev = pairsEvent(this.rng, this.profile.level);
    const card = h("div", "panel center-card", `<h2>拼一拼</h2><p>左边点一个，右边点一个，拼出三个音</p>`);
    const dots = h("div", "dots", "<i></i><i></i><i></i>");
    const row = h("div", "row pairs");
    const left = h("div", "pair-col left"), right = h("div", "pair-col right");
    let selL: HTMLButtonElement | null = null, selR: HTMLButtonElement | null = null, made = 0;
    const cont = h("button", "btn primary", `${ICON.play}<span>继续</span>`); cont.style.visibility = "hidden"; this.once(cont, () => this.map());
    const leftBtns: HTMLButtonElement[] = [], rightBtns: HTMLButtonElement[] = [];
    const finish = () => { this.run.stars += made; this.hud.update(); this.save(); if (made) this.toast(`${ICON.star} +${made}`); reveal(cont); };
    const tryPair = async () => {
      if (!selL || !selR) return;
      const a = selL, b = selR; selL = selR = null;
      const s = compose([a.textContent!, b.textContent!], 1);
      a.classList.remove("sel"); b.classList.remove("sel");
      if (!s) { sfx("nope"); shake(a); shake(b); this.toast("拼不出来，换一个试试"); return; }
      sfx("coin"); a.classList.add("done"); b.classList.add("done"); made++;
      const dot = dots.children[made - 1]; if (dot) { dot.classList.add("on"); pop(dot, .4); }
      this.toast(s);
      if (hasVoice("s:" + s)) await say("s:" + s);
      const restL = leftBtns.filter(x => !x.classList.contains("done")), restR = rightBtns.filter(x => !x.classList.contains("done"));
      const canMore = restL.some(x => restR.some(y => compose([x.textContent!, y.textContent!], 1)));
      if (made >= 3 || !canMore) finish(); // 剩下的拼不出来就结束，不会卡住
    };
    const mk = (text: string, side: "L" | "R") => {
      const b = h("button", "btn pair-btn", text);
      b.addEventListener("click", () => {
        if (b.classList.contains("done")) return;
        if (side === "L") { selL?.classList.remove("sel"); selL = b; } else { selR?.classList.remove("sel"); selR = b; }
        b.classList.add("sel"); sfx("snap");
        if (hasVoice("p:" + text)) void say("p:" + text);
        void tryPair();
      });
      return b;
    };
    ev.initials.forEach(t => { const b = mk(t, "L"); leftBtns.push(b); left.append(b); });
    ev.finals.forEach(t => { const b = mk(t, "R"); rightBtns.push(b); right.append(b); });
    row.append(left, h("span", "plus big", "+"), right);
    card.append(dots, row, cont);
    this.show("pairs", card);
    void say("v:pairs");
  }

  // ---------- 火堆 ----------
  private camp() {
    this.world.setMonster(null);
    const card = h("div", "panel center-card", `<h2>火堆</h2>`);
    const row = h("div", "row");
    const full = this.run.hearts >= this.run.maxHearts;
    const rest = h("button", "btn", full ? `${ICON.star}<span>心是满的，得两颗星</span>` : `${ICON.heart}<span>歇一歇，回一颗心</span>`);
    this.once(rest, () => {
      if (full) this.run.stars += 2; else campHeal(this.run);
      sfx("chime"); this.hud.update(); this.save();
      const nav = this.nav;
      setTimeout(() => { if (this.nav === nav) this.map(); }, 800); // 停一下，让孩子看到心回来了；这期间点了别的就不再跳
    });
    row.append(rest);
    const errs = this.run.errors.map(id => this.items.find(i => i.id === id)).filter((i): i is Item => !!i && i.kind === "char");
    if (errs.length) {
      const learn = h("button", "btn", `${ICON.star}<span>练错题，得三颗星</span>`);
      this.once(learn, () => {
        const it = pick(this.rng, errs);
        const right = it.pinyin[0];
        const opts = shuffle(this.rng, [right, ...statueEvent([it], this.rng).options.filter(o => o !== right).slice(0, 2)]);
        this.quiz("练一练", "选对的拼音", "i:" + it.id, opts, right, ok => { if (ok) { this.run.stars += 3; this.hud.update(); this.toast(`${ICON.star} +3`); } this.save(); }, `<div class="big-han">${it.hanzi}</div>`);
      });
      row.append(learn);
    }
    card.append(row);
    this.show("camp", card);
    void say("v:camp");
  }

  // ---------- 结算 ----------
  private result(won: boolean) {
    const run = this.run;
    const before = this.profile.level;
    finishRun(this.profile, run);
    store.del(RUN_KEY); store.del(NODE_KEY); store.del(PATH_KEY);
    store.set(PROFILE_KEY, saveProfile(this.profile));
    this.world.setMonster(null);
    this.hud.show(false);
    const fresh = this.profile.collected.slice(this.collectedAtStart).map(id => this.items.find(i => i.id === id)).filter((i): i is Item => !!i);
    const card = h("div", "panel center-card result", `<h2>${won ? "闯关成功！" : `走到第 ${run.layer} 站啦！`}</h2>
      <p>${won ? "字都夺回来啦" : "星星都带回家了"}${this.profile.level > before ? "，真厉害，升级啦！" : ""}</p>
      <div class="bigstars">${ICON.star}+<span>0</span></div>`);
    if (fresh.length) {
      const list = h("div", "newly", `<p>新寻回 ${fresh.length} 个字，点一点听听</p>`);
      const chips = h("div", "chips");
      for (const it of fresh.slice(0, 8)) { const c = h("button", "chip", it.hanzi); c.addEventListener("click", () => void say("i:" + it.id)); chips.append(c); }
      list.append(chips); card.append(list);
    }
    const row = h("div", "row");
    const again = h("button", "btn primary", `${ICON.play}<span>再来一局</span>`); this.once(again, () => this.startRun());
    const back = h("button", "btn", `${ICON.home}<span>回首页</span>`); back.addEventListener("click", () => this.home());
    row.append(again, back);
    card.append(row);
    this.show("result", card, h("div", "pill stars home-stars", `${ICON.star}<span>${this.profile.stars}</span>`));
    setTimeout(() => tick(card.querySelector(".bigstars span")!, run.stars), DUR.page); // 这一局得的星星滚上来
    sfx("chime"); if (won) { setTimeout(() => sfx("coin"), 300); this.world.cheer(); }
    void say(won ? "v:win" : "v:lose");
  }

  // ---------- 换礼物（用星星） ----------
  /** changed：刚买 / 刚换的那一件；before：买之前的星星数（数字滚下来） */
  private shop(changed?: string, before?: number) {
    // 小主角穿这身衣服的样子
    const look = (id: OutfitId) => { const red = id === "jacket"; return `<svg viewBox="0 0 64 64" width="130" height="130" fill="none" stroke="#2b2a26" stroke-width="2.2" stroke-linejoin="round"><path d="M22 36h20l2 14H20z" fill="#a8c6e4"/><path d="M22 50v8M42 50v8" stroke-width="6" stroke="#a8c6e4"/><path d="M20 24h24l4 14H16z" fill="${red ? "#c4483a" : "#f4f1ea"}"/><path d="M27 24q5 4 10 0" stroke="${red ? "#e3c25a" : "#7cc9c0"}" stroke-width="3"/>${red ? '<circle cx="32" cy="30" r="1.6" fill="#e3c25a"/><circle cx="32" cy="35" r="1.6" fill="#e3c25a"/>' : '<rect x="29" y="28" width="7" height="4" rx="1" fill="#8cc26a" stroke="none"/>'}<circle cx="32" cy="14" r="9" fill="#f0cfae"/><path d="M23 13c0-6 4-9 9-9s9 3 9 9l-3-4-2 3-2-4-2 3-2-4-2 4-2-3z" fill="#22201d"/><path d="M28 18q4 3 8 0"/></svg>`; };
    const m = this.profile.meta;
    const wares = [
      { id: "outfit-jacket" as const, name: "红色小褂", desc: "换一身新衣服", pv: look("jacket"), cost: SHOP[0].cost, owned: m.outfitsOwned.includes("jacket") },
      { id: "extra-heart" as const, name: "多一颗心", desc: "开局多一颗心", pv: `<span class="pv-ic red">${ICON.heart}</span>`, cost: SHOP[1].cost, owned: m.extraHeart },
      { id: "extra-slot" as const, name: "多一格道具", desc: "多带一个道具", pv: `<span class="pv-ic">${BOON_INFO.bag.icon}</span>`, cost: SHOP[2].cost, owned: m.extraSlot },
    ];
    const back = h("button", "btn small back", `${ICON.back}<span>回去</span>`); back.addEventListener("click", () => this.home());
    const stars = h("div", "pill stars home-stars", `${ICON.star}<span>${before ?? this.profile.stars}</span>`);
    const row = h("div", "shop");
    for (const w of wares) {
      const isRobe = w.id === "outfit-jacket";
      const card = h("div", "panel ware" + (w.owned && !isRobe ? " owned" : ""), `<div class="pv">${w.pv}</div><b>${w.name}</b><span>${w.desc}</span>`);
      const label = !w.owned ? `<span class="cost">${ICON.star}${w.cost}</span>` : isRobe ? (m.outfit === "jacket" ? "换回白 T 恤" : "穿上红色小褂") : "已拿到";
      const btn = h("button", "btn small", label);
      btn.addEventListener("click", () => {
        if (w.owned) { if (isRobe) { this.wear(m.outfit === "jacket" ? "tee" : "jacket"); sfx("snap"); this.shop(w.id); } return; }
        const had = this.profile.stars;
        if (!buy(this.profile, w.id)) { sfx("nope"); shake(btn); this.toast(`还差 ${w.cost - this.profile.stars} 颗星`); return; }
        sfx("coin"); if (isRobe) this.wear("jacket"); this.save(); this.shop(w.id, had);
      });
      card.append(btn); row.append(card);
      if (changed === w.id) { bump(card.querySelector(".pv")!, 1.12); play(btn, [{ opacity: 0 }, { opacity: 1 }], DUR.quick); }
    }
    this.show("shop", back, stars, row);
    if (before !== undefined) tick(stars.querySelector("span")!, this.profile.stars);
  }

  private wear(id: OutfitId) { this.profile.meta.outfit = id; this.world.setOutfit(id); this.save(); }

  // ---------- 字册 ----------
  /** 换标签只换下面的字，标签的金底淡过去，整页不动 */
  private book() {
    const got = new Set(this.profile.collected);
    const back = h("button", "btn small back", `${ICON.back}<span>回去</span>`); back.addEventListener("click", () => this.home());
    const panel = h("div", "panel book", `<h2>字册 · 寻回 ${this.items.filter(i => got.has(i.id)).length} / ${this.items.length}</h2>`);
    const tabs = h("div", "tabs");
    let grid = h("div", "grid");
    const fill = (tab: "char" | "word" | "idiom", first = false) => {
      tabs.querySelectorAll<HTMLElement>(".btn").forEach(b => b.classList.toggle("on", b.dataset.k === tab));
      const g = h("div", "grid" + (tab === "idiom" ? " wide" : ""));
      for (const it of this.items.filter(i => i.kind === tab)) {
        const has = got.has(it.id);
        const e = h("button", `entry ${it.kind}` + (has ? "" : " locked"), has ? `${it.pic ? picSvg(it.pic, 40) : ""}<span class="p">${it.pinyin.join(" ")}</span><span class="h">${it.hanzi}</span>` : `<span class="h">？</span>`);
        if (has) e.addEventListener("click", () => { bump(e, 1.08); void say("i:" + it.id); }); else e.disabled = true;
        g.append(e);
      }
      grid.replaceWith(g); grid = g;
      if (!first) play(g, [{ opacity: 0, transform: "translateY(8px)" }, { opacity: 1, transform: "none" }], DUR.base);
    };
    for (const [k, name, n] of [["char", "字", 1], ["word", "词语", 2], ["idiom", "成语", 4]] as const) {
      const b = h("button", "btn", `${name}<span class="sq">${"<i></i>".repeat(n)}</span>`); b.dataset.k = k;
      b.addEventListener("click", () => { if (!b.classList.contains("on")) fill(k); }); tabs.append(b);
    }
    panel.append(tabs, grid);
    fill("char", true);
    this.show("book", back, panel);
  }
}

const BOOK_ICON = `<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round" aria-hidden="true"><path d="M16 8c-3-2-7-3-12-2v19c5-1 9 0 12 2 3-2 7-3 12-2V6c-5-1-9 0-12 2zM16 8v19"/></svg>`;

/** 一直占着位置的按钮（继续）：答完才淡入，卡片不会突然变长 */
function reveal(el: HTMLElement) { el.style.visibility = ""; enter(el, 0, 10); }

async function tryFullscreen() {
  const standalone = matchMedia("(display-mode: fullscreen), (display-mode: standalone)").matches;
  if (standalone || document.fullscreenElement) return;
  try {
    await document.documentElement.requestFullscreen();
    await (screen.orientation as ScreenOrientation & { lock?: (o: string) => Promise<void> }).lock?.("landscape");
  } catch { /* 浏览器不让就算了 */ }
}
