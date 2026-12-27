// Everything handed to the clipboard, a download or a share sheet comes from this document.
(() => {
  const dialog = document.getElementById('trial');
  if (!dialog.showModal) return;
  const get = id => document.getElementById(id);
  const field = id => get('trial-' + id);
  const panel = get('share-panel');
  const post = get('post-text');
  const feedback = get('share-feedback');
  const copy = get('copy-image');
  const save = get('save-image');
  const native = get('share-native');
  const posts = JSON.parse(get('posts').textContent);
  const sources = new Map();
  let records, current;

  function readData(url) {
    return Uint8Array.from(atob(url.slice(url.indexOf(',') + 1)), ch => ch.charCodeAt(0));
  }

  // Read the prompt and transcript only when the reader inspects an experiment.
  function record(key) {
    if (!records) {
      records = new Map();
      for (const link of ['records', 'pelican-records']) {
        const bytes = readData(get(link).getAttribute('href'));
        for (const row of JSON.parse(new TextDecoder().decode(bytes))) {
          records.set(row.study + '/' + row.id, row);
        }
      }
    }
    const {id, prompt, transcript, scene} = records.get(key);
    const item = posts[key];
    const side = scene?.side || sources.get(key)?.width || key.split('/')[0].slice('scenes'.length);
    const name = scene?.format ? 'pelican-' + id : (item?.format || 'PBM').toLowerCase() + '-' + side + '-' + id;
    const number = value => value.toLocaleString('en-US');
    field('title').textContent = (scene?.title || item.title) + ' · ' + side + ' × ' + side + ' · ' + id;
    field('note').textContent = scene?.note || '';
    field('verdict').textContent = scene?.verdict || (item.valid ? 'Valid file' : 'File check failed');
    field('verdict').className = scene?.state || (item.valid ? 'pass' : 'fail');
    const stats = [];
    if (scene?.format || item) stats.push(scene?.format || item.format);
    if (transcript !== null) stats.push(number(scene?.characters ?? item.chars) + ' characters');
    if (scene?.bytes) stats.push(number(scene.bytes) + ' bytes');
    if (scene?.features) {
      const hits = Object.values(scene.features);
      stats.push(hits.filter(Boolean).length + '/' + hits.length + ' details');
    } else if (scene && scene.characters !== scene.expected) {
      stats.push(number(scene.expected) + ' characters requested');
    }
    field('size').textContent = stats.join(' · ');
    field('prompt').textContent = prompt;
    field('text').hidden = transcript === null;
    field('text').querySelector('pre').textContent = transcript || '';
    field('files').replaceChildren();
    function download(title, extension, href) {
      const link = document.createElement('a');
      link.textContent = title;
      link.href = href;
      link.download = name + extension;
      field('files').append(link);
    }
    if (transcript !== null) {
      download('Transcript TXT ↓', '.txt', 'data:text/plain;charset=utf-8,' + encodeURIComponent(transcript));
    }
    if (scene?.bytes && scene.state !== 'fail') {
      const fmt = scene.format || 'PBM';
      const mime = fmt === 'PPM' ? 'pixmap' : 'bitmap';
      download('Original ' + fmt + ' ↓', '.' + fmt.toLowerCase(),
        'data:image/x-portable-' + mime + ';base64,' + transcript);
    }
  }

  async function pngFile(image, item, scale) {
    let blob;
    if (item === posts.article) {
      blob = new Blob([readData(image.src)], {type:'image/png'});
    } else {
      await image.decode();
      const canvas = document.createElement('canvas');
      canvas.width = image.naturalWidth * scale;
      canvas.height = image.naturalHeight * scale;
      const context = canvas.getContext('2d');
      context.imageSmoothingEnabled = false;
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
      if (!blob) throw new Error('Could not export the PNG');
    }
    return new File([blob], 'native64-' + item.name + '.png', {type:'image/png'});
  }

  function message(job, text) {
    if (current === job) feedback.textContent = text;
  }

  // Prepare the file before a tap, so Web Share and clipboard calls retain user activation.
  async function prepare(item, image) {
    const cover = item === posts.article;
    const scale = cover ? 1 : Math.ceil(2048 / image.width);
    const job = current = {item};
    copy.disabled = save.disabled = true;
    native.hidden = true;
    save.querySelector('span').textContent = cover ? 'Download cover' : 'Download HD PNG';
    post.textContent = item.post;
    feedback.textContent = '';
    get('export-size').textContent = cover ? '1200 × 630 PNG · Article cover' :
      (image.width * scale) + ' × ' + (image.height * scale) + ' PNG · ' + scale + '× nearest-neighbor';
    try {
      job.file = await pngFile(image, item, scale);
    } catch {
      message(job, 'Could not prepare the PNG. You can still save the displayed image.');
      return;
    }
    if (job !== current) return;
    copy.disabled = save.disabled = false;
    job.payload = {text:item.post, files:[job.file]};
    try {
      native.hidden = !(navigator.share && navigator.canShare?.(job.payload));
    } catch {
      native.hidden = true;
    }
  }

  save.addEventListener('click', () => {
    const {file} = current;
    const link = document.createElement('a');
    const url = URL.createObjectURL(file);
    link.href = url;
    link.download = file.name;
    dialog.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    feedback.textContent = '';
  });
  copy.addEventListener('click', async () => {
    const job = current;
    try {
      await navigator.clipboard.write([new ClipboardItem({'image/png':job.file})]);
      message(job, 'Image copied.');
    } catch {
      message(job, 'This browser blocked image copying. Use the PNG download instead.');
    }
  });
  get('copy-post').addEventListener('click', async () => {
    const job = current;
    try {
      await navigator.clipboard.writeText(job.item.post);
    } catch {
      if (current !== job) return;
      const selection = window.getSelection();
      selection.selectAllChildren(post);
      let copied = false;
      try { copied = document.execCommand('copy'); } catch {}
      if (!copied) {
        message(job, 'Post selected. Use your device’s Copy command.');
        return;
      }
      selection.removeAllRanges();
    }
    message(job, 'Post copied.');
  });
  native.addEventListener('click', async () => {
    const job = current;
    feedback.textContent = '';
    try {
      await navigator.share(job.payload);
    } catch (error) {
      if (error.name !== 'AbortError') message(job, 'Sharing is unavailable. Download the PNG and copy the post.');
    }
  });

  function inspect(key) {
    const item = posts[key];
    const cover = item === posts.article;
    const source = sources.get(key);
    field('picture').replaceChildren();
    dialog.classList.toggle('with-picture', !!source);
    field('picture').hidden = panel.hidden = !source;
    field('record').hidden = cover;
    if (cover) {
      field('title').textContent = 'Share this article';
      field('verdict').textContent = '';
      field('size').textContent = item.title;
    } else {
      record(key);
    }
    if (source) {
      const image = source.cloneNode();
      field('picture').append(image);
      prepare(item, source);
    }
    for (const block of dialog.querySelectorAll('details')) block.open = false;
    dialog.showModal();
    dialog.scrollTop = 0;
  }

  function activate(button, key) {
    button.hidden = button.disabled = false;
    button.setAttribute('aria-haspopup', 'dialog');
    button.addEventListener('click', () => inspect(key));
  }
  function clickable(node, key) {
    node.classList.add('shareable');
    node.setAttribute('role', 'button');
    node.setAttribute('aria-label', 'Share ' + posts[key].title + '. ' + (node.alt || ''));
    node.setAttribute('aria-haspopup', 'dialog');
    node.tabIndex = 0;
    node.title = 'Copy, download or share';
    node.addEventListener('click', () => inspect(key));
    node.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        inspect(key);
      }
    });
  }
  sources.set('article', get('article-cover').content.querySelector('img'));
  for (const image of document.querySelectorAll('img[data-id]')) {
    const key = image.dataset.id;
    if (!sources.has(key)) sources.set(key, image.cloneNode());
    if (!image.closest('.scene-print, #camera')) clickable(image, key);
  }
  for (const image of get('other-pelicans').content.querySelectorAll('img[data-id]')) {
    sources.set(image.dataset.id, document.importNode(image, false));
  }
  // The row inspector keeps its drag controls. Its own button is in the caption.
  const miniature = document.querySelector('.actual canvas');
  if (miniature) clickable(miniature, 'p6_search/015-3');
  for (const button of document.querySelectorAll('[data-trial], [data-open]')) {
    activate(button, button.dataset.trial || button.dataset.open);
  }
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener('close', () => {
    if (dialog.open) return; // Ignore a queued close event after reopening.
    current = null;
    field('picture').replaceChildren();
    field('files').replaceChildren();
  });
  document.querySelectorAll('.inspect-hint').forEach(hint => { hint.hidden = false; });
})();
