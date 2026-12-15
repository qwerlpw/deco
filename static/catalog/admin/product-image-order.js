(() => {
  const renumber = (body) => {
    [...body.querySelectorAll("tr.form-row")].filter((row) => !row.classList.contains("empty-form") && !row.classList.contains("deleted")).forEach((row, index) => {
      const input = row.querySelector('input[name$="-order"]');
      if (input) input.value = index;
    });
  };
  document.querySelectorAll(".inline-group tbody").forEach((body) => {
    body.querySelectorAll(".image-drag-handle").forEach((handle) => {
      const row = handle.closest("tr");
      if (!row) return;
      row.classList.add("image-inline-row");
      row.draggable = true;
      handle.addEventListener("keydown", (event) => {
        if (!["ArrowUp", "ArrowDown"].includes(event.key)) return;
        event.preventDefault();
        const adjacent = event.key === "ArrowUp" ? row.previousElementSibling : row.nextElementSibling;
        if (!adjacent || adjacent.classList.contains("empty-form")) return;
        if (event.key === "ArrowUp") body.insertBefore(row, adjacent);
        else body.insertBefore(adjacent, row);
        renumber(body);
        handle.focus();
      });
    });
    let dragged = null;
    body.addEventListener("dragstart", (event) => {
      if (!event.target.closest(".image-drag-handle")) {
        event.preventDefault();
        return;
      }
      dragged = event.target.closest("tr");
      dragged?.setAttribute("aria-grabbed", "true");
      event.dataTransfer.effectAllowed = "move";
    });
    body.addEventListener("dragover", (event) => {
      const target = event.target.closest("tr.form-row");
      if (!dragged || !target || target === dragged || target.classList.contains("empty-form")) return;
      event.preventDefault();
      const after = event.clientY > target.getBoundingClientRect().top + target.offsetHeight / 2;
      body.insertBefore(dragged, after ? target.nextSibling : target);
    });
    body.addEventListener("drop", (event) => {
      if (!dragged) return;
      event.preventDefault();
      dragged.removeAttribute("aria-grabbed");
      renumber(body);
      dragged = null;
    });
    body.addEventListener("dragend", () => {
      dragged?.removeAttribute("aria-grabbed");
      dragged = null;
      renumber(body);
    });
  });
})();
