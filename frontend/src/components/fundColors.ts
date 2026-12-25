// The first groups are spaced in OKLab and interleaved by hue. Each group
// introduces a new stroke pattern so similar hues remain easy to follow.
const palette = [
  '#1556e0', '#dc4200', '#008256', '#9324c8', '#de0056', '#0087a5', '#a56b00',
  '#231c43', '#708600', '#ed00bb', '#7d080a', '#0d89ef', '#144206', '#8973f8',
  '#96006e', '#055e72', '#6a4b09', '#6504fd', '#ae72a1', '#019c10', '#5e477a',
  '#ce44ff', '#073781', '#bf7465', '#386108', '#620470', '#ba070a', '#5e6ab8',
  '#9c454e', '#4600a7', '#fd394b', '#716e35', '#0159a5', '#dc5a8b', '#623eb9',
  '#5c2c00', '#9145ff', '#629168', '#9c043e', '#0603d0', '#ff1e8d', '#5a2a47',
]
const reserved = new Set(palette)
const patterns = [[], [10, 4], [9, 3, 2, 3], [3, 3], [14, 3, 4, 3], [6, 3]]
const linear = Array.from({ length: 256 }, (_, channel) => {
  const s = channel / 255
  return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
})

let rgb = 0
export function fundStroke(index: number) {
  while (palette.length <= index) {
    // An odd step visits each 24-bit RGB value once. More than a million
    // candidates survive the white-background contrast and saturation filters.
    rgb = (rgb + 0x9e3779) & 0xffffff
    const r = rgb >> 16, g = (rgb >> 8) & 255, b = rgb & 255
    const light = 0.2126 * linear[r] + 0.7152 * linear[g] + 0.0722 * linear[b]
    if (light > 0.245 || light < 0.035 || Math.max(r, g, b) - Math.min(r, g, b) < 85) continue
    const color = '#' + rgb.toString(16).padStart(6, '0')
    if (!reserved.has(color)) palette.push(color)
  }
  return { color: palette[index], dash: patterns[Math.floor(index / 7) % patterns.length] }
}
