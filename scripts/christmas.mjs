// Christmas in the studio: lights along the top of both walls.
export function isChristmas(date) {
  const [day, month] = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'numeric', timeZone: 'Europe/Rome' })
    .format(date).split('/').map(Number)
  return (month === 12 && day >= 8) || (month === 1 && day <= 6)
}

const BULBS = ['#FF5263', '#FFC861', '#5FD08A', '#6FB4FF']
const R = 3.4
const bulb = (x, y, i) =>
  `<g class="xl x${i % 3}" fill="${BULBS[i % 4]}"><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${R * 3}" opacity="0.2"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${R}"/></g>`

// Swags of wire between two points on a wall, with bulbs hanging from them.
function lights([x1, y1], [x2, y2], offset) {
  const SWAGS = 5, PER = 5, SAG = 20
  let wire = '', bulbs = ''
  for (let s = 0; s < SWAGS; s++) {
    const p = (t) => {
      const k = (s + t) / SWAGS
      return [x1 + (x2 - x1) * k, y1 + (y2 - y1) * k + SAG * 4 * t * (1 - t)]
    }
    const [a, b] = [p(0), p(1)]
    const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + SAG * 2]
    wire += `M${a.map((n) => n.toFixed(1)).join(' ')} Q${mid.map((n) => n.toFixed(1)).join(' ')} ${b.map((n) => n.toFixed(1)).join(' ')} `
    for (let i = 0; i < PER; i++) {
      const [x, y] = p((i + 0.5) / PER)
      bulbs += bulb(x, y + 3, offset + s * PER + i)
    }
  }
  return `<path d="${wire.trim()}" fill="none" stroke="rgb(30,42,36)" stroke-width="1.6"/>${bulbs}`
}

export function christmas() {
  return {
    css: `@keyframes twinkle{50%{opacity:.3}}
.xl{animation:twinkle 3s ease-in-out infinite}
.x1{animation-delay:-1s} .x2{animation-delay:-2s}`,
    svg: `<g>${lights([272, 290], [720, 31], 0)}${lights([720, 31], [1168, 290], 25)}</g>`,
  }
}
