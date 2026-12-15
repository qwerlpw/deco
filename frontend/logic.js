const boundedText = (value, length = 200) => typeof value === 'string' ? value.slice(0, length) : '';
export const WISHLIST_KEY = 'deco-wishlist-v1';
export function createWishlistStorage(getStorage, onFailure) {
  let warned = false;
  function failed() { if (!warned) { warned = true; onFailure(); } }
  return {
    read() { try { return getStorage().getItem(WISHLIST_KEY); } catch { failed(); return null; } },
    write(items) { try { getStorage().setItem(WISHLIST_KEY, JSON.stringify(items)); return true; } catch { failed(); return false; } }
  };
}
export const quantity = (value) => Math.max(1, Math.min(99, Math.floor(Number(value)) || 1));
export const itemKey = (item) => `${item.product_id}:${item.sku_id ?? ''}`;
export function safeImage(value) {
  if (typeof value !== 'string') return '';
  return /^(\/(?!\/)|https?:\/\/)/i.test(value) ? value.slice(0, 2000) : '';
}
export function normalizeItem(item) {
  if (!item || typeof item !== 'object' || !Number.isSafeInteger(Number(item.product_id)) || Number(item.product_id) < 1) return null;
  const sku = item.sku_id == null || item.sku_id === '' ? null : Number(item.sku_id);
  if (sku !== null && (!Number.isSafeInteger(sku) || sku < 1)) return null;
  const slug = boundedText(item.slug);
  return {
    product_id: Number(item.product_id), sku_id: sku,
    name: boundedText(item.name) || '已收藏的作品',
    slug: /^[-\w\u4e00-\u9fff]+$/.test(slug) ? slug : '', image: safeImage(item.image),
    spec_name: boundedText(item.spec_name), size_label: boundedText(item.size_label),
    line: item.line === 'rug' ? 'rug' : 'curtain', quantity: quantity(item.quantity)
  };
}
export function recoverWishlist(raw) {
  try {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    const items = [];
    for (const value of parsed.slice(0, 300)) {
      const item = normalizeItem(value);
      if (!item) continue;
      const existing = items.find((row) => itemKey(row) === itemKey(item));
      if (existing) existing.quantity = quantity(existing.quantity + item.quantity);
      else if (items.length < 30) items.push(item);
    }
    return items;
  } catch { return []; }
}
export function inferIntent(items, source = 'curtain') {
  if (!items.length) return ['curtain', 'rug', 'both'].includes(source) ? source : 'curtain';
  const lines = new Set(items.map((row) => row.line));
  return lines.size > 1 ? 'both' : lines.has('rug') ? 'rug' : 'curtain';
}
export function inquiryItems(items) {
  return items.map((row) => ({ product_id: row.product_id, sku_id: row.sku_id, quantity: quantity(row.quantity) }));
}
export function filterUrl(current, values) {
  const url = new URL(current, 'https://deco.local');
  url.searchParams.delete('page');
  for (const [key, value] of Object.entries(values)) {
    if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
  }
  return url.pathname + (url.search ? url.search : '');
}
export function validateInquiry(data) {
  const errors = {};
  if (!String(data.contact_name || '').trim()) errors.contact_name = ['请填写称呼，方便顾问与您交流。'];
  if (!/^1\d{10}$/.test(String(data.phone || '').trim())) errors.phone = ['请填写 11 位、以 1 开头的手机号。'];
  if (!String(data.city || '').trim()) errors.city = ['请填写所在城市，便于确认服务范围。'];
  if (!['curtain', 'rug', 'both'].includes(data.category_intent)) errors.category_intent = ['请选择需要咨询的品类。'];
  if (data.privacy_consent !== true) errors.privacy_consent = ['请阅读并同意隐私政策后提交。'];
  return errors;
}
