// Puts the pictures in one SVG that moves from slide to slide, because GitHub doesn't run scripts in a README.

const WIDTH = 960
const SECONDS = 5
const TEXT = '-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'
const LOOKS = {
  light: { back: '#f1f2f6', text: '#1b1c21', dim: '#5f636e', line: '#d5d8df', sidebar: '#eaebf0' },
  dark: { back: '#161b22', text: '#f0f1f4', dim: '#a0a5b0', line: '#3a3f49', sidebar: '#1c1d1e' },
}

/** `slides` are { title, text, pictures, pointer }. Several pictures take turns within a slide. */
export function carousel(slides, theme, window) {
  const look = LOOKS[theme]
  const width = 880
  const scale = width / window.width
  const height = Math.round(window.height * scale)
  const [left, top] = [(WIDTH - width) / 2, 88]
  const total = top + height + 52
  const share = 100 / slides.length
  const percent = part => `${(share * part).toFixed(2)}%`

  const drawn = slides.map(({ title, text, pictures, pointer }, index) => {
    const images = pictures.map((picture, place) =>
      `<image${place ? ` class="turn t${place}"` : ''} href="${picture}" width="${width}" height="${height}" preserveAspectRatio="xMidYMid slice"/>`)
    // macOS draws these buttons, and the sidebar's color, so they aren't in the app's own picture.
    const lights = ['#ff5f57', '#febc2e', '#28c840'].map((color, place) => `<circle cx="${(18 + place * 20) * scale}" cy="${24 * scale}" r="${6 * scale}" fill="${color}"/>`)
    const mouse = pointer && `<g transform="translate(${pointer.x * scale} ${pointer.y * scale})"><path transform="scale(1.3)" d="M0 0v17l4.2-3.8 2.8 6.4 3-1.3-2.8-6.2h5.8z" fill="#111" stroke="#fff" stroke-width="1.3" stroke-linejoin="round"/>${
      pointer.key ? `<g transform="translate(26 -4)"><rect width="30" height="28" rx="7" fill="#fff" stroke="#5f636e"/><text x="15" y="20" font-size="15" font-weight="600" text-anchor="middle" fill="#1b1c21">${pointer.key}</text></g>` : ''}</g>`
    return `<g class="slide s${index}"><text x="${WIDTH / 2}" y="42" class="title">${title}</text><text x="${WIDTH / 2}" y="68" class="text">${text}</text>`
      + `<g transform="translate(${left} ${top})"><g clip-path="url(#window)"><rect width="${width}" height="${height}" fill="${look.sidebar}"/>${images.join('')}${lights.join('')}${mouse || ''}</g><rect width="${width}" height="${height}" rx="12" fill="none" stroke="${look.line}"/></g></g>`
  })
  const dots = slides.map((_, index) => `<circle class="dot s${index}" cx="${WIDTH / 2 + (index - (slides.length - 1) / 2) * 20}" cy="${total - 26}" r="4.5"/>`)

  const turns = Math.max(...slides.map(slide => slide.pictures.length))
  const style = `text{font-family:${TEXT};fill:${look.text}}.title,.text{text-anchor:middle}.title{font-size:24px;font-weight:700}.text{font-size:15px;fill:${look.dim}}
.slide{opacity:0;animation:slide ${SECONDS * slides.length}s infinite both}.slide:first-child{opacity:1}
.dot{fill:${look.dim};opacity:.35;animation:dot ${SECONDS * slides.length}s infinite both}.dot:first-child{opacity:1}
@keyframes slide{0%{opacity:0;transform:translateX(50px)}${percent(0.09)},${percent(0.95)}{opacity:1;transform:none}${percent(1.03)},100%{opacity:0;transform:translateX(-50px)}}
@keyframes dot{0%,${percent(1.03)},100%{opacity:.35}${percent(0.09)},${percent(0.95)}{opacity:1}}
${slides.map((_, index) => `.s${index}{animation-delay:${index * SECONDS - 0.45}s}`).join('')}
.turn{opacity:0;animation:${SECONDS}s infinite -0.45s}
${Array.from({ length: turns - 1 }, (_, index) => {
    const start = (100 * (index + 1)) / turns
    return `.t${index + 1}{animation-name:t${index + 1}}@keyframes t${index + 1}{0%,${start.toFixed(1)}%{opacity:0}${(start + 5).toFixed(1)}%,98%{opacity:1}100%{opacity:0}}`
  }).join('\n')}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}`

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${WIDTH} ${total}" width="${WIDTH}" height="${total}" role="img" aria-label="Some of what Beeper Nishly adds">
<style>${style}</style><clipPath id="window"><rect width="${width}" height="${height}" rx="12"/></clipPath>
<rect width="${WIDTH}" height="${total}" rx="18" fill="${look.back}"/><g>${drawn.join('\n')}</g><g>${dots.join('')}</g></svg>\n`.replace(/\d+\.\d{3,}/g, number => String(Math.round(number * 100) / 100))
}
