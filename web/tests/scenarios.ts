import { execFileSync } from "node:child_process"
import { resolve } from "node:path"
import { parse } from "../src/publication"
import { instant } from "../src/time"

export const reference = "2026-04-10T11:00:00+05:30"
export function scenario(name = "busy", at = reference) {
  const bytes = execFileSync("python", ["tests/scenarios.py", name, at], {
    env: {...process.env, PYTHONPATH:resolve("../src"), PYTHONDONTWRITEBYTECODE:"1"},
  })
  const {doc, inspector} = JSON.parse(bytes.toString("utf8"))
  return {snapshot:parse(doc, instant(at)), inspector}
}
