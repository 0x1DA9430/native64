(() => {
  const rows = [...document.querySelectorAll('.encoded')];
  const lines = document.querySelector('.lines');
  const camera = document.getElementById('camera');
  const lineNum = document.getElementById('lineNum');
  const rowCode = document.getElementById('rowCode');
  let current;
  function show(index) {
    const next = Math.min(rows.length - 1, Math.max(0, index));
    if (next === current) return;
    if (current !== undefined) rows[current].classList.remove('active');
    current = next;
    const row = rows[next];
    row.classList.add('active');
    lineNum.textContent = next + 1;
    rowCode.textContent = row.lastChild.textContent;
    const bytes = [...atob(rowCode.textContent)];
    document.getElementById('bytes').replaceChildren(...bytes.map(byte => {
      const block = document.createElement('div');
      const value = byte.charCodeAt(0);
      block.textContent = '0x' + value.toString(16).toUpperCase().padStart(2, '0');
      const bits = document.createElement('div');
      for (const bit of value.toString(2).padStart(8, '0')) {
        const cell = document.createElement('span');
        cell.textContent = bit;
        cell.className = bit === '1' ? 'black' : 'white';
        bits.append(cell);
      }
      block.append(bits);
      return block;
    }));
    camera.style.setProperty('--line', next);
    camera.setAttribute('aria-valuenow', next + 1);
    camera.setAttribute('aria-valuetext', 'Row ' + (next + 1) + ', ' + rowCode.textContent);
  }
  function readText(event) {
    const span = event.target.closest('.encoded');
    if (span) show(Number(span.dataset.row) - 1);
  }
  function readPicture(event) {
    const rect = camera.getBoundingClientRect();
    show(Math.floor((event.clientY - rect.top) * rows.length / rect.height));
  }
  for (const [element, select] of [[lines, readText], [camera, readPicture]]) {
    element.addEventListener('click', select);
    element.addEventListener('pointermove', event => {
      if (event.pointerType !== 'touch') select(event);
    });
  }
  camera.addEventListener('keydown', event => {
    const keys = {ArrowUp:current-1, ArrowDown:current+1, ArrowLeft:current-1,
                  ArrowRight:current+1, Home:0, End:rows.length-1};
    if (Object.hasOwn(keys, event.key)) {
      event.preventDefault();
      show(keys[event.key]);
    }
  });
  show(Number(camera.getAttribute('aria-valuenow')) - 1);
  document.getElementById('hint').hidden = false;
})();

// The closing miniature reads the same TXT the reader can download.
// Accept only the archived P6 layout. Keep the verified preview on any mismatch.
(() => {
  const url = document.getElementById('text60').href;
  const text = atob(url.slice(url.indexOf(',') + 1));
  const header = 'P6\n60 60\n255\n';
  if (text.length !== 14420 || !/^[a-zA-Z0-9+/]+={2}$/.test(text)) return;
  const bytes = atob(text);
  if (btoa(bytes) !== text || !bytes.startsWith(header) || bytes.length !== 10813) return;
  const preview = document.querySelector('.actual img');
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 60;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', preview.alt);
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const pixels = ctx.createImageData(60, 60);
  for (let from = header.length, to = 0; from < bytes.length; from += 3, to += 4) {
    pixels.data[to] = bytes.charCodeAt(from);
    pixels.data[to+1] = bytes.charCodeAt(from+1);
    pixels.data[to+2] = bytes.charCodeAt(from+2);
    pixels.data[to+3] = 255;
  }
  ctx.putImageData(pixels, 0, 0);
  preview.replaceWith(canvas);
  document.getElementById('decoded').hidden = false;
})();

(() => {
  const button = document.getElementById('copy-python');
  const code = document.querySelector('#python code');
  const label = button.querySelector('span');
  let reset;
  button.hidden = false;
  button.addEventListener('click', async () => {
    clearTimeout(reset);
    let copied = false;
    try {
      await navigator.clipboard.writeText(code.textContent);
      copied = true;
    } catch {
      // Offline or embedded pages may have no Clipboard API.
      const selection = window.getSelection();
      selection.selectAllChildren(code);
      try {
        copied = document.execCommand('copy');
      } catch {
        // Keep the selection for manual copying.
      }
      if (copied) selection.removeAllRanges();
    }
    label.textContent = copied ? 'Copied!' : 'Selected';
    reset = setTimeout(() => { label.textContent = 'Copy'; }, 2000);
  });
})();

// Zoom only the color preview. The grid and measurements stay in source pixels.
(() => {
  const scale = document.getElementById('sunset-scale');
  const controls = scale.parentElement;
  const grid = document.querySelector('.pixel-grid');
  const readout = document.querySelector('#scale-note output');
  const buttons = controls.querySelectorAll('button');
  function resize() {
    const zoom = scale.valueAsNumber;
    grid.style.setProperty('--zoom-width', (100 * zoom / Number(scale.max)) + '%');
    readout.textContent = 'Color zoom ' + zoom + '×';
    scale.setAttribute('aria-valuetext', zoom + ' times');
    for (const button of buttons) {
      button.setAttribute('aria-pressed', scale.value === scale[button.dataset.end]);
    }
  }
  for (const button of buttons) {
    button.addEventListener('click', () => {
      scale.value = scale[button.dataset.end];
      resize();
    });
  }
  scale.addEventListener('input', resize);
  controls.hidden = false;
  resize();
})();
