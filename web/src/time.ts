// Publication timestamps have microsecond precision. Browser clocks supply milliseconds.
export const clock = () => BigInt(Date.now()) * 1000n
export function instant(value: string): bigint {
  const remainder = value.match(/\.(\d+)/)?.[1]?.padEnd(6, "0").slice(3, 6) || "0"
  return BigInt(Date.parse(value)) * 1000n + BigInt(remainder)
}
const local = new Intl.DateTimeFormat("en-CA", {
  timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit",
})
export const dayIST = (at: bigint) => local.format(Number(at / 1000n))
