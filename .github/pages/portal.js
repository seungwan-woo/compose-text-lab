const search = document.querySelector('input[name="q"]');
const cards = [...document.querySelectorAll('[data-search]')];
const live = document.querySelector('#search-status');

function filter(term) {
  const words = term.trim().normalize('NFKC').toLocaleLowerCase().split(/\s+/);
  let matches = 0;
  for (const card of cards) {
    const content = card.dataset.search.normalize('NFKC').toLocaleLowerCase();
    card.hidden = !words.every(word => content.includes(word));
    if (!card.hidden) matches++;
  }
  if (live) live.textContent = term.trim() ? `검색 결과 ${matches}개` : '';
}

if (search && live) {
  search.value = new URLSearchParams(location.search).get('q') || '';
  filter(search.value);
  search.addEventListener('input', () => filter(search.value));
}
document.addEventListener('keydown', event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k' && search) {
    event.preventDefault();
    search.focus();
    search.select();
  }
});

for (const button of document.querySelectorAll('[data-copy]')) {
  button.addEventListener('click', async () => {
    const code = button.parentElement.querySelector('code');
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = '복사됨';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = '선택됨';
    }
  });
}

// Keep published bookmarks working when the legacy report moves under lab/.
const legacy = new Set(['multilingual', 'rich-text', 'captures', 'tablet',
  'right-click', 'mouse-menus', 'overflow', 'marquee', 'effects-motion',
  'rendering', 'baseline', 'results']);
if (live && legacy.has(location.hash.slice(1)) && document.querySelector('a[href="lab/index.html"]')) {
  location.replace('lab/index.html' + location.hash);
}

const diagrams = document.querySelectorAll('pre.mermaid');
if (diagrams.length) {
  try {
    const {default: mermaid} = await import('https://cdn.jsdelivr.net/npm/mermaid@11.12.2/dist/mermaid.esm.min.mjs');
    mermaid.initialize({startOnLoad: false, securityLevel: 'strict', theme: 'neutral', suppressErrorRendering: true});
    await mermaid.run({nodes: diagrams, suppressErrors: true});
  } catch {
    // Mermaid source remains readable if the renderer is offline.
  }
}

for (const demo of document.querySelectorAll('[data-offset]')) {
  const [number, cursor] = demo.querySelectorAll('input');
  const output = demo.querySelector('output');
  const update = () => {
    const raw = number.value.replace(/[^0-9]/g, '').slice(0, 11);
    number.value = raw;
    cursor.max = raw.length;
    const offset = Math.min(Number(cursor.value), raw.length);
    const chunks = [raw.slice(0, 3), raw.slice(3, 7), raw.slice(7)].filter(Boolean);
    const display = chunks.join('-');
    const mapped = offset + (offset >= 3 && raw.length > 3 ? 1 : 0)
      + (offset >= 7 && raw.length > 7 ? 1 : 0);
    const marked = display.slice(0, mapped) + '│' + display.slice(mapped);
    output.textContent = `원문 ${offset} → 표시 ${mapped} · ${marked}`;
  };
  demo.addEventListener('input', update);
  update();
}

const kotlinBlocks = document.querySelectorAll('code.language-kotlin');
if (kotlinBlocks.length) {
  try {
    const [{default: highlight}, {default: kotlin}] = await Promise.all([
      import('https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.11.1/es/core.min.js'),
      import('https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.11.1/es/languages/kotlin.min.js')
    ]);
    highlight.registerLanguage('kotlin', kotlin);
    for (const code of kotlinBlocks) highlight.highlightElement(code);
  } catch {
    // Kotlin examples stay available as plain text.
  }
}
