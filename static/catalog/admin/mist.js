(() => {
  const sidebar = document.getElementById("deco-nav-sidebar");
  const toggle = document.querySelector(".deco-mobile-toggle");
  const close = document.querySelector(".deco-nav-close");
  const backdrop = document.querySelector(".deco-nav-backdrop");
  const mobile = window.matchMedia("(max-width: 767px)");

  if (sidebar && toggle && close && backdrop) {
    const setOpen = (open, restoreFocus = true) => {
      document.body.classList.toggle("deco-nav-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      sidebar.inert = mobile.matches && !open;
      backdrop.hidden = !open;
      if (open) {
        close.focus();
      } else if (restoreFocus) {
        toggle.focus();
      }
    };
    const adapt = () => {
      toggle.hidden = !mobile.matches;
      close.hidden = !mobile.matches;
      setOpen(false, false);
    };
    toggle.addEventListener("click", () => setOpen(!document.body.classList.contains("deco-nav-open")));
    close.addEventListener("click", () => setOpen(false));
    backdrop.addEventListener("click", () => setOpen(false));
    document.addEventListener("keydown", (event) => {
      if (!document.body.classList.contains("deco-nav-open")) return;
      if (event.key === "Escape") {
        event.preventDefault();
        setOpen(false);
      } else if (event.key === "Tab") {
        const controls = [...sidebar.querySelectorAll('a[href], button:not([hidden])')];
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    });
    mobile.addEventListener("change", adapt);
    adapt();
  }

  document.querySelectorAll(".deco-password-toggle").forEach((button) => {
    const password = document.getElementById(button.getAttribute("aria-controls"));
    if (!password) return;
    button.hidden = false;
    button.addEventListener("click", () => {
      const visible = password.type === "password";
      password.type = visible ? "text" : "password";
      button.setAttribute("aria-pressed", String(visible));
      button.setAttribute("aria-label", visible ? "隐藏密码" : "显示密码");
    });
  });

  document.querySelectorAll(".deco-account").forEach((account) => {
    account.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && account.open) {
        account.open = false;
        account.querySelector("summary").focus();
      }
    });
    document.addEventListener("click", (event) => {
      if (!account.contains(event.target)) account.open = false;
    });
  });

  const loginError = document.querySelector(".deco-login .errornote[tabindex]");
  if (loginError) loginError.focus();
})();
