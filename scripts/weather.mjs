// The weather in Rome right now, from Open-Meteo (free, no key): clear, clouds, rain or snow.
// If the service does not answer, the window shows a clear sky and the banner is still drawn.
const URL_NOW = 'https://api.open-meteo.com/v1/forecast?latitude=41.89&longitude=12.48&current=weather_code'

// WMO weather codes: https://open-meteo.com/en/docs
export function weatherFor(code) {
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return 'snow'
  if (code >= 51) return 'rain'
  return code >= 3 ? 'clouds' : 'clear'
}

export async function romeWeather() {
  try {
    const res = await fetch(URL_NOW, { signal: AbortSignal.timeout(10_000) })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const code = (await res.json()).current?.weather_code
    if (!Number.isInteger(code)) throw new Error('no weather code')
    return weatherFor(code)
  } catch (error) {
    console.warn(`weather: ${error.message}, using a clear sky`)
    return 'clear'
  }
}
