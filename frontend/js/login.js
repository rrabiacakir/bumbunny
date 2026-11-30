(function () {
  const form = $("#login-form"), out = $("#login-error");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("button[type=submit]", form); btn.disabled = true; out.replaceChildren();
    try {
      await api("/auth/login", { method: "POST", body: Object.fromEntries(new FormData(form)) });
      location.href = "/admin";
    } catch (err) {
      out.replaceChildren(h("p", { class: "notice error" }, err.message));
      form.elements.password.value = ""; form.elements.password.focus();
    } finally { btn.disabled = false; }
  });
})();
