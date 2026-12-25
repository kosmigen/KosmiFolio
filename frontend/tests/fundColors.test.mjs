import assert from 'node:assert/strict'
import { test } from 'node:test'
import { fundStroke } from '../src/components/fundColors.ts'

const linear = Array.from({ length: 256 }, (_, channel) => {
  const s = channel / 255
  return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
})

function channels(color) {
  const rgb = Number.parseInt(color.slice(1), 16)
  return [linear[rgb >> 16], linear[(rgb >> 8) & 255], linear[rgb & 255]]
}

function oklab(color) {
  const [r, g, b] = channels(color)
  const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b)
  const m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b)
  const s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b)
  return [
    .2104542553 * l + .793617785 * m - .0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + .4505937099 * s,
    .0259040371 * l + .7827717662 * m - .808675766 * s,
  ]
}

test('the first twenty curves are perceptually spaced with multiple line patterns', () => {
  const styles = Array.from({ length: 20 }, (_, i) => fundStroke(i))
  const labs = styles.map(({ color }) => oklab(color))
  for (const [i, [l, a, b]] of labs.entries()) {
    for (const [l2, a2, b2] of labs.slice(0, i)) {
      assert.ok(Math.hypot(l - l2, a - a2, b - b2) > .09)
    }
  }
  assert.ok(new Set(styles.map(({ dash }) => dash.join())).size >= 3)
})

test('all six-digit fund positions get distinct, stable colors with white contrast above 3.5', () => {
  const sample = fundStroke(49)
  const seen = new Uint8Array(1 << 24)
  for (let i = 0; i < 1_000_000; i++) {
    const { color } = fundStroke(i)
    const rgb = Number.parseInt(color.slice(1), 16)
    assert.equal(seen[rgb], 0)
    seen[rgb] = 1
    const [r, g, b] = channels(color)
    const luminance = .2126 * r + .7152 * g + .0722 * b
    assert.ok(1.05 / (.05 + luminance) > 3.5)
  }
  assert.deepEqual(fundStroke(49), sample)
})
