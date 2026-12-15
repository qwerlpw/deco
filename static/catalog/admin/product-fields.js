(() => {
  const line = document.getElementById("id_line");
  if (!line) return;
  const basis = document.getElementById("id_est_basis");
  const unit = document.getElementById("id_est_unit");
  const defaults = {
    curtain: {basis: "按 3.2m 标准大窗估算", unit: "整窗"},
    rug: {basis: "按 200×300cm 常规尺寸估算", unit: "200×300cm"},
  };
  let previous = line.value;
  const update = (changeDefaults = false) => {
    document.querySelectorAll("fieldset.product-line-fields").forEach((fieldset) => {
      const title = fieldset.querySelector("h2")?.textContent || "";
      fieldset.hidden = line.value === "rug" ? title.includes("窗帘") : title.includes("地毯");
    });
    if (changeDefaults && defaults[line.value] && defaults[previous]) {
      if (!basis.value || basis.value === defaults[previous].basis) basis.value = defaults[line.value].basis;
      if (!unit.value || unit.value === defaults[previous].unit) unit.value = defaults[line.value].unit;
    }
    previous = line.value;
  };
  update();
  line.addEventListener("change", () => update(true));
})();
