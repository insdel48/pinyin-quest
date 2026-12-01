// 神兽伙伴：净化过的神兽可以带着出战。拼对一个音攒一点力气（一次就拼对、划对攒两点），
// 攒满了孩子点它，它冲上去撞神兽，再按种类帮一把。拿过三颗星的神兽“觉醒”，少攒一点就满。
import { pick } from "./rng";
import type { HintId } from "./types";
import type { RunState } from "./run";

/** 伙伴的本事，按神兽的材质分：铜兽猛冲、玉兽回心、陶兽送道具、石兽挡一口，镇守神兽又冲又挡 */
export type PalSkill = "charge" | "heal" | "gift" | "guard" | "might";

export function palSkill(title: string, boss: boolean): PalSkill {
  if (boss) return "might";
  if (title.includes("铜")) return "charge";
  if (title.includes("玉")) return "heal";
  if (title.includes("陶")) return "gift";
  return "guard";
}

/** 攒满要几点力气：觉醒的伙伴少一点 */
export function palFull(awake: boolean) { return awake ? 5 : 6; }

/** 拼对一个音：一次就对（没拼错也没划错）攒两点，否则一点。返回这一下是不是刚好攒满 */
export function palGain(run: RunState, perfect: boolean, awake: boolean): boolean {
  const full = palFull(awake);
  const was = run.pal ?? 0;
  run.pal = Math.min(full, was + (perfect ? 2 : 1));
  return was < full && run.pal >= full;
}

export function palReady(run: RunState, awake: boolean) { return (run.pal ?? 0) >= palFull(awake); }

export type PalEffect = { heart: boolean; stars: number; hint: HintId | null; guard: boolean; armor: boolean };

/** 叫伙伴出招：力气清零，按本事给好处（心满了回心换两颗星，道具满了送道具换两颗星） */
export function palUse(run: RunState, skill: PalSkill, rng: () => number): PalEffect {
  run.pal = 0;
  const fx: PalEffect = { heart: false, stars: 0, hint: null, guard: false, armor: false };
  if (skill === "charge" || skill === "might") fx.armor = true;
  if (skill === "guard" || skill === "might") { run.palGuard = (run.palGuard ?? 0) + 1; fx.guard = true; }
  if (skill === "heal") {
    if (run.hearts < run.maxHearts) { run.hearts++; fx.heart = true; } else fx.stars = 2;
  }
  if (skill === "gift") {
    if (run.hints.length < run.hintCap) { fx.hint = pick(rng, ["slow", "sweep", "ghost", "trace"] as HintId[]); run.hints.push(fx.hint); } else fx.stars = 2;
  }
  run.stars += fx.stars;
  return fx;
}

/** 一场打完的评星：一次没错三颗，错一两次两颗，再多一颗 */
export function rankFor(mistakes: number): 1 | 2 | 3 { return mistakes === 0 ? 3 : mistakes <= 2 ? 2 : 1; }
