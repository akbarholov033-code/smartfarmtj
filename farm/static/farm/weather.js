const region = document.querySelector('#weather-region');
const forecast = document.querySelector('#forecast');
let activeRequest;
function condition(code) {
  if (code === 0) return ['☀️','Clear'];
  if (code <= 3) return ['⛅','Cloudy'];
  if (code <= 48) return ['🌫️','Fog'];
  if (code >= 95) return ['⛈️','Thunderstorm'];
  if ((code >= 71 && code <= 77) || code >= 85) return ['🌨️','Snow'];
  return ['🌧️',code <= 57 ? 'Drizzle' : 'Rain'];
}
async function loadForecast() {
  activeRequest?.abort();
  const controller = new AbortController();
  activeRequest = controller;
  const timeout = setTimeout(() => controller.abort(), 10000);
  forecast.textContent = 'Loading forecast…';
  forecast.setAttribute('aria-busy','true');
  const [latitude, longitude] = region.value.split(',');
  const query = new URLSearchParams({latitude, longitude, timezone:'Asia/Dushanbe',
    current:'temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code',
    daily:'temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code'});
  try {
    const response = await fetch('https://api.open-meteo.com/v1/forecast?' + query,{signal:controller.signal});
    if (!response.ok) throw Error();
    const {current:c, daily:d} = await response.json();
    if (!Object.values(c).every(v => v != null) || d.time.length !== 7 ||
        !['temperature_2m_max','temperature_2m_min','precipitation_probability_max','weather_code']
          .every(key => d[key].length === 7 && d[key].every(Number.isFinite))) throw Error();
    if (activeRequest !== controller) return;
    forecast.textContent = condition(c.weather_code).join(' ') + ' · ' + c.temperature_2m + ' °C · Humidity ' + c.relative_humidity_2m + '% · Wind ' + c.wind_speed_10m + ' km/h · Rain today ' + d.precipitation_probability_max[0] + '%';
    const strip = document.createElement('div');
    strip.className = 'forecast-days';
    d.time.forEach((date,i) => {
      const tile = document.createElement('div');
      const [icon, label] = condition(d.weather_code[i]);
      const low = d.temperature_2m_min[i], high = d.temperature_2m_max[i];
      for (const [tag, value] of [['b',date.slice(5)],['i',icon],['small',label],['small',low+'° / '+high+'°'],['small','Rain '+d.precipitation_probability_max[i]+'%']]) {
        const el = document.createElement(tag);
        el.textContent = value;
        tile.append(el);
      }
      const alerts = [low <= 0 && 'Frost risk', high >= 35 && 'Heat risk', d.precipitation_probability_max[i] >= 70 && 'Rain likely'].filter(Boolean);
      if (alerts.length) tile.append(alerts.join(' · '));
      strip.append(tile);
    });
    forecast.append(strip);
  } catch {
    if (activeRequest === controller) forecast.textContent = 'Forecast unavailable. Please try again.';
  } finally {
    clearTimeout(timeout);
    if (activeRequest === controller) forecast.removeAttribute('aria-busy');
  }
}
region.addEventListener('change',loadForecast);
loadForecast();
