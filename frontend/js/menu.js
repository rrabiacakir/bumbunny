const menuCopyReady = mountChrome("menu");
const menuBaseTitle = document.title;

(function () {
  const chipsEl = $("#chips"), menuEl = $("#menu"), search = $("#q");
  let categories = [], products = [], active = "", loaded = false, copy = {};   // active = kategori slug'ı ("" = hepsi)

  const slugFromPath = () => (location.pathname.match(/^\/menu\/([\w-]+)/) || [])[1] || "";

  function renderChips() {
    chipsEl.replaceChildren(...[{ slug: "", name: copyText(copy,"menu.all","Tümü") }, ...categories].map((c) =>
      h("button", { class: "chip", type: "button", "aria-pressed": String(c.slug === active), onclick: () => select(c.slug, true) }, c.name)));
  }

  function select(slug, push) {
    active = slug;
    if (push) history.pushState({ slug }, "", slug ? "/menu/" + slug : "/menu");
    renderChips(); renderMenu();
    if (push) { const tools = $(".menu-tools"); if (tools.getBoundingClientRect().top < 69 || tools.getBoundingClientRect().top > innerHeight) tools.scrollIntoView({block:"start"}); $(".chip[aria-pressed=true]")?.focus({preventScroll:true}); }
    document.title = (categories.find(c=>c.slug===slug)?.name ? categories.find(c=>c.slug===slug).name+" · " : "") + menuBaseTitle;
  }

  function renderMenu() {
    if (!loaded) return;
    const term = normalize(search.value.trim());
    const tag = $("#diet").value;
    const available = $("#available-only").checked;
    const visible = products.filter((p) => (!active || p.category.slug === active) &&
      (!term || normalize(p.name + " " + (p.description || "")).includes(term)) && (!tag || p.tags.some(t => t.name === tag && t.type === "DIETARY")) && (!available || p.is_available));
    if (!visible.length) { menuEl.replaceChildren(h("p", { class: "empty" }, term ? `“${search.value.trim()}” bulunamadı.` : "Bu filtreye uygun ürün yok.")); return; }
    const blocks = categories.map((c) => [c, visible.filter((p) => p.category.id === c.id)]).filter(([, list]) => list.length);
    menuEl.replaceChildren(...blocks.map(([c, list]) =>
      h("section", { class: "cat-block", id: c.slug },
        h("h2", {}, c.name, h("small", {}, list.length + " ürün")),
        h("div", { class: c.slug === "desserts" ? "products" : "products compact-menu" }, list.map((p) => productCard(p))))));
  }

  async function load() {
    menuEl.replaceChildren(h("div", { class: "products" }, skeletons(6)));
    try {
      const onUpdate = (fresh) => { categories = fresh; renderChips(); renderMenu(); };
      [categories, products] = await Promise.all([Queries.categories({ onUpdate }), Queries.products("", false, {
        onUpdate: (fresh) => { products = fresh; renderMenu(); } })]);
      const tags = [...new Set(products.flatMap(p => p.tags.filter(t => t.type === "DIETARY").map(t => t.name)))].sort();
      const diet = $("#diet");
      diet.replaceChildren(h("option", {value:""}, copyText(copy,"menu.diet","Tüm içerikler")), tags.map(t=>h("option", {value:t}, t)));
      diet.disabled = tags.length === 0;
      loaded = true;
      active = slugFromPath();
      if (active && !categories.some((c) => c.slug === active)) active = "";
      renderChips(); renderMenu();
    } catch (e) { menuEl.replaceChildren(stateBox(e.message, { error: true, retry: load })); }
  }

  function normalize(value) { return value.toLocaleLowerCase("tr").replace(/ı/g,"i").normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  search.addEventListener("input", renderMenu);
  $("#diet").addEventListener("change", renderMenu);
  $("#available-only").addEventListener("change", renderMenu);
  window.addEventListener("popstate", () => { active = slugFromPath(); renderChips(); renderMenu(); });
  Queries.campaigns().then((list) => { if (list.length) $("#campaign").replaceChildren(campaignBanner(list[0])); }).catch(() => {});
  menuCopyReady.then(values=>{copy=values||{};if(loaded){renderChips();const option=$("#diet option[value='']");if(option)option.textContent=copyText(copy,"menu.diet","Tüm içerikler");}});
  load();
})();
