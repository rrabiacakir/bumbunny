/* Bum Bunny · yönetim paneli (menü, kategori, etkinlik, galeri, kampanya, denetim kaydı) */
"use strict";

const state = { me: null, categories: [], tags: [], products: [] };
const PRODUCTS_KEY = ["products", "", false];
const TABS = [["dashboard", "Özet"], ["settings", "İşletme Ayarları"], ["content", "Site Metinleri"], ["products", "Ürünler"], ["categories", "Kategoriler"], ["events", "Organizasyon Talepleri"], ["gallery", "Galeri"], ["campaigns", "Kampanyalar"], ["audit", "İşlem kayıtları"]];
const panel = h("main", { id: "panel", tabindex: "-1" });
const tabBar = h("nav", { class: "tabs", "aria-label": "Admin sections" });

// ---------------------------------------------------------------- yardımcılar
async function run(fn) {
  try { return await fn(); }
  catch (e) {
    if (e.status === 401) { location.href = "/admin/login"; return; }
    toast(e.message || "Something went wrong.", "error");
  }
}

function modal(title, body, wide = false) {
  const dlg = h("dialog", { class: "modal" + (wide ? " wide" : ""), "aria-label": title },
    h("div", { class: "modal-head" }, h("h2", {}, title), h("button", { class: "icon-btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")), body);
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg); dlg.showModal();
  return dlg;
}

function confirmBox(message, okLabel = "Sil") {
  return new Promise((resolve) => {
    const dlg = modal("Are you sure?", h("div", {}, h("p", {}, message), h("div", { class: "actions" },
      h("button", { class: "btn btn-ghost", type: "button", onclick: () => dlg.close() }, "İptal"),
      h("button", { class: "btn btn-danger", type: "button", onclick: () => { resolve(true); dlg.close(); } }, okLabel))));
    dlg.addEventListener("close", () => resolve(false));
  });
}

function field(label, input, name) {
  return h("label", { class: "field", dataset: { name: name || input.name || "" } }, label, input, h("span", { class: "err" }));
}

function setErrors(form, details = {}) {
  let first = null;
  $$(".field", form).forEach((f) => {
    const msg = details[f.dataset.name];
    f.classList.toggle("invalid", !!msg); $(".err", f).textContent = msg || "";
    if (msg && !first) first = $("input,select,textarea", f);
  });
  if (first) first.focus();
}

const when = (iso) => new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
const priceText = (p) => p.variants.map((v) => `${v.label} ${formatPrice(v.price)}`).join(" · ");
const isOwner = () => state.me.role === "OWNER";

function table(headers, rows, caption) {
  return h("div", { class: "table-wrap" }, h("table", {}, h("caption", { class: "sr-only" }, caption),
    h("thead", {}, h("tr", {}, headers.map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, rows)));
}

async function loadCategories() { state.categories = await api("/categories"); }
async function loadTags() { state.tags = await api("/tags"); }
async function loadProducts() {
  state.products = await api("/products");
  queryClient.setData(PRODUCTS_KEY, state.products);   // genel site için aynı önbellek anahtarı
}

// ---------------------------------------------------------------- ÜRÜNLER
function renderProducts() {
  const search = h("input", { type: "search", placeholder: "Search products…", "aria-label": "Search products" });
  const catSel = h("select", { "aria-label": "Filter by category" }, h("option", { value: "" }, "All categories"),
    state.categories.map((c) => h("option", { value: c.id }, c.name)));
  const body = h("div", {});

  const draw = () => {
    const term = search.value.trim().toLocaleLowerCase("tr");
    const list = state.products.filter((p) => (!catSel.value || p.category.id === Number(catSel.value)) && (!term || p.name.toLocaleLowerCase("tr").includes(term)));
    if (!list.length) { body.replaceChildren(h("p", { class: "empty" }, "No products found.")); return; }
    body.replaceChildren(table(["Product", "Category", "Prices", "Available", ""], list.map((p) => {
      const sw = h("input", { type: "checkbox", role: "switch", checked: p.is_available, "aria-label": `${p.name} available`,
        onchange: () => toggleAvailable(p, sw.checked, sw) });
      return h("tr", {},
        h("td", {}, h("strong", {}, p.name), p.is_daily ? h("span", { class: "badge-sm" }, "Daily") : null, p.cover ? h("span", { class: "badge-sm photo" }, "Photo") : null),
        h("td", {}, p.category.name), h("td", {}, priceText(p)),
        h("td", {}, h("label", { class: "switch" }, sw, h("span", { class: "track" }))),
        h("td", { class: "row-actions" },
          h("button", { class: "btn btn-sm", type: "button", onclick: () => openProductForm(p) }, "Düzenle"),
          h("button", { class: "btn btn-sm btn-danger-ghost", type: "button", onclick: () => deleteProduct(p) }, "Sil")));
    }), "Products"));
  };

  search.addEventListener("input", draw); catSel.addEventListener("change", draw);
  panel.replaceChildren(
    h("div", { class: "toolbar" }, h("h1", {}, "Products"), h("div", { class: "tools" }, search, catSel,
      isOwner() ? h("button", {class:"btn btn-sm", type:"button", onclick:openBulkPrices}, "Toplu fiyat") : null,
      h("button", { class: "btn btn-amber", type: "button", onclick: () => openProductForm(null) }, "+ Add product"))), body);
  draw();
}

/** İyimser güncelleme: anahtar anında değişir, sunucu reddederse geri alınır. */
async function toggleAvailable(p, checked, input) {
  input.disabled = true;
  p.is_available = checked; queryClient.setData(PRODUCTS_KEY, state.products);
  try {
    await api(`/products/${p.id}`, { method: "PATCH", body: { is_available: checked } });
    toast(`${p.name} is now ${checked ? "available" : "sold out"}.`);
  } catch (e) {
    p.is_available = !checked; input.checked = !checked; queryClient.setData(PRODUCTS_KEY, state.products);
    if (e.status === 401) location.href = "/admin/login"; else toast(e.message, "error");
  } finally { input.disabled = false; }
}

async function deleteProduct(p) {
  if (!(await confirmBox(`Delete “${p.name}” from the menu? This cannot be undone.`))) return;
  await run(async () => { await api(`/products/${p.id}`, { method: "DELETE" }); await Promise.all([loadProducts(), loadCategories()]); toast("Product deleted."); renderProducts(); });
}

function openProductForm(product) {
  const isNew = !product;
  const p = product || { name: "", category: { id: state.categories[0]?.id }, description: "", origin: "", is_daily: false, is_available: true, variants: [{ label: "Regular", price: "" }], tags: [], images: [] };
  let current = product;

  const name = h("input", { name: "name", maxlength: 80, required: true, value: p.name });
  const cat = h("select", { name: "category_id" }, state.categories.map((c) => h("option", { value: c.id, selected: c.id === p.category.id }, c.name)));
  const desc = h("textarea", { name: "description", maxlength: 500, rows: 3 }, p.description || "");
  const origin = h("input", { name: "origin", maxlength: 40, value: p.origin || "", placeholder: "e.g. Bostanlı" });
  const daily = h("input", { type: "checkbox", checked: p.is_daily });
  const avail = h("input", { type: "checkbox", checked: p.is_available });

  const variantsBox = h("div", { class: "variants" });
  const addVariant = (v = { label: "", price: "" }) => {
    const row = h("div", { class: "variant-row" },
      h("input", { "aria-label": "Size label", placeholder: "Size (e.g. Small)", maxlength: 30, value: v.label, "data-k": "label" }),
      h("input", { "aria-label": "Price in TL", placeholder: "Price", inputmode: "decimal", value: v.price, "data-k": "price" }),
      h("button", { class: "icon-btn", type: "button", "aria-label": "Remove size", onclick: () => { if ($$(".variant-row", variantsBox).length > 1) row.remove(); } }, "✕"));
    variantsBox.append(row);
  };
  p.variants.forEach(addVariant);

  const tagBox = h("div", { class: "tag-pick" }, state.tags.map((t) =>
    h("label", { class: "check" }, h("input", { type: "checkbox", value: t.id, checked: p.tags.some((x) => x.id === t.id) }), t.name)));

  const thumbs = h("div", { class: "thumbs" });
  const drawImages = () => {
    const figs = current.images.map((i) => h("figure", {},
      h("img", { src: i.url, alt: "" }),
      i.is_cover ? h("figcaption", {}, "Cover") : null,
      h("button", { class: "icon-btn", type: "button", "aria-label": "Delete photo",
        onclick: () => run(async () => { await api(`/products/${current.id}/images/${i.id}`, { method: "DELETE" }); await refreshCurrent(); }) }, "✕")));
    thumbs.replaceChildren(...(figs.length ? figs : [h("p", { class: "muted" }, "No photos yet.")]));
  };
  const refreshCurrent = async () => { current = await api(`/products/${current.id}`); drawImages(); await loadProducts(); renderProducts(); };
  const file = h("input", { type: "file", accept: "image/jpeg,image/png,image/webp", "aria-label": "Fotoğraf dosyası" });
  const upload = h("button", { class: "btn btn-sm", type: "button", onclick: () => run(async () => {
    if (!file.files[0]) { toast("Önce bir fotoğraf seçin.", "error"); return; }
    const fd = new FormData(); fd.append("image", file.files[0]);
    await api(`/products/${current.id}/images`, { method: "POST", form: fd }); file.value = ""; await refreshCurrent(); toast("Fotoğraf eklendi.");
  }) }, "Fotoğraf yükle");

  const form = h("form", { class: "form", novalidate: true },
    h("div", { class: "row" }, field("Name", name, "name"), field("Category", cat, "category_id")),
    field("Description (shown on the menu)", desc, "description"),
    h("div", { class: "row" }, field("Origin / note", origin, "origin"),
      h("div", { class: "checks" }, h("label", { class: "check" }, daily, "Fresh daily item"), h("label", { class: "check" }, avail, "Available now"))),
    h("div", { class: "field", dataset: { name: "variants" } }, h("span", { class: "label" }, "Sizes and prices (TL)"), variantsBox,
      h("button", { class: "btn btn-sm", type: "button", onclick: () => addVariant() }, "+ Add size"), h("span", { class: "err" })),
    h("fieldset", {}, h("legend", {}, "Tags"), tagBox),
    isNew ? h("p", { class: "muted" }, "You can add photos after saving the product.")
          : h("fieldset", {}, h("legend", {}, "Photos"), thumbs, h("div", { class: "upload-row" }, file, upload)),
    h("div", { class: "actions" }, h("button", { class: "btn btn-ghost", type: "button", onclick: () => dlg.close() }, "İptal"),
      h("button", { class: "btn btn-amber", type: "submit" }, isNew ? "Create product" : "Save changes")));

  if (!isNew) drawImages();
  const dlg = modal(isNew ? "New product" : "Edit product", form, true);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("button[type=submit]", form); btn.disabled = true;
    const body = {
      name: name.value, category_id: Number(cat.value), description: desc.value.trim() || null, origin: origin.value.trim() || null,
      is_daily: daily.checked, is_available: avail.checked,
      variants: $$(".variant-row", variantsBox).map((r) => ({ label: $("[data-k=label]", r).value, price: $("[data-k=price]", r).value })),
      tag_ids: $$("input[type=checkbox]", tagBox).filter((c) => c.checked).map((c) => Number(c.value)),
    };
    try {
      const saved = await api(isNew ? "/products" : `/products/${p.id}`, { method: isNew ? "POST" : "PATCH", body });
      await Promise.all([loadProducts(), loadCategories()]); renderProducts();
      toast(isNew ? "Product created." : "Changes saved.");
      if (isNew) { current = saved; dlg.close(); openProductForm(saved); } else dlg.close();
    } catch (err) {
      if (err.status === 401) { location.href = "/admin/login"; return; }
      setErrors(form, err.details); if (!Object.keys(err.details).length) toast(err.message, "error");
    } finally { btn.disabled = false; }
  });
}

// ---------------------------------------------------------------- KATEGORİLER
function renderCategories() {
  const rows = state.categories.map((c) => h("tr", {},
    h("td", {}, h("strong", {}, c.name)), h("td", {}, "/menu/" + c.slug), h("td", {}, String(c.sort_order)), h("td", {}, String(c.product_count)),
    h("td", { class: "row-actions" }, h("button", { class: "btn btn-sm", type: "button", onclick: () => openCategoryForm(c) }, "Düzenle"),
      isOwner() ? h("button", { class: "btn btn-sm btn-danger-ghost", type: "button", onclick: () => deleteCategory(c) }, "Sil") : null)));
  panel.replaceChildren(h("div", { class: "toolbar" }, h("h1", {}, "Categories"),
    h("button", { class: "btn btn-amber", type: "button", onclick: () => openCategoryForm(null) }, "+ Add category")),
    table(["Name", "Page", "Order", "Products", ""], rows, "Categories"));
}

function openCategoryForm(c) {
  const name = h("input", { name: "name", maxlength: 60, required: true, value: c ? c.name : "" });
  const order = h("input", { name: "sort_order", type: "number", min: 0, max: 999, value: c ? c.sort_order : "" , placeholder: "auto"});
  const form = h("form", { class: "form", novalidate: true }, field("Name", name, "name"), field("Order (lower comes first)", order, "sort_order"),
    h("div", { class: "actions" }, h("button", { class: "btn btn-ghost", type: "button", onclick: () => dlg.close() }, "İptal"), h("button", { class: "btn btn-amber", type: "submit" }, "Kaydet")));
  const dlg = modal(c ? "Edit category" : "New category", form);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = { name: name.value, sort_order: order.value === "" ? (c ? c.sort_order : null) : Number(order.value) };
    try {
      await api(c ? `/categories/${c.id}` : "/categories", { method: c ? "PATCH" : "POST", body });
      await Promise.all([loadCategories(), loadProducts()]); renderCategories(); dlg.close(); toast("Category saved.");
    } catch (err) { if (err.status === 401) location.href = "/admin/login"; else { setErrors(form, err.details); if (!Object.keys(err.details).length) toast(err.message, "error"); } }
  });
}

async function deleteCategory(c) {
  if (!(await confirmBox(`Delete the category “${c.name}”?`))) return;
  await run(async () => { await api(`/categories/${c.id}`, { method: "DELETE" }); await loadCategories(); renderCategories(); toast("Category deleted."); });
}

// ---------------------------------------------------------------- ETKİNLİK İSTEKLERİ
async function renderEvents() {
  const labels = {PENDING:"Bekliyor", APPROVED:"Onaylandı", REJECTED:"Reddedildi"};
  const status = h("select", {"aria-label":"Duruma göre filtrele"}, ["", "PENDING", "APPROVED", "REJECTED"].map(s => h("option", {value:s}, labels[s] || "Tüm talepler")));
  const body = h("div", {class:"event-requests"});
  const load = () => run(async () => {
    const list = await api("/events" + (status.value ? "?status=" + status.value : ""));
    if (!list.length) { body.replaceChildren(h("p", {class:"empty"}, "Henüz organizasyon talebi yok.")); return; }
    body.replaceChildren(...list.map(ev => h("article", {class:"card event-request"},
      h("div", {class:"event-request-heading"}, h("h2", {}, ev.purpose || "Organizasyon (önceki kayıt)"), h("span", {class:"status " + ev.status.toLowerCase()}, labels[ev.status])),
      h("p", {}, h("strong", {}, ev.contact_name), " · ", when(ev.event_date), " · ", ev.party_size, " kişi"),
      h("p", {class:"note"}, ev.message || "Ek not yok."),
      h("div", {class:"event-contact"}, h("a", {class:"btn btn-sm btn-light", href:"tel:"+ev.phone.replace(/[^+0-9]/g, "")}, "Ara: " + ev.phone), h("a", {class:"btn btn-sm btn-light", href:"mailto:"+ev.email}, "E-posta: " + ev.email)),
      h("div", {class:"row-actions"}, ...["APPROVED","REJECTED","PENDING"].filter(x=>x!==ev.status).map(x=>h("button", {class:"btn btn-sm "+(x==="APPROVED"?"btn-ok":x==="REJECTED"?"btn-danger-ghost":"btn-light"),type:"button",onclick:()=>setStatus(ev,x)}, x==="APPROVED"?"Onaylandı işaretle":x==="REJECTED"?"Reddedildi işaretle":"Beklemeye al"))))));
  });
  const setStatus = async (ev, next) => {
    if (!(await confirmBox(`${ev.contact_name}: ${labels[next]}. Bu işlem müşteriye otomatik mesaj göndermez.`, "Kaydet"))) return;
    await run(async () => { await api(`/events/${ev.id}`, {method:"PATCH", body:{status:next}}); toast("Talep durumu kaydedildi."); await load(); });
  };
  status.addEventListener("change", load);
  panel.replaceChildren(h("div", {class:"toolbar"}, h("h1", {}, "Organizasyon talepleri"), h("div", {class:"tools"}, status, h("button", {class:"btn btn-sm btn-light",type:"button",onclick:load}, "Yenile"))), h("p", {class:"muted"}, "Önce müşteriyle telefon veya e-posta üzerinden iletişime geçin. Ardından talebin durumunu güncelleyin. Durum değişikliği otomatik mesaj göndermez."), body);
  await load();
}

// ---------------------------------------------------------------- GALERİ
async function renderGallery() {
  const file = h("input", { type: "file", accept: "image/jpeg,image/png,image/webp", required: true, "aria-label": "Fotoğraf dosyası" });
  const caption = h("input", { maxlength: 120, placeholder: "Caption (optional)", "aria-label": "Caption" });
  const grid = h("div", { class: "thumbs big" });
  const draw = async () => {
    const items = await api("/gallery");
    const figs = items.map((g) => h("figure", {},
      h("img", { src: g.url, alt: g.caption || "" }),
      h("figcaption", {}, g.caption || "—"),
      h("button", { class: "icon-btn", type: "button", "aria-label": "Delete photo", onclick: async () => {
        if (await confirmBox("Bu fotoğraf galeriden silinsin mi?")) {
          await run(async () => { await api(`/gallery/${g.id}`, { method: "DELETE" }); toast("Fotoğraf silindi."); await draw(); });
        }
      } }, "✕")));
    grid.replaceChildren(...(figs.length ? figs : [h("p", { class: "empty" }, "No photos yet.")]));
  };
  const form = h("form", { class: "upload-row", onsubmit: (e) => { e.preventDefault(); run(async () => {
    if (!file.files[0]) { toast("Önce bir fotoğraf seçin.", "error"); return; }
    const fd = new FormData(); fd.append("image", file.files[0]); fd.append("caption", caption.value);
    await api("/gallery", { method: "POST", form: fd }); form.reset(); toast("Fotoğraf eklendi."); await draw(); }); } },
    file, caption, h("button", { class: "btn btn-amber", type: "submit" }, "Galeriye yükle"));
  panel.replaceChildren(h("div", { class: "toolbar" }, h("h1", {}, "Mekân galerisi")), h("div", { class: "card" }, form), grid);
  await run(draw);
}

// ---------------------------------------------------------------- KAMPANYALAR
async function renderCampaigns() {
  const body = h("div", { class: "cards" });
  const count = (c, role) => c.products.filter((p) => p.role === role).length;
  const load = () => run(async () => {
    const list = await api("/campaigns?all=1");
    const cards = list.map((c) => {
      const toggle = () => run(async () => {
        await api(`/campaigns/${c.id}`, { method: "PATCH", body: { is_active: !c.is_active } });
        await load();
      });
      const remove = async () => {
        if (!(await confirmBox(`Delete the campaign “${c.title}”?`))) return;
        await run(async () => { await api(`/campaigns/${c.id}`, { method: "DELETE" }); await load(); toast("Campaign deleted."); });
      };
      return h("article", { class: "card" },
        h("div", { class: "card-head" }, h("h3", {}, c.title),
          h("span", { class: "status " + (c.is_active ? "approved" : "rejected") }, c.is_active ? "ACTIVE" : "OFF")),
        h("p", {}, c.description || ""),
        h("p", {}, h("strong", {}, formatPrice(c.max_price)), ` · ${count(c, "DESSERT")} desserts · ${count(c, "DRINK")} drinks`),
        h("div", { class: "row-actions" },
          h("button", { class: "btn btn-sm", type: "button", onclick: () => openCampaignForm(c, load) }, "Düzenle"),
          h("button", { class: "btn btn-sm", type: "button", onclick: toggle }, c.is_active ? "Turn off" : "Turn on"),
          isOwner() ? h("button", { class: "btn btn-sm btn-danger-ghost", type: "button", onclick: remove }, "Sil") : null));
    });
    body.replaceChildren(...(cards.length ? cards : [h("p", { class: "empty" }, "No campaigns yet.")]));
  });
  panel.replaceChildren(h("div", { class: "toolbar" }, h("h1", {}, "Campaigns"),
    h("button", { class: "btn btn-amber", type: "button", onclick: () => openCampaignForm(null, load) }, "+ New campaign")), body);
  await load();
}

function openCampaignForm(c, reload) {
  const title = h("input", { name: "title", maxlength: 80, value: c ? c.title : "", required: true });
  const desc = h("textarea", { name: "description", maxlength: 300, rows: 2 }, c ? c.description || "" : "");
  const price = h("input", { name: "max_price", inputmode: "decimal", value: c ? c.max_price : "" });
  const active = h("input", { type: "checkbox", checked: c ? c.is_active : true });
  const chosen = (role) => new Set((c ? c.products : []).filter((p) => p.role === role).map((p) => p.product_id));
  const dessertIds = chosen("DESSERT"), drinkIds = chosen("DRINK");
  const isDessert = (p) => p.category.slug === "desserts";
  const pick = (label, list, selected, role) => h("fieldset", { "data-role": role }, h("legend", {}, label),
    h("div", { class: "tag-pick" }, list.map((p) => h("label", { class: "check" }, h("input", { type: "checkbox", value: p.id, checked: selected.has(p.id) }), p.name))));
  const dessertBox = pick("Desserts guests can pick", state.products.filter(isDessert), dessertIds, "DESSERT");
  const drinkBox = pick("Drinks guests can pick", state.products.filter((p) => !isDessert(p)), drinkIds, "DRINK");
  const form = h("form", { class: "form", novalidate: true },
    h("div", { class: "row" }, field("Title", title, "title"), field("Combo price (TL)", price, "max_price")),
    field("Description", desc, "description"),
    h("label", { class: "check" }, active, "Show on the website"),
    dessertBox, drinkBox, h("div", { class: "field", dataset: { name: "products" } }, h("span", { class: "err" })),
    h("div", { class: "actions" }, h("button", { class: "btn btn-ghost", type: "button", onclick: () => dlg.close() }, "İptal"), h("button", { class: "btn btn-amber", type: "submit" }, "Save campaign")));
  const dlg = modal(c ? "Edit campaign" : "New campaign", form, true);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const ids = (box, role) => $$("input:checked", box).map((i) => ({ product_id: Number(i.value), role }));
    const body = { title: title.value, description: desc.value.trim() || null, max_price: price.value, is_active: active.checked,
      products: [...ids(dessertBox, "DESSERT"), ...ids(drinkBox, "DRINK")] };
    try {
      await api(c ? `/campaigns/${c.id}` : "/campaigns", { method: c ? "PATCH" : "POST", body });
      dlg.close(); toast("Campaign saved."); reload();
    } catch (err) { if (err.status === 401) location.href = "/admin/login"; else { setErrors(form, err.details); if (!Object.keys(err.details).length) toast(err.message, "error"); } }
  });
}

// ---------------------------------------------------------------- DENETİM KAYDI
async function renderAudit() {
  panel.replaceChildren(h("div", { class: "toolbar" }, h("h1", {}, "Audit log")), h("p", { class: "muted" }, "Every admin change with who and when. Latest 100 entries."));
  await run(async () => {
    const rows = await api("/audit-logs?limit=100");
    panel.append(table(["When", "Admin", "Action", "Item", "Details"], rows.map((r) => h("tr", {}, h("td", {}, r.created_at), h("td", {}, r.admin || "—"),
      h("td", {}, h("span", { class: "badge-sm" }, r.action)), h("td", {}, `${r.entity} #${r.entity_id ?? "-"}`), h("td", {}, r.details || ""))), "Audit log"));
  });
}

// ---------------------------------------------------------------- parola
function openPasswordForm() {
  const cur = h("input", { type: "password", autocomplete: "current-password", name: "current_password" });
  const next = h("input", { type: "password", autocomplete: "new-password", name: "new_password", minlength: 10 });
  const form = h("form", { class: "form", novalidate: true }, field("Current password", cur, "current_password"), field("New password (min. 10 characters)", next, "new_password"),
    h("div", { class: "actions" }, h("button", { class: "btn btn-ghost", type: "button", onclick: () => dlg.close() }, "İptal"), h("button", { class: "btn btn-amber", type: "submit" }, "Change password")));
  const dlg = modal("Change password", form);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try { await api("/auth/password", { method: "POST", body: { current_password: cur.value, new_password: next.value } }); dlg.close(); location.href = "/admin/login"; }
    catch (err) { setErrors(form, err.details); if (!Object.keys(err.details).length) toast(err.message, "error"); }
  });
}

// ---------------------------------------------------------------- iskelet
const VIEWS = { dashboard: renderDashboard, settings: renderSettings, content: renderContentEditor, products: renderProducts, categories: renderCategories, events: renderEvents, gallery: renderGallery, campaigns: renderCampaigns, audit: renderAudit };

function show(tab) {
  if (!VIEWS[tab] || (["audit","settings","content"].includes(tab) && !isOwner())) tab = "products";
  history.replaceState(null, "", "#" + tab);
  $$("a", tabBar).forEach((a) => a.setAttribute("aria-current", a.dataset.tab === tab ? "page" : "false"));
  panel.replaceChildren(h("p", { class: "empty" }, "Yükleniyor…"));
  run(() => VIEWS[tab]());
}

async function boot() {
  try { state.me = await api("/auth/me"); } catch { location.href = "/admin/login"; return; }
  tabBar.replaceChildren(...TABS.filter(([k]) => !["audit","settings","content"].includes(k) || isOwner()).map(([k, label]) =>
    h("a", { href: "#" + k, dataset: { tab: k }, onclick: (e) => { e.preventDefault(); show(k); } }, label)));
  $("#app").replaceChildren(
    h("header", { class: "admin-top" }, h("div", { class: "wrap-admin top-inner" },
      h("strong", { class: "logo" }, "🐰 Bum Bunny · Yönetim"),
      h("div", { class: "who" }, h("span", {}, `${state.me.username} (${state.me.role.toLowerCase()})`),
        h("a", { class: "btn btn-sm btn-light", href: "/", target: "_blank", rel: "noopener" }, "Müşteri sitesini aç"),
        h("button", { class: "btn btn-sm btn-light", type: "button", onclick: openPasswordForm }, "Şifre"),
        h("button", { class: "btn btn-sm btn-light", type: "button", onclick: async (e) => { const btn=e.currentTarget; btn.disabled=true; try { await api("/auth/logout", {method:"POST"}); try { await api("/auth/me"); throw new Error("Oturum kapanmadı. Lütfen tekrar deneyin."); } catch (err) { if (err.status !== 401) throw err; } location.replace("/admin/login"); } catch(err) { toast(err.message || "Çıkış yapılamadı. Lütfen tekrar deneyin.","error"); btn.disabled=false; } } }, "Çıkış yap"))),
      h("div", { class: "wrap-admin" }, tabBar)),
    h("div", { class: "wrap-admin" }, panel));
  await run(() => Promise.all([loadCategories(), loadTags(), loadProducts()]));
  show(location.hash.slice(1) || "dashboard");
}

boot();

async function renderDashboard() {
  const data=await api("/dashboard");
  const cards=[["available","Mevcut ürün"],["sold_out","Tükendi"],["campaigns","Aktif kampanya"],["pending","Bekleyen organizasyon talebi"],["upcoming","Yaklaşan onaylı etkinlik"]];
  const share = h("section",{class:"card share-preview", "aria-label":"Bağlantı paylaşım önizlemesi"},h("h2",{},"Bağlantı paylaşım önizlemesi"),h("p",{class:"small"},"Önizleme yükleniyor…"));
  loadSharePreview(share);
  panel.replaceChildren(h("h1",{},"İşletme özeti"),h("div",{class:"dash-grid"},cards.map(([key,label])=>h("div",{class:"dash-card"},h("strong",{},data[key]),h("p",{},label)))),
    h("div",{class:"actions"},h("button",{class:"btn btn-amber",type:"button",onclick:()=>show("products")},"Menüyü yönet"),h("button",{class:"btn",type:"button",onclick:downloadQR},"Menü QR kodunu indir")),share);
}
async function loadSharePreview(section) {
  try {
    const res = await fetch("/",{cache:"no-store",credentials:"same-origin"});
    if(!res.ok) throw new Error("preview");
    const doc=new DOMParser().parseFromString(await res.text(),"text/html");
    const meta=key=>doc.querySelector('meta[property="'+key+'"]')?.content||"";
    const url=new URL(meta("og:url")||"/",location.origin);
    const image=new URL(meta("og:image")||"/img/home-exterior.jpg",location.origin);
    if(url.origin!==location.origin||image.origin!==location.origin)throw new Error("origin");
    const input=h("input",{type:"url",value:url.href,readonly:true,"aria-label":"Paylaşım bağlantısı"});
    const copy=h("button",{type:"button",class:"btn btn-sm",onclick:async()=>{try{await navigator.clipboard.writeText(url.href);toast("Bağlantı kopyalandı.");}catch{input.focus();input.select();toast("Bağlantıyı elle kopyalayın.");}}},"Bağlantıyı kopyala");
    section.replaceChildren(h("h2",{},"Bağlantı paylaşım önizlemesi"),
      h("div",{class:"share-preview-card"},h("img",{src:image.href,alt:"Paylaşım kapak görseli",loading:"lazy"}),h("div",{},h("strong",{},meta("og:title")||doc.title),h("p",{},meta("og:description")),h("small",{},url.hostname))),
      h("p",{class:"small"},"Bu önizleme sitenin gerçek meta verilerinden oluşturulur. WhatsApp’ın görünümü ve önbelleği farklı olabilir."),
      input,h("div",{class:"actions"},copy,h("a",{class:"btn btn-sm btn-light",href:"https://wa.me/?text="+encodeURIComponent(url.href),target:"_blank",rel:"noopener noreferrer"},"WhatsApp'ta paylaş"),h("a",{class:"btn btn-sm btn-light",href:"/sitemap.xml",target:"_blank",rel:"noopener"},"Site haritası")));
  } catch {section.replaceChildren(h("h2",{},"Bağlantı paylaşım önizlemesi"),h("p",{},"Önizleme yüklenemedi. Sayfayı yenileyip tekrar deneyin."));}
}
async function downloadQR() {
  await run(async()=>{
    const res=await fetch("/api/menu-qr",{credentials:"same-origin"});
    if (!res.ok) {const d=await res.json(); throw new ApiError(res.status,d.error);}
    const url=URL.createObjectURL(await res.blob());
    const a=h("a",{href:url,download:"bum-bunny-menu-qr.png"}); document.body.append(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
}
async function renderContentEditor() {
  const data=await api("/settings/content");
  const defs=data.fields, saved={...data.values}, draft={};
  const groups=[...new Set(Object.values(defs).map(d=>d.group))];
  const select=h("select",{"aria-label":"Sayfa veya bölüm"},groups.map(group=>h("option",{value:group},group)));
  const search=h("input",{type:"search",placeholder:"Metin veya başlık ara…","aria-label":"Site metni ara"});
  const fields=h("div",{class:"copy-fields"});
  const status=h("p",{role:"status",class:"small"});
  const save=h("button",{type:"submit",class:"btn btn-amber",disabled:true},"Değişiklikleri kaydet");
  const valueOf=key=>Object.hasOwn(draft,key)?draft[key]:(saved[key]??defs[key].default);
  function changed() {
    save.disabled=Object.keys(draft).length===0;
    status.textContent=save.disabled?"Kaydedilmemiş değişiklik yok.":Object.keys(draft).length+" alan kaydedilmeyi bekliyor.";
  }
  function setDraft(key,value) {
    if(value===(saved[key]??defs[key].default))delete draft[key]; else draft[key]=value;
    changed();
  }
  function draw() {
    const term=search.value.trim().toLocaleLowerCase("tr");
    const list=Object.entries(defs).filter(([key,d])=>term?(d.label+" "+d.group+" "+valueOf(key)).toLocaleLowerCase("tr").includes(term):d.group===select.value);
    fields.replaceChildren(...list.map(([key,d])=>{
      const input=d.max>150?h("textarea",{rows:3,maxlength:d.max}):h("input",{type:"text",maxlength:d.max});
      input.value=valueOf(key);
      const count=h("small",{class:"muted"},input.value.length+" / "+d.max);
      input.addEventListener("input",()=>{count.textContent=input.value.length+" / "+d.max;setDraft(key,input.value);});
      const reset=h("button",{type:"button",class:"btn btn-sm btn-light",onclick:()=>{input.value=d.default;count.textContent=input.value.length+" / "+d.max;setDraft(key,d.default);}},"Varsayılana dön");
      return h("div",{class:"card copy-field"},h("small",{},d.group),field(d.label,input,key),h("div",{class:"copy-field-bottom"},count,reset),h("details",{},h("summary",{},"Orijinal metin"),h("p",{},d.default)));
    }));
    if(!list.length)fields.replaceChildren(h("p",{class:"empty"},"Aramanıza uygun metin bulunamadı."));
  }
  select.addEventListener("change",()=>{search.value="";draw();});
  search.addEventListener("input",draw);
  const form=h("form",{class:"form copy-editor"},h("div",{class:"card copy-toolbar"},field("Sayfa veya bölüm",select,"group"),field("Tüm metinlerde ara",search,"search"),h("p",{class:"small"},"Boş bırakılan metin varsayılanına döner. Kaydetmeden önce değişikliklerinizi kontrol edin.")),fields,h("div",{class:"card copy-save"},status,save,h("a",{class:"btn btn-light",href:"/",target:"_blank",rel:"noopener"},"Müşteri sitesini aç")));
  form.addEventListener("submit",async e=>{
    e.preventDefault();
    if(!Object.keys(draft).length)return;
    const payload={...draft};
    save.disabled=true;
    const controls=$$("input,textarea,select,button",form); controls.forEach(el=>el.disabled=true);
    try {
      const values=await api("/settings/content",{method:"PUT",body:payload});
      for(const key of Object.keys(saved))delete saved[key];
      Object.assign(saved,values);
      for(const key of Object.keys(draft))delete draft[key];
      toast("Site metinleri kaydedildi.");
      draw();
    } catch(err){toast(err.message||"Metinler kaydedilemedi.","error");}
    finally{controls.forEach(el=>el.disabled=false);changed();}
  });
  panel.replaceChildren(h("h1",{},"Site metinleri"),h("p",{},"Müşteri sitesindeki başlıkları, açıklamaları, butonları ve paylaşım metinlerini kod kullanmadan düzenleyin. Ürünler ve kampanyalar kendi bölümlerinden yönetilir. Zorunlu güvenlik ve kişisel veri bildirimleri bu bölümden değiştirilemez."),form);
  draw();changed();
}

async function renderSettings() {
  const s=await api("/settings");
  const defs=[["address","Adres",250],["instagram","Instagram HTTPS bağlantısı",200],["phone","Telefon (+90…)",25],["whatsapp","WhatsApp (+90…)",25],["announcement","Duyuru",250]];
  const inputs=Object.fromEntries(defs.map(([key,label,max])=>[key,h("input",{name:key,value:s[key],maxlength:max,required:key==="address"})]));
  const days=[["mon","Pazartesi"],["tue","Salı"],["wed","Çarşamba"],["thu","Perşembe"],["fri","Cuma"],["sat","Cumartesi"],["sun","Pazar"]];
  const schedules=Object.fromEntries(days.map(([key])=>[key,h("input",{value:s.hours[key],placeholder:"09:00-23:00 / closed",maxlength:11})]));
  const events=h("input",{type:"checkbox",checked:s.events_enabled});
  const form=h("form",{class:"form"},defs.map(([key,label])=>field(label,inputs[key],key)),h("h2",{},"Çalışma saatleri"),h("p",{},"09:00-23:00 biçimi, kapalı gün için closed, bilinmiyorsa boş bırakın. Gece yarısını aşan saatler desteklenir."),days.map(([key,label])=>field(label,schedules[key],key)),h("label",{class:"check"},events,"Organizasyon taleplerini kabul et (canlıda aydınlatma metni ve iletişim süreci gerekli)"),h("button",{class:"btn btn-amber",type:"submit"},"Kaydet"));
  form.addEventListener("submit",async e=>{e.preventDefault(); const btn=$("button[type=submit]",form); btn.disabled=true;
    try {await api("/settings",{method:"PUT",body:{...Object.fromEntries(defs.map(([k])=>[k,inputs[k].value])),hours:Object.fromEntries(days.map(([k])=>[k,schedules[k].value.trim()])),events_enabled:events.checked}}); toast("Ayarlar kaydedildi."); refreshEventState();} catch(err){toast(err.message,"error");} finally {btn.disabled=false;}
  });
  const imageSettings = h("section", {class:"card site-image-settings"}, h("h2",{},"Site görselleri"),
    h("p",{},"Ana sayfa, organizasyon ve site logosunu burada değiştirin. JPG, PNG veya WebP; en fazla 12 MB."),
    ...[["home","Ana sayfa kapak fotoğrafı","/img/home-exterior.jpg"],["event","Organizasyon fotoğrafı","/img/event-interior.jpg"],["logo","Site logosu","/favicon.svg"]].map(([slot,label,fallback])=>{
      const preview=h("img",{class:"site-image-preview",src:s.site_images?.[slot]||fallback,alt:label});
      const file=h("input",{type:"file",accept:"image/jpeg,image/png,image/webp","aria-label":label});
      const status=h("p",{role:"status",class:"small"});
      const upload=h("button",{type:"button",class:"btn btn-amber btn-sm"},"Görseli yükle");
      const reset=h("button",{type:"button",class:"btn btn-sm"},"Varsayılana dön");
      const update=async(method)=>{
        if(method==="POST"&&!file.files[0]){status.textContent="Önce bir görsel seçin.";return;}
        upload.disabled=reset.disabled=true;
        try {
          const fd=new FormData(); if(method==="POST")fd.append("image",file.files[0]);
          const images=await api("/settings/images/"+slot,{method,...(method==="POST"?{form:fd}:{})});
          preview.src=images[slot]||fallback; file.value=""; status.textContent="Görsel güncellendi.";
        } catch(err){status.textContent=err.message||"Görsel güncellenemedi.";}
        finally{upload.disabled=reset.disabled=false;}
      };
      preview.addEventListener("error",()=>{if(preview.getAttribute("src")!==fallback)preview.src=fallback;});
      upload.addEventListener("click",()=>update("POST"));
      reset.addEventListener("click",()=>{if(window.confirm("Varsayılan görsele dönülsün mü?"))update("DELETE");});
      return h("div",{class:"site-image-row"},preview,h("div",{},h("h3",{},label),file,h("div",{class:"actions"},upload,reset),status));
    }));
  const eventState=h("p",{role:"status",class:"small"},"Organizasyon formu durumu kontrol ediliyor…");
  const refreshEventState=()=>api("/events/availability").then(p=>{eventState.textContent=p.enabled?"Müşteri formu açık. Yalnızca onaylı aydınlatma metni ve hukuka uygun veri işleme koşullarıyla kullanın.":"Müşteri formu kapalı. İşletme ayarını ve canlı ortam koşullarını kontrol edin.";}).catch(()=>{eventState.textContent="Form durumu doğrulanamadı.";});
  form.append(eventState);
  refreshEventState();
  panel.replaceChildren(h("h1",{},"İşletme ayarları"),form,imageSettings);
}
function openBulkPrices() {
  const cat=h("select",{},h("option",{value:""},"Tüm kategoriler"),state.categories.map(c=>h("option",{value:c.id},c.name)));
  const percent=h("input",{type:"number",min:-90,max:100,step:"0.01",placeholder:"Örn. 10",required:true});
  const result=h("div",{}); const apply=h("button",{type:"button",class:"btn btn-danger",disabled:true},"Onayla ve uygula");
  let pending=null;
  const invalidate=()=>{pending=null;apply.disabled=true;result.replaceChildren();};
  cat.addEventListener("change",invalidate);percent.addEventListener("input",invalidate);
  const form=h("form",{class:"form"},field("Kategori",cat,"category"),field("Değişim yüzdesi (+ zam / - indirim)",percent,"percent"),h("button",{type:"submit",class:"btn"},"Önizle"),result,apply);
  const dlg=modal("Toplu fiyat güncelleme",form,true);
  form.addEventListener("submit",async e=>{e.preventDefault(); invalidate();const btn=$("button[type=submit]",form);btn.disabled=true; const payload={category_id:cat.value?Number(cat.value):null,percent:percent.value,apply:false};
    try{const data=await api("/bulk-prices",{method:"POST",body:payload});if(payload.percent!==percent.value||payload.category_id!==(cat.value?Number(cat.value):null))return; pending={...payload,apply:true,expected:data.changes};result.replaceChildren(h("p",{},`${data.changes.length} fiyat değişecek.`),table(["Ürün","Eski","Yeni"],data.changes.map(r=>h("tr",{},h("td",{},r.name+" · "+r.label),h("td",{},formatPrice(r.old)),h("td",{},formatPrice(r.new)))),"Fiyat önizlemesi"));apply.disabled=false;}catch(err){toast(err.message,"error");}finally{btn.disabled=false;}
  });
  apply.addEventListener("click",async()=>{if(!pending)return;const approved=pending; if(!window.confirm("Önizlenen fiyatlar kalıcı olarak değiştirilsin mi?"))return;apply.disabled=true;try{await api("/bulk-prices",{method:"POST",body:approved});dlg.close();await loadProducts();renderProducts();toast("Fiyatlar güncellendi.");}catch(err){invalidate();toast(err.message,"error");}});
}
