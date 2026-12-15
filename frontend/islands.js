import './styles.css';
import { createApp, reactive, computed, watch, nextTick } from 'vue/dist/vue.esm-bundler.js';
import { recoverWishlist, normalizeItem, itemKey, quantity, inquiryItems, inferIntent, filterUrl, validateInquiry, createWishlistStorage, WISHLIST_KEY as STORAGE_KEY, safeImage } from './logic.js';

document.documentElement.classList.add('enhanced');
let toastTimer;
function notify(message) {
  const node = document.querySelector('#global-status');
  if (!node) return;
  node.textContent = message; node.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { node.hidden = true; }, 4500);
}
const storage = reactive({ failed: false });
const wishlistStorage = createWishlistStorage(() => localStorage, () => {
  storage.failed = true;
  notify('此浏览器无法保存清单，作品仅在本页暂存；刷新或离开页面后会丢失，请先留下需求。');
});
const wishlist = reactive({ items: recoverWishlist(wishlistStorage.read()) });
function saveWishlist() {
  storage.failed = !wishlistStorage.write(wishlist.items);
}
watch(() => wishlist.items, saveWishlist, { deep: true });
watch(() => wishlist.items.reduce((sum, row) => sum + row.quantity, 0), (count) => {
  document.querySelectorAll('[data-wishlist-count]').forEach((node) => { node.textContent = count; });
  document.querySelectorAll('[data-open-wishlist]').forEach((node) => node.setAttribute('aria-label', `查看意向清单，共 ${count} 件作品`));
}, { immediate: true });
window.addEventListener('storage', (event) => { if (event.key === STORAGE_KEY) wishlist.items = recoverWishlist(event.newValue); });
window.addEventListener('beforeunload', (event) => { if (storage.failed && wishlist.items.length) { event.preventDefault(); event.returnValue = ''; } });

function enhanceDialog(dialog) {
  let returnFocus;
  const focusables = () => [...dialog.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select,textarea,[tabindex="0"]')].filter((node) => node.getClientRects().length);
  const close = () => { dialog.close(); document.body.style.overflow = ''; returnFocus?.focus(); };
  dialog.addEventListener('close', () => { document.body.style.overflow = ''; returnFocus?.focus(); });
  dialog.addEventListener('cancel', (event) => { event.preventDefault(); close(); });
  dialog.addEventListener('click', (event) => { if (event.target.closest('[data-close-dialog]')) close(); });
  dialog.addEventListener('keydown', (event) => {
    if (event.key !== 'Tab') return;
    const nodes = focusables(); if (!nodes.length) { event.preventDefault(); return; }
    if (event.shiftKey && document.activeElement === nodes[0]) { event.preventDefault(); nodes.at(-1).focus(); }
    else if (!event.shiftKey && document.activeElement === nodes.at(-1)) { event.preventDefault(); nodes[0].focus(); }
  });
  return { open() { returnFocus = document.activeElement; dialog.showModal(); document.body.style.overflow = 'hidden'; nextTick(() => focusables()[0]?.focus()); }, close };
}
const menu = document.querySelector('#menu-dialog');
if (menu && typeof menu.showModal === 'function') {
  const controls = enhanceDialog(menu);
  document.querySelector('[data-open-menu]')?.addEventListener('click', controls.open);
}

const listTemplate = `<ul class="wishlist-list"><li class="wishlist-row" v-for="item in items" :key="key(item)"><img v-if="item.image" :src="item.image" :alt="item.name" width="76" height="90"><div v-else></div><div><h3><a :href="item.slug ? '/products/' + item.slug + '/' : (item.line === 'rug' ? '/rugs/' : '/curtains/')">[[ item.name ]]</a></h3><p>[[ item.spec_name || '规格待顾问确认' ]]<template v-if="item.size_label"> · [[ item.size_label ]]</template></p><label>数量<input type="number" min="1" max="99" :value="item.quantity" @change="setQuantity(item, $event.target)" :aria-label="item.name + '数量'"></label></div><button class="remove-item" type="button" @click="remove(item)" :aria-label="'移除' + item.name">移除</button></li></ul>`;
const emptyTemplate = `<div class="empty-state"><h3>从喜欢的一件开始。</h3><p>清单还空着，看看窗帘与地毯，把心动的作品留在这里。</p><div class="wishlist-empty-actions"><a class="text-link" href="/curtains/">发现窗帘</a><a class="text-link" href="/rugs/">发现地毯</a></div></div>`;
const listSetup = () => ({ items: computed(() => wishlist.items), key: itemKey, storage,
  setQuantity(item, input) { item.quantity = quantity(input.value); input.value = item.quantity; },
  remove(item) { wishlist.items = wishlist.items.filter((row) => itemKey(row) !== itemKey(item)); notify(`已移除${item.name}`); }
});
const wishlistIsland = document.querySelector('#wishlist-island');
let openWishlist;
if (wishlistIsland) {
  const app = createApp({ setup: () => ({ ...listSetup(), phoneHref: wishlistIsland.dataset.phoneHref, phone: wishlistIsland.dataset.phone, hours: wishlistIsland.dataset.workHours, qrUrl: safeImage(wishlistIsland.dataset.wechatQr) }), template: `<dialog class="wishlist-dialog" id="wishlist-dialog" aria-labelledby="wishlist-title"><div class="dialog-heading"><strong id="wishlist-title">你的意向清单</strong><button type="button" class="icon-button" data-close-dialog aria-label="关闭意向清单"><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="m6 6 12 12M6 18 18 6"/></svg></button></div><p v-if="storage.failed" class="storage-warning" role="status">此浏览器无法保存清单，作品仅在本页暂存。刷新或离开页面后会丢失，请先留下需求。</p><template v-if="items.length">${listTemplate}</template><template v-else>${emptyTemplate}</template><div class="wishlist-contact"><a class="button button-primary" :href="phoneHref">电话详谈 · [[ phone ]]</a><p>[[ hours ]]</p><div v-if="qrUrl" class="drawer-wechat"><img :src="qrUrl" alt="联系顾问微信二维码" width="96" height="96"><p>扫码联系顾问<br>分享喜欢的空间与材质</p></div><p v-else>微信二维码待配置，请先电话详谈。</p><a class="button button-secondary" href="/wishlist/#contact">暂不方便？留下意向清单</a><p>清单仅暂存于此设备，实际方案与报价由顾问确认。</p></div></dialog>`
  });
  app.config.compilerOptions.delimiters = ['[[', ']]']; app.mount(wishlistIsland);
  const dialog = wishlistIsland.querySelector('dialog');
  if (typeof dialog.showModal === 'function') openWishlist = enhanceDialog(dialog).open;
}
document.querySelectorAll('[data-wishlist-page]').forEach((node) => {
  const app = createApp({ setup: listSetup, template: `<p v-if="storage.failed" class="storage-warning" role="status">此浏览器无法保存清单，作品仅在本页暂存。刷新或离开页面后会丢失，请先留下需求。</p><div class="wishlist-page-list" v-if="items.length">${listTemplate}</div><template v-else>${emptyTemplate}</template>` });
  app.config.compilerOptions.delimiters = ['[[', ']]']; app.mount(node);
});
document.addEventListener('click', (event) => {
  const open = event.target.closest('[data-open-wishlist]');
  if (open && openWishlist) { event.preventDefault(); openWishlist(); return; }
  const button = event.target.closest('[data-add-product]');
  if (!button) return;
  const data = button.dataset;
  const item = normalizeItem({ product_id: Number(data.productId), sku_id: data.skuId || null,
    name: data.productName, slug: data.productSlug, image: data.productImage,
    spec_name: data.specName, size_label: data.sizeLabel, line: data.productLine, quantity: 1 });
  if (!item) { notify('这件作品暂时无法加入，请直接联系顾问。'); return; }
  const row = wishlist.items.find((entry) => itemKey(entry) === itemKey(item));
  if (row) { row.quantity = quantity(row.quantity + 1); }
  else if (wishlist.items.length < 30) wishlist.items.push(item);
  else { notify('清单最多保留 30 项，请先移除部分作品后再加入。'); return; }
  notify(`已将${item.name}加入${storage.failed ? '本页暂存清单，刷新或离开后会丢失' : '意向清单'}`);
});

const detail = document.querySelector('[data-product-detail]');
const heroControls = document.querySelector('[data-hero-controls]');
if (heroControls) {
  const image = document.querySelector('[data-hero-image]');
  const slides = [...document.querySelectorAll('[data-hero-slide]')].filter((node) => safeImage(node.dataset.image));
  if (image && slides.length) {
    const state = reactive({ index: 0 });
    function select(index) {
      state.index = (index + slides.length) % slides.length;
      const slide = slides[state.index];
      image.src = slide.dataset.image; image.alt = slide.dataset.alt || '软装空间主视觉'; image.removeAttribute('srcset');
      slides.forEach((node, position) => { if (position === state.index) node.setAttribute('aria-current', 'true'); else node.removeAttribute('aria-current'); });
    }
    slides.forEach((slide, index) => slide.addEventListener('click', (event) => { event.preventDefault(); select(index); }));
    const app = createApp({ setup: () => ({ state, count: slides.length, move: (offset) => select(state.index + offset) }),
      template: '<button type="button" class="button button-secondary" @click="move(-1)" :disabled="count < 2" aria-label="查看上一张主视觉图片">上一张</button><p role="status" aria-live="polite" aria-atomic="true">主视觉 第 [[ state.index + 1 ]] / [[ count ]] 张</p><button type="button" class="button button-secondary" @click="move(1)" :disabled="count < 2" aria-label="查看下一张主视觉图片">下一张</button>'
    });
    app.config.compilerOptions.delimiters = ['[[', ']]']; app.mount(heroControls);
  }
}
if (detail) {
  const mainImage = detail.querySelector('[data-main-image]');
  detail.querySelectorAll('[data-gallery-image]').forEach((button) => button.addEventListener('click', () => {
    mainImage.src = button.dataset.galleryImage; mainImage.removeAttribute('srcset');
    detail.querySelectorAll('[data-gallery-image]').forEach((node) => node.setAttribute('aria-pressed', String(node === button)));
  }));
  const dialog = document.querySelector('#image-dialog');
  if (dialog && typeof dialog.showModal === 'function') {
    const controls = enhanceDialog(dialog);
    detail.querySelector('[data-zoom-image]')?.addEventListener('click', () => { dialog.querySelector('img').src = mainImage.src; controls.open(); });
  }
  const select = detail.querySelector('[data-sku-select]');
  const feedback = detail.querySelector('[data-sku-feedback]');
  if (select && feedback) {
    let skus = []; try { skus = JSON.parse(document.querySelector('#sku-data')?.textContent || '[]'); } catch { /* SSR selector remains available. */ }
    const selected = reactive({ id: select.value });
    select.addEventListener('change', () => { selected.id = select.value; });
    const app = createApp({ setup() { return { summary: computed(() => {
      const sku = skus.find((row) => String(row.id) === selected.id);
      return sku ? `已选：${sku.spec_name}${sku.size_label ? ' · ' + sku.size_label : ''}，最终报价由顾问量尺后确认。` : '可先收藏作品，规格由顾问协助确认。';
    }) }; }, template: '[[ summary ]]' });
    app.config.compilerOptions.delimiters = ['[[', ']]']; app.mount(feedback);
    watch(() => selected.id, (id) => { const sku = skus.find((row) => String(row.id) === id);
      const button = detail.querySelector('[data-add-product]');
      if (button) { button.dataset.skuId = sku?.id || ''; button.dataset.specName = sku?.spec_name || ''; button.dataset.sizeLabel = sku?.size_label || ''; }
    }, { immediate: true });
  }
}

const filters = document.querySelector('[data-filter-form]');
if (filters) {
  const results = document.querySelector('[data-product-results]');
  const statusNode = document.querySelector('[data-filter-status]');
  const state = reactive({ message: '' });
  const app = createApp({ setup: () => state, template: '[[ message ]]' });
  app.config.compilerOptions.delimiters = ['[[', ']]']; app.mount(statusNode);
  let controller;
  function syncControls() { const params = new URLSearchParams(location.search); filters.querySelectorAll('select').forEach((select) => { select.value = params.get(select.name) || ''; }); }
  async function refresh(url, push = true) {
    controller?.abort(); controller = new AbortController(); const current = controller;
    results.setAttribute('aria-busy', 'true'); state.message = '正在寻找合适的作品…';
    const timer = setTimeout(() => current.abort(), 15000);
    try {
      const response = await fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' }, signal: current.signal });
      if (!response.ok) throw new Error('response');
      const data = await response.json(); if (typeof data.html !== 'string') throw new Error('format');
      // Only server-rendered, autoescaped catalog HTML is inserted; user text is never rendered through v-html.
      results.innerHTML = data.html;
      document.querySelector('[data-result-count]').textContent = `共 ${data.count} 件作品`;
      if (data.title) document.title = data.title;
      if (push) history.pushState({}, '', url); syncControls(); state.message = '筛选已更新';
    } catch (error) { if (current !== controller) return; state.message = '筛选暂时未能更新，请重试或使用“应用筛选”重新加载页面。'; syncControls(); }
    finally { clearTimeout(timer); if (current === controller) results.removeAttribute('aria-busy'); }
  }
  filters.addEventListener('change', (event) => { if (event.target.matches('select')) refresh(filterUrl(location.href, Object.fromEntries(new FormData(filters)))); });
  // The submit button remains a full-page recovery path if asynchronous loading fails.
  filters.querySelector('[data-reset-filters]')?.addEventListener('click', (event) => { event.preventDefault(); refresh(location.pathname); });
  results.addEventListener('click', (event) => { const link = event.target.closest('[data-page-link]'); if (link) { event.preventDefault(); refresh(link.href); results.scrollIntoView({ block: 'start', behavior: 'auto' }); } });
  window.addEventListener('popstate', () => { syncControls(); refresh(location.pathname + location.search, false); });
}

document.querySelectorAll('[data-inquiry-form]').forEach((form, formIndex) => {
  const statusNode = form.querySelector('[data-form-status]');
  const status = reactive({ errors: {}, message: '', success: false });
  if (statusNode.textContent.trim()) status.errors._all = [statusNode.textContent.trim()];
  const labels = { contact_name: '称呼', phone: '手机号', city: '所在城市', category_intent: '品类意向', privacy_consent: '隐私政策', window_size: '窗户尺寸', room_size: '房间尺寸', message: '备注', items: '意向清单' };
  form.querySelectorAll('[data-error]').forEach((node) => {
    const field = node.dataset.error; const input = form.elements.namedItem(field);
    const first = input instanceof RadioNodeList ? input[0] : input;
    if (first) { first.id ||= `inquiry-${formIndex}-${field}`; node.id = `${first.id}-error`; first.setAttribute('aria-describedby', node.id); }
    if (node.textContent.trim()) status.errors[field] = [node.textContent.trim()];
  });
  const app = createApp({ setup: () => ({ status, labels, phoneHref: document.querySelector('#wishlist-island')?.dataset.phoneHref || '/contact/#contact',
    fieldId(field) { const input = form.elements.namedItem(field); return input instanceof RadioNodeList ? input[0]?.id : input?.id; }
  }), template: `<div v-if="status.success"><strong>已收到你的想法。</strong><p>[[ status.message ]]</p><p><a :href="phoneHref">着急的话，直接电话详谈更快。</a></p></div><div v-else-if="Object.keys(status.errors).length"><strong>请检查以下信息后再提交：</strong><ul><li v-for="(messages, field) in status.errors" :key="field"><a v-if="fieldId(field)" :href="'#' + fieldId(field)">[[ labels[field] || '提交信息' ]]：[[ messages.join(' ') ]]</a><span v-else>[[ messages.join(' ') ]]</span></li></ul></div>` });
  app.config.compilerOptions.delimiters = ['[[', ']]']; app.mount(statusNode);
  function showErrors(errors) {
    status.errors = errors;
    statusNode.classList.toggle('has-errors', Object.keys(errors).length > 0);
    form.querySelectorAll('[data-error]').forEach((node) => {
      node.textContent = (errors[node.dataset.error] || []).join(' ');
      const input = form.elements.namedItem(node.dataset.error);
      const nodes = input instanceof RadioNodeList ? [...input] : input ? [input] : [];
      nodes.forEach((field) => field.setAttribute('aria-invalid', String(Boolean(errors[node.dataset.error]))));
    });
  }
  function data() {
    const values = Object.fromEntries(new FormData(form));
    for (const key of ['contact_name', 'phone', 'city', 'window_size', 'room_size', 'message']) values[key] = String(values[key] || '').trim();
    values.privacy_consent = form.elements.privacy_consent.checked;
    values.items = inquiryItems(wishlist.items); return values;
  }
  let manualIntent = Boolean(Object.keys(status.errors).length);
  const intentSource = form.dataset.initialIntent || (location.pathname.startsWith('/rugs') ? 'rug' : 'curtain');
  function syncIntent() {
    if (!manualIntent) { const selected = inferIntent(wishlist.items, intentSource); form.querySelectorAll('[name=category_intent]').forEach((input) => { input.checked = input.value === selected; }); }
    const value = form.querySelector('[name=category_intent]:checked')?.value;
    form.querySelector('[data-size-field=window_size]').hidden = value === 'rug';
    form.querySelector('[data-size-field=room_size]').hidden = value === 'curtain';
    form.querySelector('[data-inquiry-items]').value = JSON.stringify(inquiryItems(wishlist.items));
  }
  watch(() => wishlist.items.map((row) => `${itemKey(row)}:${row.quantity}`).join(','), syncIntent, { immediate: true });
  form.addEventListener('change', (event) => { if (event.target.name === 'category_intent') { manualIntent = true; syncIntent(); } });
  form.noValidate = true;
  form.addEventListener('focusout', (event) => {
    const field = event.target.name; if (!labels[field]) return;
    const errors = { ...status.errors }; const issue = validateInquiry(data())[field];
    if (issue) errors[field] = issue; else delete errors[field]; showErrors(errors);
  });
  form.addEventListener('submit', async (event) => {
    event.preventDefault(); const button = form.querySelector('[type=submit]'); if (button.disabled) return;
    status.success = false; statusNode.classList.remove('success');
    const payload = data(); const errors = validateInquiry(payload); showErrors(errors);
    if (Object.keys(errors).length) { nextTick(() => statusNode.focus()); return; }
    button.disabled = true; button.setAttribute('aria-busy', 'true'); const original = button.innerHTML; button.textContent = '正在提交你的想法…';
    const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch('/api/inquiries/', { method: 'POST', credentials: 'same-origin', signal: controller.signal,
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': form.elements.csrfmiddlewaretoken.value }, body: JSON.stringify(payload) });
      const result = await response.json();
      if (!response.ok || !result.success) {
        const errors = result.errors || { _all: [response.status === 429 ? '提交较频繁，请稍后重试；着急的话直接电话详谈。' : '暂时未能提交，请稍后重试或直接电话详谈。'] };
        showErrors(Object.fromEntries(Object.entries(errors).map(([key, value]) => [key, Array.isArray(value) ? value : [String(value)]])));
        nextTick(() => statusNode.focus()); return;
      }
      showErrors({}); status.success = true; status.message = result.message; statusNode.classList.add('success');
      wishlist.items = []; saveWishlist(); form.reset(); manualIntent = false; syncIntent(); nextTick(() => statusNode.focus());
    } catch { showErrors({ _all: ['网络暂时未能连接。你的清单仍在，请重试，或直接电话详谈。'] }); nextTick(() => statusNode.focus()); }
    finally { clearTimeout(timer); button.disabled = false; button.removeAttribute('aria-busy'); button.innerHTML = original; }
  });
});

const articleBody = document.querySelector('[data-article-body]');
if (articleBody) {
  const headings = [...articleBody.querySelectorAll('h2,h3')];
  const toc = document.querySelector('[data-article-toc]');
  if (headings.length && toc && !toc.querySelector('a')) {
    const links = toc.querySelector('[data-toc-links]');
    headings.forEach((heading, index) => { heading.id ||= `article-section-${index}`; const link = document.createElement('a'); link.href = `#${heading.id}`; link.textContent = heading.textContent; links.append(link); });
    toc.hidden = false;
  }
}
