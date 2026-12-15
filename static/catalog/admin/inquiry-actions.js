(() => {
  const csrfToken = () => document.cookie.split(";").map((part) => part.trim()).find((part) => part.startsWith("csrftoken="))?.slice("csrftoken=".length);
  document.addEventListener("click", async (event) => {
    const button = event.target.closest(".inquiry-transition");
    if (!button) return;
    button.disabled = true;
    try {
      const response = await fetch(button.dataset.transitionUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {"X-CSRFToken": csrfToken(), "X-Requested-With": "XMLHttpRequest"},
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      window.location.reload();
    } catch (error) {
      button.disabled = false;
      window.alert(`状态更新失败：${error.message}`);
    }
  });
})();
