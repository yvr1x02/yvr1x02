// Draws Yuyu skating through a pixel art skatepark at night. It closes the README.
// Everything is measured in the sprite's own pixels, so that he and the park share one grain.
// Usage: node scripts/skate.mjs <out.svg> <out-mobile.svg>
import { readFileSync, writeFileSync } from 'node:fs'

const [out, outMobile] = process.argv.slice(2)
const asset = (name) => readFileSync(new URL(`../assets/${name}`, import.meta.url))
const png = (name) => `data:image/png;base64,${asset(name).toString('base64')}`

const PARK = JSON.parse(asset('skatepark.json'))
// How much of the park shows at once.
const VIEWS = { desktop: PARK.width, mobile: 352 }

function draw(width) {
  const run = JSON.parse(asset('yuyu-skate-run.json'))
  const { x: xs, y: ys, frameWidth: fw, frameHeight: fh, columns, fps } = run
  const rows = Math.ceil(run.frames / columns)
  const loop = run.frames / fps
  // Where he is: a stop every six frames on the flat, every two on the ramps and in the air.
  const stops = xs.map((_, f) => f).filter((f) => f % 6 === 0 || ((ys[f] || ys[f - 1] || ys[f + 1]) && f % 2 === 0))
  const path = (at) => [...stops, run.frames]
    .map((f) => `${+((f / run.frames) * 100).toFixed(2)}%{transform:translate(${at(f % run.frames)})}`).join('')
  const ride = path((f) => `${(xs[f] - run.boardCenterX).toFixed(1)}px,${(-ys[f]).toFixed(1)}px`)

  // On a phone the view follows him: his place averaged over two seconds, inside the park.
  const follows = width < PARK.width
  const SPAN = 20
  const middle = (f) => {
    let sum = 0
    for (let k = -SPAN; k <= SPAN; k++) sum += xs[(f + k + run.frames) % run.frames]
    return Math.min(PARK.width - width / 2, Math.max(width / 2, sum / (2 * SPAN + 1)))
  }
  const camera = follows
    ? [...Array(Math.ceil(run.frames / 8)).keys()].map((i) => i * 8).concat(run.frames)
      .map((f) => `${+((f / run.frames) * 100).toFixed(2)}%{transform:translateX(${(width / 2 - middle(f % run.frames)).toFixed(1)}px)}`).join('')
    : ''

  const rect = (x, y, w, h, fill, rest = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"${rest}/>`
  const railX = run.rail[0], railW = run.rail[1] - run.rail[0]
  const railY = PARK.floor - run.railHeight + 1
  const rail = [8, Math.round(railW / 2), railW - 11].map((x) =>
    rect(railX + x, railY, 2, run.railHeight, '#B8B2D0') + rect(railX + x - 3, PARK.floor, 8, 1, '#231A3C')).join('')
    + rect(railX, railY, railW, 1, '#FFD9DC') + rect(railX, railY + 1, railW, 2, '#FF4D5E') + rect(railX, railY + 3, railW, 1, '#8E1E2A')

  // --- what moves in the park ---
  const late = (seconds) => ` style="animation-delay:-${seconds.toFixed(1)}s"`
  const layer = (name, rest = '') => `<image href="${png(`skatepark-${name}.png`)}" width="${PARK.width}" height="${PARK.height}" style="image-rendering:pixelated"${rest}/>`

  const stars = [[470, 12], [386, 30], [512, 18], [566, 9], [632, 26], [92, 14], [214, 24], [40, 34], [690, 12], [300, 20], [600, 14]]
    .map(([x, y], i) => rect(x, y, 1, 1, '#FFFFFF', ` class="star"${late(i * 0.7)}`)).join('')
  const shooting = '<g class="shooting"><path d="M0 0h2v1h2v1h2v1h2v1h2" fill="none" stroke="#D9D4F0"/><rect x="-1" y="-1" width="2" height="2" fill="#FFFFFF"/></g>'
  const plane = `<g class="plane">${rect(0, 0, 3, 1, '#8D86B8')}${rect(1, 0, 1, 1, '#FF4D5E', ' class="beacon"')}</g>`

  // Windows going on and off across the city: a dark pane over a lit one.
  const windows = PARK.windows.map(([x, y], i) => rect(x, y, 2, 3, '#241A42', ` class="window"${late((i * 5.3) % 17)}`)).join('')

  const car = (x) => `<g transform="translate(${x} 0)">${rect(0, 0, 50, 15, '#4A4374')}${rect(0, 0, 50, 1, '#8F88B4')}${rect(0, 10, 50, 2, '#D62839')}${rect(0, 14, 50, 1, '#231A3C')}`
    + `${[4, 12, 20, 32, 40].map((w) => rect(w, 3, 6, 5, '#FFE2A0')).join('')}${rect(27, 2, 4, 11, '#38315C')}${rect(50, 11, 2, 2, '#231A3C')}</g>`
  const train = `<g class="train">${rect(-26, 9, 26, 3, '#FFE2A0', ' opacity=".18"')}${rect(-1, 9, 2, 3, '#FFF3CF')}${[0, 52, 104, 156].map(car).join('')}</g>`

  const moths = [[495, 56, 0], [500, 53, 1.1], [145, 55, 0.4], [150, 58, 1.7]]
    .map(([x, y, t]) => rect(x, y, 1, 1, '#FFF3CF', ` class="moth"${late(t)}`)).join('')
  const music = [565, 573].map((x) => rect(x - 1, 126, 3, 3, '#F2C14E', ' class="beat"')).join('')
    + [[558, 0], [571, 0.8], [579, 1.6]].map(([x, t]) => `<path class="note" d="M${x} 117v-5h3v4" fill="none" stroke="#FFD9DC"${late(t)}/>`).join('')
  const machine = [0, 1, 2, 3].map((i) => rect(450, 104 + i * 7, 15, 7, '#FFFFFF', ` class="shelf"${late(2.4 - i * 0.6)}`)).join('')
  const puddles = [[238, 172, 14], [252, 176, 10], [583, 174, 10], [594, 178, 8]]
    .map(([x, y, w], i) => rect(x, y, w, 1, '#8D88D0', ` class="ripple"${late(i * 0.5)}`)).join('')
  const LEAVES = ['#D98A3D', '#C4573A', '#E0B04A']
  const leaves = [[147, 9, 0], [163, 11, 3.2], [155, 8, 5.1], [172, 12, 7.4], [150, 10, 6.3], [168, 9, 1.8], [177, 13, 10.2]]
    .map(([y, t, wait], i) => `<g class="gust" style="animation-duration:${t}s;animation-delay:-${wait}s"><path class="leaf" d="M0 ${y}h2v1h1" fill="none" stroke="${LEAVES[i % 3]}"${late(i * 0.3)}/></g>`).join('')

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${PARK.height}" role="img" aria-labelledby="t">
<title id="t">Yuyu, a pixel art character, skates in a park at night: flips, grinds and slides on a red rail, a manual, and the two ramps.</title>
<style>
@keyframes ride{${ride}}${follows ? `\n@keyframes camera{${camera}}` : ''}
@keyframes cols{to{transform:translateX(-${fw * columns}px)}}
@keyframes rows{to{transform:translateY(-${fh * rows}px)}}
@keyframes star{0%,60%{opacity:0}80%{opacity:1}100%{opacity:0}}
@keyframes clouds{to{transform:translateX(-${PARK.width}px)}}
@keyframes shooting{0%,88%{opacity:0;transform:translate(600px,4px)}89%{opacity:1}96%{opacity:1}98%,100%{opacity:0;transform:translate(470px,58px)}}
@keyframes plane{from{transform:translate(-10px,30px)}to{transform:translate(${PARK.width + 10}px,12px)}}
@keyframes beacon{50%{fill:#5E578C}}
@keyframes window{0%,45%{opacity:0}46%,100%{opacity:1}}
@keyframes train{0%,8%{transform:translate(${PARK.width + 30}px,60px)}62%,100%{transform:translate(-240px,60px)}}
@keyframes lamp{0%,62%,65%,67%,71%,90%,92%,100%{opacity:1}63%,64%,66%,69%,91%{opacity:.25}}
@keyframes beat{0%,45%{opacity:1}50%,100%{opacity:0}}
@keyframes note{0%{opacity:0;transform:none}15%{opacity:1}35%{transform:translate(3px,-7px)}65%{opacity:1;transform:translate(-2px,-15px)}100%{opacity:0;transform:translate(2px,-24px)}}
@keyframes shelf{0%,70%,100%{opacity:0}80%{opacity:.45}}
@keyframes ripple{50%{transform:translateX(7px) scaleX(.5)}}
@keyframes gust{from{transform:translateX(${PARK.width + 20}px)}to{transform:translateX(-20px)}}
@keyframes leaf{25%{transform:translateY(-6px)}50%{transform:translateY(-2px) scaleX(-1)}75%{transform:translateY(-9px)}}
@keyframes moth{25%{transform:translate(4px,-3px)}50%{transform:translate(1px,4px)}75%{transform:translate(-4px,0)}}
.yuyu{animation:ride ${loop}s linear infinite}${follows ? `\n.camera{animation:camera ${loop}s linear infinite}` : ''}
.cols{animation:cols ${columns / fps}s steps(${columns}) infinite}
.rows{animation:rows ${(rows * columns) / fps}s steps(${rows}) infinite}
.star{opacity:0;animation:star 4s linear infinite}
.clouds{animation:clouds 70s linear infinite}
.shooting{animation:shooting 11s linear infinite}
.plane{animation:plane 34s linear -12s infinite}
.beacon{animation:beacon 1s steps(1) infinite}
.window{animation:window 17s steps(1) infinite}
.train{animation:train 13s linear infinite}
.lamp{animation:lamp 7s steps(1) infinite}
.beat{animation:beat .5s steps(1) infinite}
.note{opacity:0;animation:note 2.4s linear infinite}
.shelf{opacity:0;animation:shelf 2.4s linear infinite}
.ripple{transform-box:fill-box;transform-origin:center;animation:ripple 2.6s steps(6) infinite}
.gust{animation:gust 10s linear infinite}
.leaf{transform-box:fill-box;transform-origin:center;animation:leaf 1.4s steps(5) infinite}
.moth{animation:moth 2.3s steps(9) infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.yuyu{transform:translateX(${240 - run.boardCenterX}px)}.camera{transform:translateX(-64px)}.train,.plane,.shooting,.gust,.window{display:none}}
</style>
<defs><clipPath id="card"><rect width="${width}" height="${PARK.height}" rx="14"/></clipPath></defs>
<g clip-path="url(#card)">
<g class="camera">
${layer('sky')}
${stars}${shooting}${plane}
<g class="clouds"><g id="clouds">${layer('clouds')}</g><use href="#clouds" x="${PARK.width}"/></g>
${layer('city')}
${windows}
${train}
${layer('park')}
${layer('lamp', ' class="lamp"')}
${moths}${music}${machine}${puddles}
${rail}
<g class="yuyu"><svg y="${PARK.floor - run.groundY}" width="${fw}" height="${fh}" viewBox="0 0 ${fw} ${fh}" overflow="hidden"><g class="rows"><image class="cols" href="${png('yuyu-skate-run.png')}" width="${fw * columns}" height="${fh * rows}" style="image-rendering:pixelated"/></g></svg></g>
${leaves}
</g>
</g>
</svg>
`
}

writeFileSync(out, draw(VIEWS.desktop))
if (outMobile) writeFileSync(outMobile, draw(VIEWS.mobile))
console.log('skate: done')
