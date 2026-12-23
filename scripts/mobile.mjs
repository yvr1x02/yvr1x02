// Phone versions of the project cards and the stack, with bigger words, made from the desktop images.
// Usage: node scripts/mobile.mjs <out-dir>
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const [dir] = process.argv.slice(2)
const MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
const SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
const read = (name) => readFileSync(new URL(`../assets/${name}.svg`, import.meta.url), 'utf8')

const CARDS = {
  'project-yuseen': {
    name: 'YuSeen', action: 'LIVE', tags: ['Next.js', 'TypeScript', 'GraphQL'],
    text: ['An unofficial AniList companion:', 'what to watch tonight, where to', 'stream it, and your own list.'],
  },
  'project-nockdock': {
    name: 'Nockdock', action: 'DOWNLOAD', tags: ['Electron', 'React', 'TypeScript'],
    text: ['A touch dashboard for the screen', 'under your monitors: projects,', 'deploys and desk controls.'],
  },
  'project-yusure': {
    name: 'YuSure', action: 'LIVE', tags: ['Next.js', 'TypeScript', 'PostgreSQL'],
    text: ['Is your website in good health?', 'A report in plain words: what to', 'fix first, and who comes in.'],
  },
}

function between(svg, from, to) {
  const start = svg.indexOf(from)
  const end = svg.indexOf(to, start)
  if (start < 0 || end < 0) throw new Error(`cannot find ${from} in the card`)
  return svg.slice(start, end)
}

function card(svg, { name, text, tags, action }) {
  const H = 640
  const CHAR = 11.6 // width of a monospaced character at 19px
  let x = 24
  const pills = tags.map((tag) => {
    const w = tag.length * CHAR + 26
    const pill = `<rect x="${x}" y="574" width="${w}" height="40" rx="20" fill="none" stroke="#3F3F46" stroke-width="1.5"/><text x="${x + 13}" y="600.5" fill="#D4D4D8">${tag}</text>`
    x += w + 10
    return pill
  }).join('')
  const aw = action.length * CHAR + 46
  const ax = 576 - aw
  // The screen, its power light and, when it shows more than one picture, their dots.
  const screen = between(svg, '<g clip-path="url(#scr)"', '<circle class="led" cx="32"')
    + svg.match(/<circle class="led" cx="32"[^>]*>/)[0]
    + [...svg.matchAll(/<rect class="p\d"[^>]*>/g)].map(([dot]) => dot).join('')
  return `${between(svg, '<svg', ' viewBox')} viewBox="0 0 600 ${H + 12}" role="img" aria-labelledby="t">
${between(svg, '<title', '<rect x="1"')}<rect x="1" y="1" width="598" height="${H - 2}" rx="22" fill="#07070A" stroke="#27272A" stroke-width="2"/>
<rect class="run halo" pathLength="100" x="1" y="1" width="598" height="${H - 2}" rx="22"/>
<rect class="run edge" pathLength="100" x="1" y="1" width="598" height="${H - 2}" rx="22"/>
${screen}
<g font-family="${MONO}">
<text class="a1" x="24" y="444" font-size="38" font-weight="700" fill="#FAFAFA">${name}</text>
<g class="a1" font-size="19"><rect x="${ax}" y="410" width="${aw}" height="42" rx="21" fill="#D62839" fill-opacity=".14" stroke="#D62839" stroke-width="1.5"/><circle class="led" cx="${ax + 19}" cy="431" r="5" fill="#D62839"/><text x="${ax + 33}" y="437.5" font-weight="700" fill="#FAFAFA">${action}</text></g>
<g class="a3" font-size="19">${pills}</g>
</g>
<g class="a2" font-family="${SANS}" font-size="27" fill="#B4B4BD">${text.map((line, i) => `<text x="24" y="${486 + i * 34}">${line}</text>`).join('')}</g>
</svg>
`
}

function stack(svg) {
  const COLS = 3, W = 192, H = 142, GAP = 12, K = 1.35
  const tiles = [...svg.matchAll(/<g class="t k(\d+)"[^>]*>.*?(<g class="g".*)<\/g>(?=\n)/g)]
  if (tiles.length !== 15) throw new Error(`stack.svg changed: ${tiles.length} tiles`)
  const label = (y, text) => `<text class="lbl" x="0" y="${y}" font-family="${MONO}" font-size="21" letter-spacing="2" fill="#8E8E98">${text}</text><rect class="lbl" x="0" y="${y + 12}" width="30" height="4" fill="#D62839"/>`
  const TOPS = { web: 46, games: 46 + 3 * (H + GAP) + 62 }
  const drawn = tiles.map(([tile, k, inner]) => {
    const i = k < 9 ? Number(k) : k - 9
    const x = (i % COLS) * (W + GAP) + 1
    const y = (k < 9 ? TOPS.web : TOPS.games) + Math.floor(i / COLS) * (H + GAP)
    // Rows that were widened on desktop hold their content in an extra group.
    const content = (tile.includes('class="c"') ? inner.replace(/<\/g>$/, '') : inner).replaceAll('font-size="12.5"', 'font-size="15"')
    return `<g class="t k${k}" transform="translate(${x} ${y})"><rect class="f" width="${W - 2}" height="${H}" rx="18" fill="#0C0C10" stroke-width="2"/><circle class="d" cx="${W - 20}" cy="18" r="4" fill="#D62839" opacity="0"/><g transform="translate(${(W - 2 - 112 * K) / 2} -8) scale(${K})">${content}</g></g>`
  })
  const height = TOPS.games + 2 * (H + GAP) - GAP + 2
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 ${height}" role="img" aria-labelledby="t">
${between(svg, '<title', '<text class="lbl"')}${label(18, 'WEB')}
${label(TOPS.games - 28, '3D &amp; GAMES')}
${drawn.join('\n')}
</svg>
`
}

for (const [file, data] of Object.entries(CARDS)) writeFileSync(join(dir, `${file}-mobile.svg`), card(read(file), data))
writeFileSync(join(dir, 'stack-mobile.svg'), stack(read('stack')))
console.log('phone cards: done')
