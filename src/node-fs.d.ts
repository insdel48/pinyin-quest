// 测试里直接读源文件用（vitest 里 import "x.css?raw" 拿到的是空字符串）；只声明用到的这一个函数，不引入整套 Node 类型
declare module "node:fs" {
  export function readFileSync(path: URL, encoding: "utf8"): string;
}
