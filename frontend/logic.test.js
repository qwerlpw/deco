import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createSSRApp } from 'vue';
import { renderToString } from '@vue/server-renderer';
import { recoverWishlist, normalizeItem, inferIntent, inquiryItems, filterUrl, validateInquiry, createWishlistStorage } from './logic.js';
const item = { product_id: 1, sku_id: 2, name: '素色窗帘', slug: 'linen', line: 'curtain', quantity: 1 };
test('损坏或非数组的清单恢复为空，丢弃非法产品', () => {
  for (const value of ['broken', '{}', 'null', '']) assert.deepEqual(recoverWishlist(value), []);
  assert.deepEqual(recoverWishlist(JSON.stringify([{ ...item, product_id: -1 }])), []);
});
test('数量限定 1 至 99；相同产品不同规格分别保留', () => {
  assert.equal(normalizeItem({ ...item, quantity: 0 }).quantity, 1);
  assert.equal(normalizeItem({ ...item, quantity: 100 }).quantity, 99);
  assert.equal(normalizeItem({ ...item, quantity: 'abc' }).quantity, 1);
  const rows = recoverWishlist(JSON.stringify([item, item, { ...item, sku_id: 3 }]));
  assert.equal(rows.length, 2);
  assert.equal(rows[0].quantity, 2);
});
test('按清单与来源推断品类，只提交可信身份字段', () => {
  assert.equal(inferIntent([], 'rug'), 'rug');
  assert.equal(inferIntent([item]), 'curtain');
  assert.equal(inferIntent([item, { ...item, line: 'rug' }]), 'both');
  assert.deepEqual(inquiryItems([item]), [{ product_id: 1, sku_id: 2, quantity: 1 }]);
});
test('筛选保留路径，修改筛选后重置页码，空字段移除', () => {
  assert.equal(filterUrl('https://example.com/rugs/?page=2&material=羊毛', { material: '', sort: 'price' }), '/rugs/?sort=price');
});
test('提交前校验手机号、隐私和必填项', () => {
  const data = { contact_name: '李女士', phone: '13800138000', city: '上海', category_intent: 'both', privacy_consent: true };
  assert.deepEqual(validateInquiry(data), {});
  const errors = validateInquiry({ ...data, phone: '120', privacy_consent: false });
  assert.ok(errors.phone && errors.privacy_consent);
});
test('读取和写入均失败仍提示一次当前页暂存，写入返回失败', () => {
  const warnings = [];
  const store = createWishlistStorage(() => ({ getItem() { throw Error('blocked'); }, setItem() { throw Error('blocked'); } }), () => warnings.push('本页暂存'));
  assert.equal(store.read(), null);
  assert.equal(store.write([item]), false);
  assert.equal(store.write([item]), false);
  assert.deepEqual(warnings, ['本页暂存']);
});
test('读取正常、配额不足时首次写入提示；正常写入准确保存身份', () => {
  let warnings = 0;
  const blocked = createWishlistStorage(() => ({ getItem() { return '[]'; }, setItem() { throw Error('quota'); } }), () => warnings++);
  assert.equal(blocked.read(), '[]'); assert.equal(blocked.write([item]), false); assert.equal(warnings, 1);
  const values = new Map();
  const normal = createWishlistStorage(() => ({ getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) }), () => assert.fail('should not warn'));
  assert.equal(normal.write([item]), true);
  assert.deepEqual(JSON.parse(normal.read()), [item]);
});
test('清单抽屉按配置展示96px微信二维码与无二维码说明', async () => {
  const source = readFileSync(new URL('./islands.js', import.meta.url), 'utf8');
  const list = source.match(/const listTemplate = `([\s\S]*?)`;/)[1];
  const empty = source.match(/const emptyTemplate = `([\s\S]*?)`;/)[1];
  const template = source.match(/template:\s*`(<dialog class="wishlist-dialog"[\s\S]*?)`/)[1].replaceAll('${listTemplate}', list).replaceAll('${emptyTemplate}', empty);
  const render = async (qrUrl, failed = false) => {
    const app = createSSRApp({ template, setup: () => ({ items: [], phoneHref: '/contact/', phone: '预约咨询', hours: '工作日', qrUrl, storage: { failed } }) });
    app.config.compilerOptions.delimiters = ['[[', ']]']; return renderToString(app);
  };
  const html = await render('/media/wechat.webp');
  assert.match(html, /src="\/media\/wechat\.webp"/);
  assert.match(html, /width="96" height="96"/);
  assert.match(html, /alt="联系顾问微信二维码"/);
  assert.match(await render(''), /微信二维码待配置/);
  assert.match(await render('', true), /此浏览器无法保存清单，作品仅在本页暂存/);
});
