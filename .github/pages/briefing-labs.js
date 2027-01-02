// Each branch describes a browser illustration and avoids claims about platform execution.
for (const lab of document.querySelectorAll('[data-briefing-lab]')) {
  const output = lab.querySelector('output');
  const control = name => lab.querySelector(`[name="${name}"]`);
  const number = name => Number(control(name).value);

  if (lab.dataset.briefingLab === 'text41') {
    lab.querySelector('button').addEventListener('click', () => {
      control('radius').value = '8';
      control('merge').checked = true;
      update();
    });
  }
  if (lab.dataset.briefingLab === 'text57') {
    lab.querySelector('button').addEventListener('click', () => {
      lab.querySelectorAll('select').forEach(select => { select.selectedIndex = 0; });
      update();
    });
  }
  function update(event) {
    if (lab.dataset.briefingLab === 'text40') {
      if (event?.target === control('mode')) {
        control('shift').value = {super: 0.5, sub: -0.5, custom: 0}[control('mode').value];
      } else if (event?.target === control('shift')) {
        control('mode').value = 'custom';
      }
    }
    const [a,b,c,d] = Array.from(lab.querySelectorAll('input[type="range"]'), input => {
      if (input.nextElementSibling?.tagName === 'SPAN' && lab.dataset.briefingLab.startsWith('text')) {
        input.nextElementSibling.textContent = input.value;
      }
      return Number(input.value);
    });
    function show(values, description) {
      const scale = 310 / Math.max(...values, 1);
      lab.querySelectorAll('rect').forEach((bar,i) => bar.setAttribute('width', values[i]*scale));
      output.textContent = description;
    }
    switch (lab.dataset.briefingLab) {
      case 'text56': {
        const group = lab.querySelector('g');
        group.setAttribute('font-size', 18 + b);
        group.children[0].setAttribute('x', 55 + Math.round(a) * 12);
        group.children[1].setAttribute('x', 55 + a * 12);
        output.textContent = '정수 ' + Math.round(a) + 'px · 소수 ' + a.toFixed(1) + 'px · 글자 크기 ' + (18 + b);
        break;
      }
      case 'text57': {
        const layout = control('layout').value;
        const policy = control('policy').value;
        const sample = control('sample');
        const direction = policy === 'Content' ? [layout, 'LTR', 'RTL', 'LTR'][sample.selectedIndex] : policy;
        const label = lab.querySelector('svg text');
        label.textContent = sample.value;
        label.setAttribute('direction', direction.toLowerCase());
        label.setAttribute('x', direction === 'RTL' ? 270 : 50);
        lab.querySelector('rect').setAttribute('x', layout === 'RTL' ? 286 : 12);
        const arrow = value => value === 'RTL' ? 'RTL ←' : 'LTR →';
        output.textContent = '배치 ' + arrow(layout) + ' · 문단 ' + arrow(direction);
        break;
      }
      case 'text59': {
        const primary = [0,1,2,3,5,4,6][a] * b;
        const secondary = [0,1,2,6,5,4,3][a] * b;
        const points = control('focus').value === 'Primary' ? [secondary, primary] : [primary, secondary];
        lab.querySelectorAll('g text').forEach((glyph, i) => glyph.setAttribute('x', 20 + (i + 0.5) * b));
        lab.querySelectorAll('path').forEach((line, i) => line.setAttribute('d', 'M' + (20 + points[i]) + ' 12v60'));
        output.textContent = 'Primary ' + primary + 'px · Secondary ' + secondary + 'px · 차이 ' + Math.abs(primary - secondary) + 'px';
        break;
      }
      case 'text55': {
        const gap = control('alignment').value === 'justify' ? (a - 185) / 3 : 8;
        lab.querySelector('rect').setAttribute('width', a);
        let left = 10;
        lab.querySelectorAll('g text').forEach((word, index) => {
          const width = [65, 28, 43, 49][index];
          word.setAttribute('x', left + width / 2);
          left += width + gap;
        });
        const done = lab.querySelectorAll('input:checked').length;
        output.textContent = '간격 ' + gap.toFixed(1) + 'px · 사용 폭 ' + Math.round(185 + 3 * gap) + 'px · 확인 ' + done + '/6';
        break;
      }
      case 'text41': {
        const merged = control('merge').checked;
        const contour = points => {
          const commands = points.map(([x,y],i) => {
            const near = ([u,v]) => [x + Math.sign(u-x)*a, y + Math.sign(v-y)*a].join(' ');
            const prev = points[(i+points.length-1)%points.length];
            const next = points[(i+1)%points.length];
            return (i ? 'L' : 'M') + near(prev) + ' Q' + x + ' ' + y + ' ' + near(next);
          });
          return commands.join(' ') + ' Z';
        };
        const path = merged
          ? contour([[20,10],[210,10],[210,46],[280,46],[280,82],[90,82],[90,46],[20,46]])
          : contour([[20,10],[210,10],[210,46],[20,46]]) + ' ' +
            contour([[90,46],[280,46],[280,82],[90,82]]);
        lab.querySelector('[data-outline]').setAttribute('d',path);
        lab.querySelectorAll('rect').forEach(r => r.setAttribute('rx',a));
        output.textContent = '위 ' + (merged ? 1 : 2) + '개 · 아래 2개 · 반경 ' + a + 'px';
        break;
      }
      case 'text45': {
        const chars = Array.from(control('sample').value);
        const width = number('width');
        const mode = control('mode').value;
        const extra = Math.max(0, chars.length - width);
        let result = chars.join('');
        if (extra && mode !== 'visible') {
          if (mode === 'clip') {
            result = chars.slice(0, width).join('');
          } else {
            const room = width - 1;
            const left = mode === 'end' ? room : mode === 'start' ? 0 : Math.ceil(room / 2);
            result = chars.slice(0, left).join('') + '…' +
              chars.slice(chars.length - (room - left)).join('');
          }
        }
        const boundary = lab.querySelector('[data-boundary]');
        boundary.style.width = width + 'ch';
        boundary.textContent = result;
        output.textContent = '원본 ' + chars.length + '칸 · 초과 ' + extra + '칸 · 결과 ' + result;
        break;
      }
      case 'text43': {
        const list = lab.querySelector('[data-lines]');
        list.replaceChildren();
        const words = control('sentence').value.trim().split(/\s+/);
        const width = number('width');
        if (!words[0] || words.some(word => word.length > width || /[^!-~]/.test(word))) {
          output.textContent = '폭 이하 길이의 영문 단어를 공백으로 구분해 입력하세요.';
          break;
        }
        const balanced = control('strategy').value === 'Balanced';
        const cost = Array(words.length + 1).fill(Infinity);
        const next = [];
        cost[words.length] = 0;
        // Include the final line in the cost. Simple takes the longest fitting prefix.
        for (let i = words.length - 1; i >= 0; i--) {
          let used = 0;
          for (let j = i; j < words.length; j++) {
            used += words[j].length + (j === i ? 0 : 1);
            if (used > width) break;
            const score = (width - used) ** 2 + cost[j + 1];
            if (!balanced || score < cost[i]) {
              cost[i] = score;
              next[i] = j + 1;
            }
          }
        }
        let total = 0;
        for (let i = 0; i < words.length; i = next[i]) {
          const line = words.slice(i, next[i]).join(' ');
          const row = document.createElement('li');
          row.textContent = line + ' · ' + line.length + '자 ';
          const bar = document.createElement('meter');
          bar.max = width;
          bar.value = line.length;
          bar.setAttribute('aria-label', (list.childElementCount + 1) + '행 채움');
          row.append(bar);
          list.append(row);
          total += line.length;
        }
        const count = list.childElementCount;
        output.textContent = count + '줄 · 평균 채움률 ' +
          (100 * total / (count * width)).toFixed(1) + '% · 여백 제곱합 ' + cost[0];
        break;
      }
      case 'text40': {
        const size = number('size');
        const script = size * number('ratio');
        const offset = script * 0.8 * number('shift');
        const y = 95 - offset;
        const digit = lab.querySelector('[data-digit]');
        lab.querySelector('[data-base]').setAttribute('font-size', size);
        digit.setAttribute('font-size', script);
        digit.setAttribute('x', 35 + size * 0.62);
        digit.setAttribute('y', y);
        lab.querySelector('[data-script-offset]').setAttribute('y2', y);
        const direction = offset > 0 ? '위로 +' : offset < 0 ? '아래로 −' : '같은 위치 ';
        output.textContent = '본문 ' + size + 'px · 첨자 ' + script.toFixed(2) +
          'px · 기준선 ' + direction + Math.abs(offset).toFixed(2) + 'px';
        break;
      }
      case 'text47': {
        const font = number('font');
        const width = font * number('width');
        const height = font * number('height');
        const top = 100 - font * 0.8;
        const bottom = 100 + font * 0.2;
        const align = control('align').value;
        const y = {
          AboveBaseline: 100 - height, TextTop: top,
          TextCenter: (top + bottom - height) / 2, TextBottom: bottom - height
        }[align];
        const set = (selector, attrs) => {
          const node = lab.querySelector(selector);
          for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
        };
        set('[data-font-box]', {y: top, height: font});
        set('[data-word]', {'font-size': font});
        set('[data-badge]', {y, width, height});
        set('[data-label]', {x: 164 + width / 2, y: y + height / 2,
          'font-size': Math.min(12, width / 3, height * 0.8)});
        output.textContent = align + ' · 폭 ' + width.toFixed(1) + 'px, 높이 ' +
          height.toFixed(1) + 'px · 위 ' + y.toFixed(2) + 'px, 아래 ' +
          (y + height).toFixed(2) + 'px';
        break;
      }
      case 'text33': {
        const need = a*b*0.65+2*c, reserved = Math.ceil(need);
        show([need,40,reserved], '필요 '+need.toFixed(1)+'px · 고정 40px '+(need>40?'넘침':'충분')+' · 동적 '+reserved+'px · 앞 텍스트 115px과 '+(reserved+115>d?'줄바꿈':'한 줄'));
        break;
      }
      case 'text34': {
        const advance = a*b*0.65, ink = advance*0.87;
        show([advance+2*c+10,advance,ink], '위젯 / 레이아웃 / 잉크 추정 폭 '+[advance+2*c+10,advance,ink].map(x=>x.toFixed(1)).join(' / ')+'px');
        break;
      }
      case 'text35': {
        const cap = Math.max(1,Math.floor(800/a));
        show([160,Math.min(12,cap)*20*a/100,8*20*a/100], '부모 160px · 측정 배율 첫 줄 '+Math.min(12,cap)+'자, 전체 '+Math.ceil(12/cap)+'줄 · 레이어 첫 줄 8자, 전체 2줄');
        break;
      }
      case 'text36': {
        const first = Math.floor((a-b)/12), rest = Math.floor((a-c)/12);
        show([a,a-b,a-c], '전체 / 첫 줄 / 다음 줄 폭 '+[a,a-b,a-c].join(' / ')+'px · 48자 기준 '+(1+Math.ceil((48-first)/rest))+'줄');
        break;
      }

      case 'text39': {
        const underline = control('underline').checked;
        const strike = control('strike').checked;
        const mask = (underline ? 1 : 0) | (strike ? 2 : 0);
        const clip = control('clip').checked;
        const custom = lab.querySelector('[data-custom]');
        custom.setAttribute('visibility', 'visible');
        if (clip) custom.setAttribute('clip-path', 'url(#text39-box)');
        else custom.removeAttribute('clip-path');
        lab.querySelector('[data-underline]').setAttribute('visibility', underline ? 'visible' : 'hidden');
        lab.querySelector('[data-strike]').setAttribute('visibility', strike ? 'visible' : 'hidden');
        const names = ['None', 'Underline', 'LineThrough', 'Underline + LineThrough'];
        const merge = {inherit: '밑줄 유지', clear: '장식 제거', replace: '취소선으로 대체'};
        const oem = {
          view: '기존 View APK에 조건부 반영. Compose APK는 일반적으로 영향 없음',
          paint: '공유 호출 경로를 쓰는 View·Compose APK에 조건부 반영',
          androidx: 'Compose 라이브러리를 포함한 APK 업데이트 필요',
          font: '시스템 글꼴을 해석하는 View·Compose APK에 조건부 반영',
        };
        output.textContent = [
          '마스크 ' + mask + ' (0b' + mask.toString(2).padStart(2, '0') + ') · ' + names[mask],
          '스타일 병합: ' + merge[control('merge').value],
          '기준선 y=82 · 커스텀 선 y=118 ' + (clip ? '클리핑됨' : '표시'),
          oem[control('oem').value],
        ].join(' / ');
        break;
      }
      case 'focus': {
        const reopened = control('event').value !== 'resize';
        const state = !reopened || control('saved').checked;
        const session = reopened ? 'IME 연결은 새로 협의' : '연결 변화는 단말에서 관찰';
        const focus = !reopened ? '현재 포커스 경로 관찰' :
          control('focus').checked ? '포커스 재요청' : '포커스 자동 복원 가정 없음';
        output.textContent = `${state ? '텍스트·선택 유지' : '기본 편집 상태'} · ${focus} · ${session}`;
        break;
      }
      case 'semantics': {
        const views = {
          merged: '클릭 가능한 Row → 이름과 보조 라벨을 한 Semantics 노드로 모델링',
          unmerged: 'Row → Text(이름), Text(보조 라벨) · 테스트용 트리',
          view: 'ViewGroup → 두 TextView의 접근성 노드 · 실제 노드 노출은 속성·서비스에 따라 달라짐'
        };
        output.textContent = views[control('tree').value];
        break;
      }
      case 'text49': {
        const min = number('min');
        const maxInput = control('max');
        maxInput.min = min + 1;
        maxInput.nextElementSibling.textContent = maxInput.value;
        const max = number('max');
        const width = number('width');
        const unit = Array.from(control('label').value).length * 0.52 * number('scale');
        const size = control('auto').checked && unit > 0
          ? Math.min(max, Math.max(min, Math.floor(width / unit))) : max;
        const need = unit * size;
        const factor = 240 / Math.max(width, need);
        lab.querySelector('[data-space]').setAttribute('width', width * factor);
        lab.querySelector('[data-need]').setAttribute('width', need * factor);
        output.textContent = '선택 ' + size + 'sp · 가용 ' + width + ' · 필요 ' +
          need.toFixed(2) + ' · 초과 ' + Math.max(0, need - width).toFixed(2);
        break;
      }
      case 'autosize': {
        const width = number('width');
        const scale = number('scale');
        // Deliberate approximation, not Android's API 34 font conversion table.
        const multiplier = Math.pow(scale / 100, 0.75);
        const sizes = [26, 24, 22, 20, 18, 16, 14, 12];
        const fit = sizes.find(sp => sp * multiplier * 9 <= width);
        const sample = lab.querySelector('.autosize-sample');
        sample.style.width = `${width}px`;
        sample.style.fontSize = `${(fit ?? 12) * multiplier}px`;
        output.textContent = `폭 ${width}px · FontScale ${scale}% · ${fit ? `선택 후보 ${fit}sp` : '최소 후보도 넘침'} (근사)`;
        break;
      }
      case 'text53': {
        const time = control('time').value;
        const units = [58,36,56,56,58,56,58,52,60,58];
        const digits = time.replace(':', '');
        const proportional = Array.from(digits).reduce((sum, digit) => sum + units[Number(digit)], 25);
        const tabular = 25 + digits.length * 60;
        const widths = [proportional, tabular].map(unit => unit * a / 100);
        lab.querySelectorAll('rect').forEach((bar, i) => bar.setAttribute('width', widths[i] * 1.5));
        output.textContent = time + ' · 비례 ' + widths[0] + ' · 표 숫자 ' + widths[1];
        break;
      }
      case 'text51': {
        const sample = control('sample').value;
        const glyphs = lab.querySelector('svg text');
        glyphs.textContent = sample;
        glyphs.setAttribute('font-weight', a);
        glyphs.setAttribute('transform', 'scale(' + b / 100 + ' 1)');
        glyphs.setAttribute('font-size', c);
        const count = Array.from(sample).length;
        const estimate = Math.round(count * c * 0.55 * b) / 100;
        output.textContent = count + '자 · 굵기 ' + a + ' · 폭 ' + b + '% · 크기 ' + c + ' · 예상 폭 ' + estimate;
        break;
      }
      case 'variable': {
        const weight = number('weight');
        const width = number('width');
        const slant = number('slant');
        const sample = lab.querySelector('.variable-sample');
        sample.style.fontVariationSettings = `"wght" ${weight}, "wdth" ${width}`;
        sample.style.transform = `skewX(${slant}deg)`;
        output.textContent = `wght ${weight} · wdth ${width} · CSS ${slant}° (별도 변형)`;
        break;
      }
      case 'perline': {
        const mode = control('mode').value;
        const requested = number('requested');
        const natural = [20, number('middle'), 20];
        const heights = natural.map(height => {
          if (mode === 'PerLine') return Math.max(requested, height);
          if (mode === 'Minimum') return Math.max(requested, natural[0]);
          return requested;
        });
        const overflow = heights.flatMap((height, i) => height < natural[i] ? [i + 1] : []);
        lab.querySelectorAll('rect').forEach((bar, i) => {
          bar.setAttribute('width', heights[i] * 3);
          bar.classList.toggle('too-short', heights[i] < natural[i]);
        });
        const total = heights.reduce((sum, height) => sum + height, 0);
        const risk = overflow.length ? `할당보다 큰 줄 ${overflow.join(', ')}` : '모든 줄의 자연 높이 확보';
        output.textContent = `요청 ${requested}px · 자연 ${natural.join(' / ')}px · 할당 ${heights.join(' / ')}px · 합계 ${total}px · ${risk}`;
        break;
      }
      case 'link-styles': {
        const sample = lab.querySelector('.link-style-sample');
        const focused = control('focused').checked;
        const hovered = control('hovered').checked;
        const pressed = control('pressed').checked;
        sample.classList.toggle('is-focused', focused);
        sample.classList.toggle('is-hovered', hovered);
        sample.classList.toggle('is-pressed', pressed);
        output.textContent = `${pressed ? '빨간색' : '파란색'} · ${focused ? '노란 배경' : '기본 배경'} · ${hovered ? '밑줄' : '밑줄 없음'}`;
        break;
      }
      case 'cache': {
        const paths = {
          draw: '이전 레이아웃 재사용 후보 → Draw 관찰',
          font: 'Resolver → Typeface·글리프 선택 → Measure → Draw 관찰',
          system: '설정 전달 여부 → 새 Resolver/프로세스 비교 → Measure·Draw 관찰'
        };
        output.textContent = paths[control('kind').value];
        break;
      }
    }
  }

  lab.addEventListener('input', update);
  update();
}
