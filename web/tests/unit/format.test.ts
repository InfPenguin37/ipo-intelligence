import { expect, it } from "vitest"
import {crore,date,gain,num,money,signWord} from "../../src/format"

it("preserves signs, Indian grouping, finite tiny movements, nulls and zeros",()=>{
  expect(crore(1234567.25)).toBe("₹12,34,567.25 crore")
  expect(gain(-0,true)).toBe("0.00%")
  expect(gain(-0.0001)).toBe("−₹0.0001")
  expect(gain(Number.MIN_VALUE,true)).toContain("+")
  expect(gain(Number.MIN_VALUE,true)).not.toBe("+0.00%")
  expect(gain(null)).toBe("Unavailable")
  expect(signWord(0)).toBe("Flat")
  expect(money(null)).toBe("Not reported")
  expect(num(-1,"×")).toBe("−1.00×")
  expect(date("2027-01-01")).toBe("1 Jan 2027")
})
