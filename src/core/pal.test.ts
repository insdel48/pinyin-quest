import { expect, it } from "vitest";
import storyData from "../data/story.json";
import { palFull, palGain, palReady, palSkill, palUse, rankFor } from "./pal";
import { newProfile } from "./progress";
import { newRun, onAnswer } from "./run";

const rng = () => 0;

it("按神兽的材质分本事，镇守神兽最强", () => {
  expect(palSkill("守山铜兽", false)).toBe("charge");
  expect(palSkill("巡山玉兽", false)).toBe("heal");
  expect(palSkill("司晨陶兽", false)).toBe("gift");
  expect(palSkill("守涧石兽", false)).toBe("guard");
  expect(palSkill("镇鼎古兽", true)).toBe("might");
  // 故事里的二十只神兽每种本事都有，不会全挤在一种上
  const skills = new Set(storyData.chapters.flatMap(c => c.enemies.map(e => palSkill(e.title, e.boss))));
  expect([...skills].sort()).toEqual(["charge", "gift", "guard", "heal", "might"]);
});

it("一次就拼对攒两点、否则一点，攒满时报一次；觉醒少攒一点", () => {
  const run = newRun(newProfile(), 5);
  expect(palGain(run, true, false)).toBe(false);
  expect(palGain(run, false, false)).toBe(false);
  expect(run.pal).toBe(3);
  expect(palGain(run, true, false)).toBe(false);
  expect(palReady(run, false)).toBe(false);
  expect(palGain(run, false, false)).toBe(true);
  expect(run.pal).toBe(palFull(false));
  expect(palGain(run, true, false)).toBe(false); // 已经满了不再报
  expect(palReady(run, false)).toBe(true);
  run.pal = 3;
  expect(palGain(run, true, true)).toBe(true); // 觉醒的少攒一点
  expect(run.pal).toBe(palFull(true));
  // 旧存档没有力气这一项
  delete run.pal;
  expect(palGain(run, false, false)).toBe(false);
  expect(run.pal).toBe(1);
});

it("出招后力气清零，按本事帮忙；满心满道具时换成星星", () => {
  const run = newRun(newProfile(), 5);
  run.pal = 6; run.hearts = 2;
  expect(palUse(run, "heal", rng)).toMatchObject({ heart: true, stars: 0 });
  expect(run).toMatchObject({ pal: 0, hearts: 3 });
  run.hearts = run.maxHearts;
  expect(palUse(run, "heal", rng).stars).toBe(2);
  run.hints = [];
  expect(palUse(run, "gift", rng).hint).toBe("slow");
  run.hints = ["slow", "slow", "slow"];
  expect(palUse(run, "gift", rng)).toMatchObject({ hint: null, stars: 2 });
  expect(palUse(run, "charge", rng)).toMatchObject({ armor: true, guard: false });
  expect(palUse(run, "might", rng)).toMatchObject({ armor: true, guard: true });
  expect(run.palGuard).toBe(1);
});

it("石盾先挡一口，竹盾优先用掉", () => {
  const run = newRun(newProfile(), 5);
  palUse(run, "guard", rng);
  const hearts = run.hearts;
  expect(onAnswer(run, "a", "wrong", rng)).toMatchObject({ heartLost: false, blocked: "pal" });
  expect(onAnswer(run, "b", "wrong", rng)).toMatchObject({ heartLost: true, blocked: null });
  expect(run.hearts).toBe(hearts - 1);
  run.boons = ["shield"]; palUse(run, "guard", rng);
  expect(onAnswer(run, "c", "wrong", rng).blocked).toBe("shield");
  expect(onAnswer(run, "d", "wrong", rng).blocked).toBe("pal");
});

it("一次没错三颗星，错一两次两颗，再多一颗", () => {
  expect([0, 1, 2, 3, 9].map(rankFor)).toEqual([3, 2, 2, 1, 1]);
});
