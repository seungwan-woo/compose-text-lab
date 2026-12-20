const root = document.querySelector('[data-recovery-labs]');
const cases = [
  {
    title: '25회 · IME 커서 좌표',
    ranges: [['창 X (px)', 10, 100, 5, 40], ['창 Y (px)', 25, 100, 5, 50],
      ['내부 스크롤 (px)', 0, 25, 5, 10], ['배율', 0.8, 1.4, 0.1, 1]],
    toggle: '좌표 변환 생략',
    describe([x, y, scroll, scale], broken) {
      const ax = x + 20 * scale, ay = y + (30 - scroll) * scale;
      const [bx, by] = broken ? [20, 30 - scroll] : [ax, ay];
      return '화면 좌표 (' + ax.toFixed(1) + ', ' + ay.toFixed(1) + ') · IME 전달 (' +
        bx.toFixed(1) + ', ' + by.toFixed(1) + ') · 오차 ' + Math.hypot(ax - bx, ay - by).toFixed(1) + ' px';
    },
  },
  {
    title: '26회 · 손글씨 감지 영역',
    ranges: [['가로 확장 (dp)', 0, 30, 5, 10], ['세로 확장 (dp)', 0, 60, 5, 40]],
    toggle: '확장 영역 표시',
    checked: true,
    describe([x, y], show) {
      return '입력칸 120 × 40 dp · ' + (show ? '감지 영역 ' + (120 + 2*x) + ' × ' + (40 + 2*y) + ' dp' : '확장 영역 숨김');
    },
  },
  {
    title: '27회 · IME와 커서 가시성',
    ranges: [['IME 높이 (px)', 60, 200, 5, 140], ['부모 스크롤 (px)', 0, 100, 5, 0],
      ['내부 스크롤 (px)', 0, 60, 5, 0]],
    toggle: 'IME 영역을 제외하도록 레이아웃 제한',
    describe([ime, outer, inner], limited) {
      const end = caretEnd(ime, outer, inner, limited);
      return '커서 하단 ' + end + ' px · IME 가림 ' + Math.max(0, end - (300 - ime)) + ' px';
    },
    action(inputs, limited) {
      const [ime, outer, inner] = inputs.map(input => input.valueAsNumber);
      const gap = Math.max(0, caretEnd(ime, outer, inner, limited) - (300 - ime));
      inputs[1].value = Math.min(100, outer + Math.ceil(gap / 5) * 5);
    },
  },
];

function caretEnd(ime, outer, inner, limited) {
  return (limited ? Math.min(235, 320 - ime) : 235) - outer - inner;
}

function add(parent, tag, text = '') {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}

for (const spec of cases) {
  const panel = add(root, 'fieldset');
  add(panel, 'legend', spec.title);
  const inputs = spec.ranges.map(([title, min, max, step, value]) => {
    const row = add(panel, 'p');
    const label = add(row, 'label', title + ' ');
    const input = add(label, 'input');
    Object.assign(input, {type: 'range', min, max, step, value});
    const valueText = add(row, 'span');
    input.addEventListener('input', () => { valueText.textContent = ' ' + input.value; });
    valueText.textContent = ' ' + input.value;
    return input;
  });
  const toggleLabel = add(panel, 'label', spec.toggle + ' ');
  const toggle = add(toggleLabel, 'input');
  Object.assign(toggle, {type: 'checkbox', checked: spec.checked ?? false});
  const out = add(add(panel, 'p'), 'output');
  out.setAttribute('aria-live', 'polite');
  const refresh = () => {
    out.textContent = spec.describe(inputs.map(input => input.valueAsNumber), toggle.checked);
  };
  function syncInputs() {
    for (const input of inputs) input.dispatchEvent(new Event('input'));
    refresh();
  }
  for (const input of [...inputs, toggle]) input.addEventListener('input', refresh);
  if (spec.action) add(panel, 'button', 'BringIntoView 개념 동작').addEventListener('click', () => {
    spec.action(inputs, toggle.checked);
    syncInputs();
  });
  add(panel, 'button', '초기화').addEventListener('click', () => {
    inputs.forEach((input, i) => { input.value = spec.ranges[i][4]; });
    toggle.checked = spec.checked ?? false;
    syncInputs();
  });
  refresh();
}
