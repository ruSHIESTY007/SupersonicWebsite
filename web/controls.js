// Apple-style slider controls (HIG: track fills from the minimum to the thumb,
// min/max labelled at the ends, paired with a text field and a stepper).
export const PARAMETRIC = [
  {key: 'mach', label: 'Freestream Mach', unit: 'M∞', min: 1.01, max: 10, step: .01, value: 2, nudge: .1},
  {key: 'included_angle', label: 'Included wedge angle', unit: 'deg', min: .1, max: 45, step: .1, value: 12, nudge: 1},
  {key: 'alpha', label: 'Angle of attack', unit: 'deg', min: -25, max: 25, step: .1, value: 3, nudge: 1},
  {key: 'temperature', label: 'Static temperature', unit: 'K', min: 100, max: 1000, step: .01, value: 293.15, nudge: 10},
];
export const DRAW = [
  {key: 'mach', label: 'Freestream Mach', unit: 'M∞', min: 1.01, max: 10, step: .01, value: 2, nudge: .1},
  {key: 'pitch', label: 'Pitch (nose up)', unit: 'deg', min: -25, max: 25, step: .1, value: 0, nudge: 1},
  {key: 'temperature', label: 'Static temperature', unit: 'K', min: 100, max: 1000, step: .01, value: 293.15, nudge: 10},
];

const clamp = (v, d) => Math.min(d.max, Math.max(d.min, v));
const decimals = step => (String(step).split('.')[1] || '').length;

export function createControls(container, definitions, onChange, idPrefix = '') {
  const inputs = {};
  for (const d of definitions) {
    const id = idPrefix + d.key;
    const el = document.createElement('div');
    el.className = 'control';
    el.innerHTML = `
      <div class="control-title"><label for="${id}">${d.label}</label><span>${d.unit}</span></div>
      <div class="control-row">
        <input class="slider" type="range" aria-label="${d.label} slider" min="${d.min}" max="${d.max}" step="${d.step}" value="${d.value}">
        <input id="${id}" name="${d.key}" type="number" required min="${d.min}" max="${d.max}" step="${d.step}" value="${d.value}">
        <div class="stepper" role="group" aria-label="Adjust ${d.label}">
          <button type="button" data-dir="1" aria-label="Increase ${d.label}"></button>
          <button type="button" data-dir="-1" aria-label="Decrease ${d.label}"></button>
        </div>
        <div class="range-labels" aria-hidden="true"><span>${d.min}</span><span>${d.max}</span></div>
      </div>`;
    const [slider, number] = el.querySelectorAll('input');
    const paint = () => slider.style.setProperty('--fill', `${(slider.value - d.min) / (d.max - d.min) * 100}%`);
    const set = (value, source) => {
      if (source !== slider) slider.value = value;
      if (source !== number) number.value = value;
      paint();
      onChange(d.key);
    };
    slider.addEventListener('input', () => set(slider.value, slider));
    number.addEventListener('input', () => set(number.value, number));
    for (const button of el.querySelectorAll('.stepper button')) {
      button.addEventListener('click', () => {
        const next = clamp(Number(number.value) + Number(button.dataset.dir) * d.nudge, d);
        set(next.toFixed(decimals(d.step)), null);
      });
    }
    paint();
    inputs[d.key] = number;
    container.append(el);
  }
  return {
    values: () => Object.fromEntries(Object.entries(inputs).map(([k, input]) => [k, Number(input.value)])),
    valid: () => Object.values(inputs).every(input => input.checkValidity()),
  };
}
