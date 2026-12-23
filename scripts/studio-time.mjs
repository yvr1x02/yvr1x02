// Writes the studio banner: a day that goes by in under a minute (day, dusk, night, dawn), with the
// weather in Rome behind the window and, from 8 December to 6 January, the Christmas lights.
// It starts by day whatever the hour, because scheduled workflows run too rarely to follow the clock.
// The night version is the master in assets/studio.svg; the others are derived from it.
// Usage: node scripts/studio-time.mjs <out.svg> <out-mobile.svg>
//          [--weather=clear|clouds|rain|snow] [--christmas=yes|no]
import { readFileSync, writeFileSync } from 'node:fs'
import { parseArgs } from 'node:util'
import { christmas, isChristmas } from './christmas.mjs'
import { details, glitch, shootingStar } from './details.mjs'
import { romeWeather } from './weather.mjs'

const { values: flags, positionals: [out, outMobile] } = parseArgs({
  allowPositionals: true,
  options: { weather: { type: 'string' }, christmas: { type: 'string' } },
})

const GLASS = 'd="M1096 401.9 L1156.4 436.7 L1156.4 309.9 L1096 275 Z" fill="rgb(13,16,24)"'

// Hex colours are final; every rgb() in the master goes through the phase's tone.
const PHASES = {
  day: {
    tone: [0.56, [1.04, 1, 0.95]],
    shade: 0.3,
    sky: [['0', '#769ECC'], ['1', '#C4D2E2']],
    city: '#4E5C70',
    beam: ['#FFF0D2', 0.3, 0.1],
    lamp: false,
    light: ['#D6E0F0', 0.5],
  },
  dusk: {
    tone: [0.74, [1.1, 0.98, 0.96]],
    shade: 0.65,
    sky: [['0', '#3A3468'], ['0.55', '#CE6860'], ['1', '#F6AA68']],
    city: '#261C2E',
    beam: ['#FFAA70', 0.26, 0.06],
    lamp: true,
    light: ['#F6AA78', 0.32],
  },
}

// Overcast skies, for clouds, rain and snow.
const GREY = {
  day: { sky: [['0', '#7F8A98'], ['1', '#B4BCC6']], city: '#525C6A' },
  dusk: { sky: [['0', '#3B3A4C'], ['1', '#85707A']], city: '#25212E' },
  night: { sky: [['0', '#12151D'], ['1', '#1E232E']], city: '#0C0E14' },
}

// Lifts the room's colours: gamma below 1 opens the mid tones and leaves black shadows black.
function tone(svg, [gamma, tint]) {
  return svg.replace(/rgb\((\d+),(\d+),(\d+)\)/g, (_, ...c) =>
    `rgb(${tint.map((t, i) => Math.min(255, Math.round(255 * (c[i] / 255) ** gamma * t))).join(',')})`)
}

function replaceOnce(s, from, to) {
  if (!s.includes(from)) throw new Error(`studio.svg changed: missing ${from.slice(0, 60)}`)
  return s.replace(from, to)
}

const SNOW = `<pattern id="snow" width="23" height="80" patternUnits="userSpaceOnUse">${[
  [4, 9, 1.5], [15, 22, 1.1], [9, 38, 1.3], [19, 51, 1.6], [3, 63, 1], [13, 73, 1.4],
].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#F4F6FA"/>`).join('')}</pattern>`

export function studioFor(master, { phase, weather, festive }) {
  const p = PHASES[phase]
  const clear = weather === 'clear'
  const { sky, city } = !clear ? GREY[phase] : (p ?? {})
  let s = master

  if (sky) {
    const stops = sky.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')
    s = replaceOnce(s, '<defs><clipPath id="c0">',
      `<defs><linearGradient id="sky" gradientUnits="userSpaceOnUse" x1="0" y1="275" x2="0" y2="437">${stops}</linearGradient><clipPath id="c0">`)
    s = replaceOnce(s, GLASS, GLASS.replace('rgb(13,16,24)', 'url(#sky)'))
    s = s.replaceAll('clip-path="url(#room-clip-glass)" fill="rgb(18,20,28)"', `clip-path="url(#room-clip-glass)" fill="${city}"`)
  }
  if (p || !clear) {
    // No moon by day or behind the clouds.
    s = s.replaceAll('fill="url(#room-moon-halo)"', 'fill="none"')
    s = replaceOnce(s, 'fill="rgb(228,228,231)" opacity="0.85"', 'fill="rgb(228,228,231)" opacity="0"')
  }
  if (weather === 'snow') {
    s = replaceOnce(s, '<defs><linearGradient id="sky"', `<defs>${SNOW}<linearGradient id="sky"`)
    s = replaceOnce(s, 'class="rain" fill="url(#room-rain)"', 'class="rain snow" fill="url(#snow)"')
    s = replaceOnce(s, '.bar{', '.snow{animation-duration:7s}\n.bar{')
  } else if (weather !== 'rain') {
    s = replaceOnce(s, 'class="rain"', 'opacity="0"')
  }

  if (p) {
    // The light on the floor comes from the sun instead of the moon, weaker under clouds.
    const beam = clear ? 1 : 0.35
    s = replaceOnce(s,
      '<linearGradient id="room-moon-beam" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="rgb(200,210,230)" stop-opacity="0.17"></stop><stop offset="1" stop-color="rgb(200,210,230)" stop-opacity="0.05"></stop></linearGradient>',
      `<linearGradient id="room-moon-beam" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${p.beam[0]}" stop-opacity="${p.beam[1] * beam}"></stop><stop offset="1" stop-color="${p.beam[0]}" stop-opacity="${p.beam[2] * beam}"></stop></linearGradient>`)
    if (!p.lamp) {
      // Lamp off: its pools of warm light go dark.
      s = s.replace(/(<(?:radial|linear)Gradient id="room-warm-[a-z]+"[^>]*>)(.*?)(<\/(?:radial|linear)Gradient>)/g,
        (_, a, body, c) => a + body.replace(/stop-opacity="[\d.]+"/g, 'stop-opacity="0"') + c)
    }
    // The room's dark edges open up with the light.
    s = s.replace(/(<(?:linear|radial)Gradient id="room-(?:fade-wall-[xy]|fade-floor-[xy]|vignette)"[^>]*>)(.*?)(<\/(?:linear|radial)Gradient>)/g,
      (_, a, body, c) => a + body.replace(/stop-opacity="([\d.]+)"/g, (_, o) => `stop-opacity="${+(o * p.shade).toFixed(3)}"`) + c)
    // Daylight from the window brightens the pool of light on the floor.
    s = replaceOnce(s,
      '<radialGradient id="room-cool-pool"><stop offset="0" stop-color="rgb(174,191,224)" stop-opacity="0.3"></stop>',
      `<radialGradient id="room-cool-pool"><stop offset="0" stop-color="${p.light[0]}" stop-opacity="${p.light[1]}"></stop>`)
  }

  // Drawn on top of the room, under its vignette.
  const extras = [details({ phase, weather }), ...(festive ? [christmas()] : [])]
  const REDUCED = '@media (prefers-reduced-motion'
  s = replaceOnce(s, REDUCED, `${extras.map((e) => e.css).join('\n')}\n${REDUCED}`)
  const VIGNETTE = '<rect x="-1000" y="-1000" width="3440" height="2900" fill="url(#room-vignette)">'
  s = replaceOnce(s, VIGNETTE, extras.map((e) => e.svg).join('') + VIGNETTE)
  if (extras[0].star) {
    const SKY = '<g clip-path="url(#room-clip-glass)"><path d="M1086 185'
    s = replaceOnce(s, SKY, SKY.replace('<path', `${shootingStar}<path`))
  }
  return p ? tone(s, p.tone) : s
}

const MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
const SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

// Each time of day is a whole room on its own layer, fading over the one below. Hidden layers also
// leave with display, or the browser would go on computing their shadows (older ones ignore it).
const DAY_LENGTH = 48
const HIDDEN = 'visibility:hidden;display:none', SHOWN = 'visibility:visible;display:inline'
const CYCLE = `@keyframes day{0%,34%{opacity:1;${SHOWN}}40%,94.9%{opacity:0;${HIDDEN}}95%{opacity:0;${SHOWN}}100%{opacity:1;${SHOWN}}}
@keyframes dusk{0%,33.9%{opacity:1;${HIDDEN}}34%,54%{opacity:1;${SHOWN}}61%,85.9%{opacity:0;${HIDDEN}}86%{opacity:0;${SHOWN}}92%,100%{opacity:1;${SHOWN}}}
@keyframes night{0%,53.9%{${HIDDEN}}54%,92%{${SHOWN}}92.1%,100%{${HIDDEN}}}
.day{animation:day ${DAY_LENGTH}s linear infinite}
.dusk{animation:dusk ${DAY_LENGTH}s linear infinite}
.night{animation:night ${DAY_LENGTH}s linear infinite}`

const LAYOUTS = {
  desktop: { box: [-620, 0, 1860, 780], room: 'translate(178 6) scale(.86)', text: 'translate(0 -59)' },
  // On a phone the words go above the room.
  mobile: { box: [200, -412, 1040, 1322], room: '', text: 'translate(802 -656)' },
}

// The room of one time of day, with its ids made unique so that the layers can share a file.
function layer(master, phase, sky) {
  const s = studioFor(master, { phase, ...sky })
  const defs = s.match(/<defs>(.*?)<clipPath id="c0">/s)[1]
  const start = s.indexOf('<g><defs><radialGradient')
  const end = s.indexOf(`<g font-family="${MONO}" font-weight="600">`)
  if (start < 0 || end < 0) throw new Error('studio.svg changed: cannot find the room')
  const room = s.slice(start, end)
  return `<g class="${phase}"><defs>${defs}</defs>${room}</g>`
    .replace(/\bid="([^"]+)"/g, `id="${phase}-$1"`)
    .replace(/url\((&quot;|)#([^)&]+)\1\)/g, `url(#${phase}-$2)`)
    .replace(/<\/(path|rect|stop|circle|ellipse)>/g, '')
    .replace(/<(path|rect|stop|circle|ellipse)\b((?:[^>"]|"[^"]*")*?)\/?>/g, '<$1$2/>')
}

export function banner(master, sky, layout) {
  const { box: [x, y, w, h], room, text } = LAYOUTS[layout]
  const css = studioFor(master, { phase: 'day', ...sky }).match(/<style>(.*?)<\/style>/s)[1]
  const handle = master.match(/<text x="-540"[^>]*>yvr1x02<\/text>/)?.[0]
  if (!handle) throw new Error('studio.svg changed: missing the handle')

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x} ${y} ${w} ${h}" role="img" aria-labelledby="title">
<title id="title">yvr1x02, Yuri Impellizzeri, full-stack developer: web apps, applications, games and 3D. An isometric studio where the day goes by.</title>
<style>${css.replace('@media (prefers-reduced-motion', `${CYCLE}\n@media (prefers-reduced-motion:reduce){.dusk,.night{display:none}}\n@media (prefers-reduced-motion`)}</style>
<defs><clipPath id="c0"><rect class="t0" x="-545" y="280" width="400" height="120"/></clipPath>
<clipPath id="card"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="28"/></clipPath></defs>
<g clip-path="url(#card)">
<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#07070A"/>
<g transform="${room}">
${['night', 'dusk', 'day'].map((phase) => layer(master, phase, sky)).join('\n')}
</g>
</g>
<g transform="${text}">
<g font-family="${MONO}" font-weight="600">
${glitch(handle.replace('y="480"', 'y="380"'))}
<rect class="o0 blink" x="-146" y="310" width="40" height="78" fill="#D62839"/>
</g>
<g class="o1">
<text x="-538" y="462" fill="#FAFAFA" font-family="${SANS}" font-size="46" font-weight="600">Yuri Impellizzeri</text>
<text x="-538" y="520" fill="#FF6B76" font-family="${SANS}" font-size="40" font-weight="500">Full-stack developer</text>
<text x="-538" y="588" fill="#A1A1AA" font-family="${MONO}" font-size="28" letter-spacing="1">web apps · applications · games · 3D</text>
</g>
</g>
</svg>
`
}

if (out) {
  const master = readFileSync(new URL('../assets/studio.svg', import.meta.url), 'utf8')
  const weather = flags.weather ?? (await romeWeather())
  const festive = flags.christmas ? flags.christmas === 'yes' : isChristmas(new Date())
  writeFileSync(out, banner(master, { weather, festive }, 'desktop'))
  if (outMobile) writeFileSync(outMobile, banner(master, { weather, festive }, 'mobile'))
  console.log(`studio: ${weather}${festive ? ', christmas' : ''}`)
}
