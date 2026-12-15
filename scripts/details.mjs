// Small living details for the studio: steam from the mug, notes from
// the turntable, dust in the sunbeam by day, a shooting star on clear nights, a glitch on the handle.

const NOTE = '<path d="M0 0 a3.6 2.7 -20 1 1 -0.2 -1.4 V-15 q5 1.5 6 6.5 q-2.5 -2.6 -6 -2.6"/>'

const steam = (x, y) => `<g fill="none" stroke="rgb(200,206,220)" stroke-width="2.4" stroke-linecap="round">${
  [[-4, 0], [3, 1.7]].map(([dx, d]) => `<path class="steam" style="animation-delay:-${d}s" d="M${x + dx} ${y} q-5 -7 0 -14 t0 -14"/>`).join('')}</g>`

const notes = (x, y) => `<g fill="#FF6B76">${
  [0, 1, 2].map((i) => `<g transform="translate(${x + [-8, 10, 2][i]} ${y})"><g class="note" style="animation-delay:-${i * 2}s">${NOTE}</g></g>`).join('')}</g>`

const dust = () => {
  const MOTES = [[905, 560], [948, 610], [985, 530], [1020, 470], [870, 640], [930, 505], [1060, 440], [965, 655], [1000, 590]]
  return `<g fill="#FFF0D2">${MOTES.map(([x, y], i) =>
    `<circle class="mote" style="animation-delay:-${(i * 1.7).toFixed(1)}s" cx="${x}" cy="${y}" r="${1.4 + (i % 3) * 0.5}"/>`).join('')}</g>`
}

// Goes behind the window frame, clipped to the glass.
export const shootingStar = '<path class="star" d="M1100 296 l20 11.5" stroke="#F4F6FA" stroke-width="1.6" stroke-linecap="round"/>'

// Two coloured ghosts of the handle that flash for an instant every few seconds.
export function glitch(handle) {
  const ghost = (cls, fill) => handle.replace('<text ', `<text class="${cls}" aria-hidden="true" `).replace('fill="#FAFAFA"', `fill="${fill}"`).replace(/ clip-path="[^"]+"/, '')
  return ghost('gl g1', '#FF3B4E') + ghost('gl g2', '#4FD8EB') + handle
}

export function details({ phase, weather }) {
  const sunny = phase === 'day' && weather === 'clear'
  return {
    css: `@keyframes steam{0%{opacity:0;transform:translateY(5px)}35%{opacity:.5}100%{opacity:0;transform:translateY(-13px)}}
@keyframes note{0%{opacity:0;transform:translate(0,0) rotate(-8deg)}15%{opacity:.95}60%{transform:translate(-9px,-34px) rotate(10deg)}100%{opacity:0;transform:translate(5px,-62px) rotate(-6deg)}}
@keyframes mote{0%,100%{opacity:0;transform:none}50%{opacity:.75;transform:translate(-16px,-26px)}}
@keyframes star{0%,90%{opacity:0;transform:translate(-14px,-8px)}92%{opacity:1}96%,100%{opacity:0;transform:translate(48px,28px)}}
@keyframes gl{0%,93%,100%{opacity:0;transform:none}94%{opacity:.9;transform:translate(var(--d),2px)}95.5%{opacity:.9;transform:translate(calc(var(--d) * -.6),-3px)}97%{opacity:.8;transform:translate(var(--d),0)}98%{opacity:0}}
.steam{animation:steam 3.4s ease-out infinite}
.note{animation:note 6s linear infinite}
.mote{animation:mote 13s ease-in-out infinite}
.star{animation:star 15s linear infinite}
.gl{opacity:0;animation:gl 7s linear 2s infinite}.g1{--d:-8px}.g2{--d:8px}
@media (prefers-reduced-motion:reduce){.steam,.note,.mote,.star{display:none}}`,
    svg: `<g>${steam(946, 372)}${notes(578, 384)}${sunny ? dust() : ''}</g>`,
    star: phase === 'night' && weather === 'clear',
  }
}
