(function (origin) {
  'use strict';
  if (location.origin !== origin || window.__decoExcelDownloads) return;

  const maxBytes = 20 * 1024 * 1024;
  const excelMimes = new Set([
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.ms-excel',
  ]);
  let busy = false;
  let disabledButtons = [];
  let status;

  function showStatus(message, error) {
    if (!status || !status.isConnected) {
      status = document.createElement('div');
      status.setAttribute('role', 'status');
      status.setAttribute('aria-live', 'polite');
      status.style.cssText = 'padding:12px;margin:12px;border:1px solid #9eb7ab;border-radius:8px;background:#f1f7f4;color:#214d3d;';
      (document.querySelector('#content') || document.body).prepend(status);
    }
    status.textContent = message;
    status.style.color = error ? '#a12b22' : '#214d3d';
  }

  function complete(message, error) {
    busy = false;
    disabledButtons.forEach(function (button) { button.disabled = false; });
    disabledButtons = [];
    showStatus(message, error);
  }

  function start() {
    if (busy) {
      showStatus('已有 Excel 正在导出或保存，请先完成或取消。', true);
      return false;
    }
    if (!window.DecoExcel || typeof window.DecoExcel.postMessage !== 'function') {
      showStatus('请更新 Android 系统 WebView 后再导出 Excel。', true);
      return false;
    }
    busy = true;
    showStatus('正在生成 Excel，请稍候…', false);
    return true;
  }

  function filename(disposition) {
    const encoded = disposition.match(/filename\*\s*=\s*UTF-8''([^;]+)/i);
    if (encoded) {
      try { return decodeURIComponent(encoded[1].trim()); } catch (_) { /* Use ordinary filename. */ }
    }
    const plain = disposition.match(/filename\s*=\s*(?:"([^"]*)"|([^;]*))/i);
    return plain ? (plain[1] || plain[2]).trim() : 'inquiries.xlsx';
  }

  async function readLimited(response) {
    const declaredSize = Number(response.headers.get('Content-Length'));
    if (declaredSize > maxBytes) throw new Error('Excel 超过 20 MiB，无法保存。');
    if (!response.body || typeof response.body.getReader !== 'function') {
      throw new Error('请更新 Android 系统 WebView 后再导出 Excel。');
    }
    const reader = response.body.getReader();
    const chunks = [];
    let size = 0;
    try {
      while (true) {
        const result = await reader.read();
        if (result.done) break;
        size += result.value.byteLength;
        if (size > maxBytes) throw new Error('Excel 超过 20 MiB，无法保存。');
        chunks.push(result.value);
      }
    } catch (error) {
      await reader.cancel().catch(function () {});
      throw error;
    } finally {
      reader.releaseLock();
    }
    if (!size) throw new Error('Excel 文件为空，请重试。');
    return new Blob(chunks);
  }

  async function saveResponse(response) {
    if (!response.ok) throw new Error('导出失败（HTTP ' + response.status + '），请检查登录状态和权限后重试。');
    if (new URL(response.url).origin !== origin) throw new Error('导出来源无效，请返回询盘列表重试。');
    const mime = (response.headers.get('Content-Type') || '').split(';')[0].trim().toLowerCase();
    const disposition = response.headers.get('Content-Disposition') || '';
    if (!excelMimes.has(mime) || !/^\s*attachment(?:\s*;|\s*$)/i.test(disposition)) {
      throw new Error('未收到 Excel 附件，请检查登录状态、权限和所选询盘后重试。');
    }
    const blob = await readLimited(response);
    const base64 = await new Promise(function (resolve, reject) {
      const reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result).split(',')[1]); };
      reader.onerror = function () { reject(new Error('读取 Excel 失败，请重试。')); };
      reader.readAsDataURL(blob);
    });
    showStatus('请选择 Excel 保存位置；可取消保存。', false);
    window.DecoExcel.postMessage(JSON.stringify({ type: 'saveExcel', filename: filename(disposition), mime: mime, base64: base64 }));
  }

  async function downloadGet(url) {
    if (!start()) return;
    try {
      if (new URL(url, location.href).origin !== origin) throw new Error('只能保存当前网站的 Excel 附件。');
      await saveResponse(await fetch(url, { credentials: 'same-origin', redirect: 'error' }));
    } catch (error) {
      complete(error instanceof TypeError ? '下载失败，请检查网络和登录状态后重试。' : error.message, true);
    }
  }

  window.__decoExcelDownloads = {
    complete: complete, showStatus: showStatus, downloadGet: downloadGet,
    setPending: function () { busy = true; showStatus('请先完成或取消正在进行的 Excel 保存。', false); },
  };
  if (location.pathname !== '/admin/catalog/inquiry/') return;
  const form = document.querySelector('#changelist-form');
  if (!form) return;
  form.addEventListener('submit', async function (event) {
    const submitter = event.submitter;
    const actions = form.querySelectorAll('select[name="action"]');
    const index = submitter && submitter.name === 'index' ? Number(submitter.value) : 0;
    if (!Number.isInteger(index) || index < 0 || !actions[index] || actions[index].value !== 'export_inquiries') return;
    event.preventDefault();
    if (!start()) return;
    try {
      // Django's select[name=action] shadows form.action with a form control.
      const url = new URL(form.getAttribute('action') || location.href, location.href);
      if (url.origin !== origin || (form.getAttribute('method') || 'get').toLowerCase() !== 'post') throw new Error('导出表单无效，请刷新询盘列表。');
      const body = submitter ? new FormData(form, submitter) : new FormData(form);
      // Older WebViews may ignore FormData's submitter argument.
      if (submitter && submitter.name && !body.has(submitter.name)) body.append(submitter.name, submitter.value);
      disabledButtons = Array.from(form.querySelectorAll('button[name="index"], input[type="submit"][name="index"]')).filter(function (button) { return !button.disabled; });
      disabledButtons.forEach(function (button) { button.disabled = true; });
      await saveResponse(await fetch(url.href, { method: 'POST', body: body, credentials: 'same-origin', redirect: 'error' }));
    } catch (error) {
      complete(error instanceof TypeError ? '导出失败，请检查网络和登录状态后重试。' : error.message, true);
    }
  });
})(__DECO_ORIGIN__);
