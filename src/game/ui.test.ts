import { expect, it } from "vitest";
import { PAL_SKILL, ruby } from "./ui";

it("伙伴本事的名字和说明都注得上拼音（个数对不上 ruby 会直接报错）", () => {
  for (const sk of Object.values(PAL_SKILL)) {
    expect(() => ruby(sk.name, sk.namePy)).not.toThrow();
    expect(() => ruby(sk.desc, sk.descPy)).not.toThrow();
  }
});
