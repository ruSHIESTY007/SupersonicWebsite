// Apple-style slider controls (HIG: track fills from the minimum to the thumb,
// min/max labelled at the ends, paired with a text field and a stepper).
export const PARAMETRIC = [
  {key: 'mach', label: 'Freestream Mach', unit: 'M∞', min: 1.01, max: 10, step: .01, fieldStep: .001, value: 2, nudge: .1},
  {key: 'included_angle', label: 'Included wedge angle', unit: 'deg', min: .1, max: 45, step: .1, value: 12, nudge: 1},
  {key: 'alpha', label: 'Angle of attack', unit: 'deg', min: -25, max: 25, step: .1, value: 3, nudge: 1},
  {key: 'temperature', label: 'Static temperature', unit: 'K', min: 100, max: 1000, step: .01, value: 293.15, nudge: 10},
];
export const DRAW = [
  {key: 'mach', label: 'Freestream Mach', unit: 'M∞', min: 1.01, max: 10, step: .01, fieldStep: .001, value: 2, nudge: .1},
  {key: 'pitch', label: 'Pitch (nose up)', unit: 'deg', min: -25, max: 25, step: .1, value: 0, nudge: 1},
  {key: 'temperature', label: 'Static temperature', unit: 'K', min: 100, max: 1000, step: .01, value: 293.15, nudge: 10},
];

const clamp = (v, min, max) => Math.min(max, Math.max(min, v));
const decimals = step => (String(step).split('.')[1] || '').length;

// M = V / √(γRT), so at a fixed airspeed V the temperature sets Mach. Changing the
// temperature moves the Mach dial; changing Mach keeps the temperature and sets a new V.
function linkMachToTemperature(mach, temperature) {
  let kelvin = temperature.value();                 // last valid temperature
  let speed = mach.value() * Math.sqrt(kelvin);     // V / √(γR): both constants cancel out
  let solvable = null;                              // [low, high] Mach with a solution, from the server
  const temperatureAt = m => (speed / m) ** 2;
  // Red: Mach would leave its dial, so the slider stops. Amber: the slider still
  // moves, but the solver has no attached solution there.
  const limit = () => {
    const [lo, hi] = temperature.limit(temperatureAt(mach.max), temperatureAt(mach.min));
    const [slow, fast] = solvable ?? [mach.min, mach.max];
    const cold = fast < mach.max ? temperatureAt(fast) : lo, hot = slow > mach.min ? temperatureAt(slow) : hi;
    temperature.caution(cold, hot);
    temperature.note([
      'Hotter air lowers Mach at a fixed airspeed.',
      cold > lo && `Amber: no solution below ${Math.ceil(cold)} K (Mach ${fast.toFixed(2)}).`,
      hot < hi && `Amber: no solution above ${Math.floor(hot)} K (Mach ${slow.toFixed(2)}).`,
      lo > temperature.min && `Red: Mach over ${mach.max} below ${lo} K.`,
      hi < temperature.max && `Red: Mach under ${mach.min} above ${hi} K.`,
    ].filter(Boolean).join('\n'));
  };
  limit();
  const onEdit = key => {
    if (key === 'temperature' && temperature.valid()) {
      kelvin = temperature.value();
      mach.show(speed / Math.sqrt(kelvin));
    } else if (key === 'mach' && mach.valid()) {
      temperature.limit(temperature.min, temperature.max);  // the old airspeed's limits no longer apply
      if (temperature.valid()) kelvin = temperature.value();
      speed = mach.value() * Math.sqrt(kelvin);
      limit();
    }
  };
  return {onEdit, setMachRange(range) { solvable = range; limit(); }};
}

export function createControls(container, definitions, onChange, idPrefix = '') {
  const controls = {};
  let link = null;
  for (const d of definitions) {
    const id = idPrefix + d.key;
    const fieldStep = d.fieldStep ?? d.step;
    const el = document.createElement('div');
    el.className = 'control';
    el.innerHTML = `
      <div class="control-title"><label for="${id}">${d.label}</label><span>${d.unit}</span></div>
      <div class="control-row">
        <input class="slider" type="range" aria-label="${d.label} slider" aria-describedby="${id}-note" min="${d.min}" max="${d.max}" step="${d.step}" value="${d.value}">
        <input id="${id}" name="${d.key}" type="number" required aria-describedby="${id}-note" min="${d.min}" max="${d.max}" step="${fieldStep}" value="${d.value}">
        <div class="stepper" role="group" aria-label="Adjust ${d.label}">
          <button type="button" data-dir="1" aria-label="Increase ${d.label}"></button>
          <button type="button" data-dir="-1" aria-label="Decrease ${d.label}"></button>
        </div>
        <div class="range-labels" aria-hidden="true"><span>${d.min}</span><span>${d.max}</span></div>
      </div>
      <p class="control-note" id="${id}-note"></p>`;
    const [slider, number] = el.querySelectorAll('input');
    const note = el.querySelector('.control-note');
    const position = v => `${(v - d.min) / (d.max - d.min) * 100}%`;
    let lo = d.min, hi = d.max;                     // usable range, narrowed by limit()
    // Moves the slider to match the field. The thumb never enters the red part of the track.
    const paint = () => {
      slider.value = clamp(number.value, lo, hi);
      slider.style.setProperty('--fill', position(slider.value));
    };
    const set = value => {
      if (value !== number.value) number.value = value;
      paint();
      link?.onEdit(d.key);
      onChange(d.key);
    };
    slider.addEventListener('input', () => set(clamp(slider.value, lo, hi)));
    number.addEventListener('input', () => set(number.value));
    for (const button of el.querySelectorAll('.stepper button')) {
      button.addEventListener('click', () => {
        const next = clamp(Number(number.value) + Number(button.dataset.dir) * d.nudge, lo, hi);
        set(next.toFixed(decimals(d.step)));
      });
    }
    paint();
    controls[d.key] = {
      min: d.min, max: d.max,
      value: () => Number(number.value),
      valid: () => number.checkValidity(),
      show(value) { number.value = value.toFixed(decimals(fieldStep)); paint(); },
      note(text) { note.textContent = text; },
      // Narrows the usable range, rounded inward to whole steps, and marks the rest red.
      limit(min, max) {
        const scale = 10 ** decimals(d.step), rounding = 1e-6;
        lo = Math.max(d.min, Math.ceil(min * scale - rounding) / scale);
        hi = Math.min(d.max, Math.floor(max * scale + rounding) / scale);
        number.min = lo;
        number.max = hi;
        slider.style.setProperty('--lo', position(lo));
        slider.style.setProperty('--hi', position(hi));
        paint();
        return [lo, hi];
      },
      // Marks the usable range outside [min, max] amber without blocking it.
      caution(min, max) {
        slider.style.setProperty('--caution-lo', position(clamp(min, d.min, d.max)));
        slider.style.setProperty('--caution-hi', position(clamp(max, d.min, d.max)));
      },
    };
    container.append(el);
  }
  link = linkMachToTemperature(controls.mach, controls.temperature);
  return {
    values: () => Object.fromEntries(Object.entries(controls).map(([key, control]) => [key, control.value()])),
    valid: () => Object.values(controls).every(control => control.valid()),
    setMachRange: link.setMachRange,
  };
}
