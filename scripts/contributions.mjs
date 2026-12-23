// Draws the last year of contributions with Yuyu skating under the grid,
// lighting each week as he passes. Reads the calendar from GitHub's GraphQL API.
// Usage: GITHUB_TOKEN=... node scripts/contributions.mjs <out.svg> <out-mobile.svg> [--sample]
import { readFileSync, writeFileSync } from 'node:fs'
import { parseArgs } from 'node:util'

const LOGIN = 'yvr1x02'

// How many weeks to show: 53 is a year, 26 six months. On desktop the card keeps its width and
// the days get wider; on a phone more than 26 would be too small to read.
const WEEKS = { desktop: 26, mobile: 26 }

const { values: { sample }, positionals: [out, outMobile] } = parseArgs({
  allowPositionals: true,
  options: { sample: { type: 'boolean' } },
})

async function fetchCalendar() {
  const query = `query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
    totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}`
  const res = await fetch('https://api.github.com/graphql', {
    method: 'POST',
    headers: { authorization: `bearer ${process.env.GITHUB_TOKEN}`, 'content-type': 'application/json' },
    body: JSON.stringify({ query, variables: { login: LOGIN } }),
  })
  const json = await res.json()
  if (!res.ok || json.errors) throw new Error(`GitHub API: ${res.status} ${JSON.stringify(json.errors ?? json)}`)
  const cal = json.data.user.contributionsCollection.contributionCalendar
  const LEVEL = { NONE: 0, FIRST_QUARTILE: 1, SECOND_QUARTILE: 2, THIRD_QUARTILE: 3, FOURTH_QUARTILE: 4 }
  return {
    total: cal.totalContributions,
    weeks: cal.weeks.map((w) => w.contributionDays.map((d) => ({ date: d.date, count: d.contributionCount, level: LEVEL[d.contributionLevel] }))),
  }
}

// Made-up data with a believable rhythm, for previews without a token.
function sampleCalendar() {
  let seed = 7
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647)
  const weeks = []
  let total = 0
  const start = new Date(Date.UTC(2025, 10, 23))
  for (let w = 0; w < 53; w++) {
    const days = []
    for (let d = 0; d < 7; d++) {
      const date = new Date(start.getTime() + (w * 7 + d) * 864e5)
      const busy = 0.35 + 0.5 * (w / 53) - (d === 0 || d === 6 ? 0.25 : 0)
      const level = rnd() < busy ? 1 + Math.floor(rnd() * 4) : 0
      total += level * 3
      days.push({ date: date.toISOString().slice(0, 10), count: level * 3, level })
    }
    weeks.push(days)
  }
  return { total, weeks }
}

export function draw({ total, weeks }, { mobile = false } = {}) {
  const monthCount = Math.round(weeks.length / 4.345)
  const period = weeks.length > 51 ? 'last year' : `last ${monthCount} months`
  const CELL = 14, GAP = 4, STEP = CELL + GAP
  const PAD = 28, TOP = 92
  const gridW = (mobile ? weeks.length : Math.max(53, weeks.length)) * STEP - GAP
  const W = gridW + PAD * 2
  const STEP_X = (gridW + GAP) / weeks.length // a week's column
  const CELL_X = +(STEP_X - GAP).toFixed(2)
  const groundY = TOP + 7 * STEP + 126
  const H = groundY + PAD
  const COLORS = ['#18181E', '#5A1820', '#8E1E2A', '#D62839', '#FF6B76']
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

  // Yuyu skates in from the left, does a line and leaves on the right; every lap has other tricks
  // but the same pace. The sheet is pre-built, one frame per tick, laid out as a grid.
  const run = JSON.parse(readFileSync(new URL('../assets/yuyu-skate-run.json', import.meta.url), 'utf8'))
  const SCALE = mobile ? 1.15 : 1.4
  const FW = run.frameWidth * SCALE, FH = run.frameHeight * SCALE
  const ROWS = Math.ceil(run.frames / run.columns)
  const LOOP = run.frames / run.laps / run.fps
  // The run is longer than the phone's card: it starts further left, to keep the rail in view.
  const startX = mobile ? -FW - 290 : -FW
  const { distance } = run
  const pathAt = (frame) => startX + distance[frame] * SCALE
  // When the board's centre passes a point x: he speeds up at every push, so look it up.
  const at = (x) => {
    const d = (x - startX) / SCALE - run.boardCenterX
    const i = Math.max(1, distance.findIndex((v) => v >= d))
    return (i - 1 + (d - distance[i - 1]) / (distance[i] - distance[i - 1])) / run.fps
  }
  const last = distance.length - 1
  const ride = Array.from({ length: last / 5 + 1 }, (_, i) => i * 5)
    .map((f) => `${+((f / last) * 100).toFixed(2)}%{transform:translateX(${pathAt(f).toFixed(1)}px)}`).join('')

  // The rail he grinds, in the sprite's own pixels so that it matches.
  const [railX, railW] = [startX + run.rail[0] * SCALE, (run.rail[1] - run.rail[0]) * SCALE]
  const railY = groundY - run.railHeight * SCALE
  const bar = (x, y, w, h, fill) => `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}" fill="${fill}"/>`
  const legs = [8, railW / 2, railW - 11]
  const rail = legs.map((x) => bar(railX + x, railY, 3, groundY - railY, '#5C5E6C') + bar(railX + x - 4, groundY - 2, 11, 2, '#5C5E6C')).join('')
    + bar(railX, railY, railW, 1.4, '#CED0DA') + bar(railX, railY + 1.4, railW, 2.8, '#D62839')

  const css = [
    '@keyframes show{from{opacity:0}}',
    `@keyframes ride{${ride}}`,
    `@keyframes cols{to{transform:translateX(-${run.frameWidth * run.columns}px)}}`,
    `@keyframes rows{to{transform:translateY(-${run.frameHeight * ROWS}px)}}`,
    // A week lights up when Yuyu reaches it and fades just before he comes back.
    '@keyframes lit{0%{opacity:.5}3%{opacity:1}84%{opacity:1}93%,100%{opacity:.5}}',
    `.yuyu{animation:ride ${LOOP}s linear infinite}`,
    `.cols{animation:cols ${run.columns / run.fps}s steps(${run.columns}) infinite}`,
    `.rows{animation:rows ${(ROWS * run.columns) / run.fps}s steps(${ROWS}) infinite}`,
    '.head{animation:show .6s .2s backwards}',
    '@media (prefers-reduced-motion:reduce){*{animation:none!important}.yuyu{transform:translateX(' + (W - PAD - FW) + 'px)}}',
  ]

  const cells = []
  let lastMonth = -1
  const months = []
  weeks.forEach((days, c) => {
    const x = +(PAD + c * STEP_X).toFixed(2)
    const first = new Date(days[0].date + 'T00:00:00Z')
    const m = first.getUTCMonth()
    if (m !== lastMonth && first.getUTCDate() <= 7 && c < weeks.length - 2) {
      months.push(`<text x="${x}" y="${TOP - 10}">${MONTHS[m]}</text>`)
    }
    lastMonth = m
    css.push(`.w${c}{animation:lit ${LOOP}s linear ${at(x + CELL_X / 2).toFixed(2)}s infinite backwards}`)
    for (const day of days) {
      const r = new Date(day.date + 'T00:00:00Z').getUTCDay()
      const y = TOP + r * STEP
      const cls = day.level ? ` class="w${c}"` : ''
      cells.push(`<rect${cls} x="${x}" y="${y}" width="${CELL_X}" height="${CELL}" rx="3" fill="${COLORS[day.level]}"/>`)
    }
  })

  const LX = W - PAD - 46 - 5 * STEP + GAP
  const legend = COLORS.map((col, i) => `<rect x="${LX + i * STEP}" y="34" width="${CELL}" height="${CELL}" rx="3" fill="${col}"/>`).join('')
  const sheet = readFileSync(new URL('../assets/yuyu-skate-run.png', import.meta.url)).toString('base64')
  const mono = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="t">
<title id="t">${total} contributions in the ${period}, with Yuyu skating under the calendar.</title>
<style>
${css.join('\n')}
</style>
<rect x="1" y="1" width="${W - 2}" height="${H - 2}" rx="22" fill="#07070A" stroke="#27272A" stroke-width="2"/>
<g class="head" font-family="${mono}">
<text x="${PAD}" y="47" font-size="20" font-weight="700" fill="#FAFAFA">${total.toLocaleString('en-US')} <tspan fill="#A1A1AA" font-weight="400">contributions in the ${period}</tspan></text>
${mobile ? '' : `<text x="${LX - 10}" y="46" font-size="13" fill="#A1A1AA" text-anchor="end">less</text>${legend}<text x="${W - PAD}" y="46" font-size="13" fill="#A1A1AA" text-anchor="end">more</text>`}
</g>
<g font-family="${mono}" font-size="${mobile ? 16 : 13}" fill="#8E8E98">${months.join('')}</g>
${cells.join('\n')}
<path d="M${PAD} ${groundY} H${W - PAD}" stroke="#27272A" stroke-width="2" stroke-dasharray="2 8" stroke-linecap="round"/>
${rail}
<g class="yuyu"><svg x="0" y="${groundY - (run.groundY + 1) * SCALE}" width="${FW}" height="${FH}" viewBox="0 0 ${run.frameWidth} ${run.frameHeight}" overflow="hidden"><g class="rows"><image class="cols" href="data:image/png;base64,${sheet}" width="${run.frameWidth * run.columns}" height="${run.frameHeight * ROWS}" style="image-rendering:pixelated"/></g></svg></g>
</svg>
`
}

if (out) {
  const data = sample ? sampleCalendar() : await fetchCalendar()
  const latest = (count) => {
    const weeks = data.weeks.slice(-count)
    // GitHub's own total covers the whole year; a shorter view counts its own days.
    const total = count >= data.weeks.length ? data.total : weeks.flat().reduce((sum, day) => sum + day.count, 0)
    return { total, weeks }
  }
  writeFileSync(out, draw(latest(WEEKS.desktop)))
  if (outMobile) writeFileSync(outMobile, draw(latest(WEEKS.mobile), { mobile: true }))
  console.log(`contributions: ${data.total}`)
}
