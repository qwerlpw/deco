(() => {
  const allowed = new Set(["P", "BR", "H2", "H3", "H4", "STRONG", "B", "EM", "I", "U", "UL", "OL", "LI", "BLOCKQUOTE", "A", "IMG"]);
  const imageUrl = (value) => value.startsWith("/") && !value.startsWith("//") || /^https:\/\//i.test(value);
  const clean = (value) => {
    const source = document.createElement("div");
    source.innerHTML = value;
    const copy = (node, parent) => {
      if (node.nodeType === Node.TEXT_NODE) {
        parent.append(document.createTextNode(node.nodeValue));
        return;
      }
      if (node.nodeType !== Node.ELEMENT_NODE || !allowed.has(node.tagName)) return;
      if (node.tagName === "IMG") {
        const src = node.getAttribute("src") || "";
        if (!imageUrl(src)) return;
        const image = document.createElement("img");
        image.src = src;
        image.alt = node.getAttribute("alt") || "";
        image.loading = "lazy";
        parent.append(image);
        return;
      }
      const element = document.createElement(node.tagName.toLowerCase());
      if (node.tagName === "A") {
        const href = node.getAttribute("href") || "";
        if (imageUrl(href) || href.startsWith("#") || /^mailto:/i.test(href)) element.href = href;
        element.rel = "noopener noreferrer";
      }
      node.childNodes.forEach((child) => copy(child, element));
      parent.append(element);
    };
    const result = document.createElement("div");
    source.childNodes.forEach((node) => copy(node, result));
    return result.innerHTML;
  };
  const initialize = () => document.querySelectorAll("textarea.admin-richtext").forEach((textarea) => {
    const toolbar = document.createElement("div");
    toolbar.className = "admin-richtext-toolbar";
    toolbar.setAttribute("role", "toolbar");
    toolbar.setAttribute("aria-label", "正文格式");
    const editor = document.createElement("div");
    editor.className = "admin-richtext-editor";
    editor.contentEditable = "true";
    editor.setAttribute("role", "textbox");
    editor.setAttribute("aria-multiline", "true");
    editor.setAttribute("aria-label", textarea.labels?.[0]?.textContent || "富文本正文");
    editor.innerHTML = clean(textarea.value);
    const commands = [["段落", "formatBlock", "p"], ["标题 2", "formatBlock", "h2"], ["标题 3", "formatBlock", "h3"], ["加粗", "bold"], ["无序列表", "insertUnorderedList"], ["有序列表", "insertOrderedList"]];
    for (const [label, command, value] of commands) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", () => {
        editor.focus();
        document.execCommand(command, false, value);
      });
      toolbar.append(button);
    }
    const imageButton = document.createElement("button");
    imageButton.type = "button";
    imageButton.textContent = "插入图片";
    imageButton.addEventListener("click", () => {
      const src = window.prompt("输入站内 /media/ 图片地址或 HTTPS 图片地址：");
      if (!src || !imageUrl(src.trim())) return;
      editor.focus();
      document.execCommand("insertImage", false, src.trim());
    });
    toolbar.append(imageButton);
    const sync = () => { textarea.value = clean(editor.innerHTML); };
    editor.addEventListener("input", sync);
    textarea.form?.addEventListener("submit", sync);
    textarea.after(toolbar, editor);
    textarea.hidden = true;
  });
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize, {once: true});
  } else {
    initialize();
  }
})();
