// Each branch describes a browser illustration and avoids claims about platform execution.
for (const lab of document.querySelectorAll('[data-briefing-lab]')) {
  const output = lab.querySelector('output');
  const control = name => lab.querySelector(`[name="${name}"]`);
  const number = name => Number(control(name).value);

  function update() {
    switch (lab.dataset.briefingLab) {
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
