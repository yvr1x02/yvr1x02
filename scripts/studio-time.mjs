// Writes the studio banner for this moment in Rome: the hour (day, dusk, night), the weather
// behind the window and, from 8 December to 6 January, the Christmas lights.
// The night version is the master in assets/studio.svg; the others are derived from it.
// Usage: node scripts/studio-time.mjs <out.svg> [--phase=day|dusk|night]
//          [--weather=clear|clouds|rain|snow] [--christmas=yes|no]
import { readFileSync, writeFileSync } from 'node:fs'
import { parseArgs } from 'node:util'
import { christmas, isChristmas } from './christmas.mjs'
import { details, glitch, shootingStar } from './details.mjs'
import { romeWeather } from './weather.mjs'

const { values: flags, positionals: [out] } = parseArgs({
  allowPositionals: true,
  options: { phase: { type: 'string' }, weather: { type: 'string' }, christmas: { type: 'string' } },
})

export function phaseAt(date) {
  const hour = Number(
    new Intl.DateTimeFormat('en-GB', { hour: 'numeric', hourCycle: 'h23', timeZone: 'Europe/Rome' }).format(date)
  )
  if (hour >= 8 && hour < 18) return 'day'
  if ((hour >= 6 && hour < 8) || (hour >= 18 && hour < 21)) return 'dusk'
  return 'night'
}

const GLASS = 'd="M1096 401.9 L1156.4 436.7 L1156.4 309.9 L1096 275 Z" fill="rgb(13,16,24)"'

// Hex colours are final; every rgb() in the master goes through the phase's tone.
const PHASES = {
  day: {
    tone: [0.6, [1.05, 1, 0.92]],
    sky: [['0', '#769ECC'], ['1', '#C4D2E2']],
    city: '#4E5C70',
    beam: ['#FFF0D2', 0.3, 0.1],
    lamp: false,
    light: ['#D6E0F0', 0.5],
  },
  dusk: {
    tone: [0.8, [1.06, 0.97, 0.95]],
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
    s = s.replaceAll('fill="url(&quot;#room-moon-halo&quot;)"', 'fill="none"')
    s = replaceOnce(s, 'opacity="0.85" fill="rgb(228,228,231)"', 'opacity="0" fill="rgb(228,228,231)"')
  }
  if (weather === 'snow') {
    s = replaceOnce(s, '<defs><linearGradient id="sky"', `<defs>${SNOW}<linearGradient id="sky"`)
    s = replaceOnce(s, 'class="rain" fill="url(&quot;#room-rain&quot;)"', 'class="rain snow" fill="url(#snow)"')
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
    // Daylight from the window brightens the pool of light on the floor.
    s = replaceOnce(s,
      '<radialGradient id="room-cool-pool"><stop offset="0" stop-color="rgb(174,191,224)" stop-opacity="0.3"></stop>',
      `<radialGradient id="room-cool-pool"><stop offset="0" stop-color="${p.light[0]}" stop-opacity="${p.light[1]}"></stop>`)
    s = s.replace('An isometric studio at night', phase === 'day' ? 'An isometric studio by day' : 'An isometric studio at dusk')
  }

  // Drawn on top of the room, under its vignette.
  const extras = [details({ phase, weather }), ...(festive ? [christmas()] : [])]
  const REDUCED = '@media (prefers-reduced-motion'
  s = replaceOnce(s, REDUCED, `${extras.map((e) => e.css).join('\n')}\n${REDUCED}`)
  const VIGNETTE = '<rect x="-1000" y="-1000" width="3440" height="2900" fill="url(&quot;#room-vignette&quot;)">'
  s = replaceOnce(s, VIGNETTE, extras.map((e) => e.svg).join('') + VIGNETTE)
  if (extras[0].star) {
    const SKY = '<g clip-path="url(#room-clip-glass)"><path d="M1086 185'
    s = replaceOnce(s, SKY, SKY.replace('<path', `${shootingStar}<path`))
  }
  const HANDLE = s.match(/<text x="-540"[^>]*>yvr1x02<\/text>/)?.[0]
  if (!HANDLE) throw new Error('studio.svg changed: missing the handle')
  s = s.replace(HANDLE, glitch(HANDLE))

  return p ? tone(s, p.tone) : s
}

if (out) {
  const master = readFileSync(new URL('../assets/studio.svg', import.meta.url), 'utf8')
  const now = new Date()
  const phase = flags.phase ?? phaseAt(now)
  const weather = flags.weather ?? (await romeWeather())
  const festive = flags.christmas ? flags.christmas === 'yes' : isChristmas(now)
  writeFileSync(out, studioFor(master, { phase, weather, festive }))
  console.log(`studio: ${phase}, ${weather}${festive ? ', christmas' : ''}`)
}
