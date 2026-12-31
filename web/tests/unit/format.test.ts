import { expect, it } from "vitest"
import {crore,date,gainPerShare,gainPercent,num,money,signWord} from "../../src/format"

it("preserves signs, Indian grouping, finite tiny movements, nulls and zeros",()=>{
  expect(crore(1234567.25)).toBe("₹12,34,567.25 crore")
  expect(gainPercent(-0)).toBe("0.00%")
  expect(money(-0.0001)).toBe("−₹0.0001")
  expect(gainPercent(Number.MIN_VALUE)).toContain("+")
  expect(gainPercent(Number.MIN_VALUE)).not.toBe("+0.00%")
  expect(gainPercent(null)).toBe("Unavailable")
  expect(signWord(0)).toBe("Flat")
  expect(money(null)).toBe("Not reported")
  expect(num(-1,"×")).toBe("−1.00×")
  expect(date("2027-01-01")).toBe("1 Jan 2027")
})

it.each([
  [98.004, 98, "₹98.004", "+₹0.004"],
  [99.999, 100.012, "₹99.999", "−₹0.013"],
  [100.0031, 100.0028, "₹100.0031", "+₹0.0003"],
  [120.015, 98, "₹120.015", "+₹22.015"],
  [1.005, 0.001, "₹1.005", "+₹1.004"],
  [0.3, 0.2, "₹0.30", "+₹0.10"],
  [123456.75, 123456.75, "₹1,23,456.75", "₹0.00"],
  [1e-8, 0, "₹0.00000001", "+₹0.00000001"],
  [Number.MIN_VALUE, 0, "₹5e-324", "+₹5e-324"],
] as const)("P5 displays %s and %s at compatible precision", (open, issue, price, amount) => {
  expect(money(open)).toBe(price)
  expect(gainPerShare({listing_open_price:open, final_issue_price:issue,
    listing_open_gain_rupees:open - issue})).toBe(amount)
})

it("formats the supplied gain without computing or filling one", () => {
  const prices = {listing_open_price:120, final_issue_price:98}
  expect(gainPerShare({...prices, listing_open_gain_rupees:null})).toBe("Unavailable")
  expect(gainPerShare({...prices, listing_open_gain_rupees:7})).toBe("+₹7.00")
})
