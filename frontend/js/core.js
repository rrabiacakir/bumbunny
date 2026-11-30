/* Bum Bunny · ortak istemci kodu: DOM yardımcıları, API, sorgu önbelleği (TanStack Query benzeri), header/footer */
"use strict";

// ---------------------------------------------------------------- DOM yardımcıları
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

/** h("div", {class:"x", onclick:fn}, "metin", child) — innerHTML kullanmadan güvenli DOM üretir (XSS'e karşı). */
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return el;
}

const money = new Intl.NumberFormat("tr-TR", { style: "currency", currency: "TRY", maximumFractionDigits: 2, minimumFractionDigits: 0 });
const formatPrice = (n) => money.format(n);

function toast(message, type = "ok") {
  const el = h("div", { class: "toast " + (type === "error" ? "error" : ""), role: "status" }, message);
  document.body.append(el);
  setTimeout(() => el.remove(), 3500);
}

// ---------------------------------------------------------------- API
class ApiError extends Error {
  constructor(status, message, details) { super(message); this.status = status; this.details = details || {}; }
}

async function api(path, { method = "GET", body, form } = {}) {
  const headers = { "X-Requested-With": "bumbunny" };
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  let res;
  try {
    res = await fetch("/api" + path, { method, headers, body: payload, credentials: "same-origin", signal: AbortSignal.timeout(10000) });
  } catch {
    throw new ApiError(0, "You seem to be offline. Please check your connection.");
  }
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* boş gövde */ }
  if (!res.ok) throw new ApiError(res.status, (data && data.error) || "Something went wrong.", data && data.details);
  if (data === null) throw new ApiError(res.status, "Invalid API response. Start the Flask server or local preview.");
  if (res.headers.get("X-Cache") === "STALE" && !$("#stale-notice")) {
    document.body.prepend(h("div", {id: "stale-notice", class: "demo-notice", role: "status"}, "Connection unavailable. Showing last saved information; prices may have changed."));
  }
  return data;
}

// ---------------------------------------------------------------- sorgu önbelleği
// useQuery / useMutation fikrinin küçük bir karşılığı: bellek önbelleği, staleTime, stale-while-revalidate,
// anahtar-önek ile invalidate ve iyimser (optimistic) güncelleme.
class QueryClient {
  constructor() { this.cache = new Map(); }
  _k(key) { return JSON.stringify(key); }
  getData(key) { const e = this.cache.get(this._k(key)); return e && e.data; }
  setData(key, updater) {
    const k = this._k(key); const e = this.cache.get(k) || { key, at: 0, promise: null };
    e.data = typeof updater === "function" ? updater(e.data) : updater; e.at = Date.now(); this.cache.set(k, e);
  }
  /** Veri tazeyse önbellekten döner; bayatsa önce eskiyi gösterir, arkada yeniler (onUpdate çağrılır). */
  async fetch(key, fn, { staleTime = 60_000, onUpdate } = {}) {
    const k = this._k(key); let e = this.cache.get(k);
    const refresh = () => {
      if (e && e.promise) return e.promise;           // aynı sorgu paylaşılır (deduplicate)
      e = e || { key, at: 0 }; this.cache.set(k, e);
      e.promise = fn().then((data) => { e.data = data; e.at = Date.now(); return data; })
                      .finally(() => { e.promise = null; });
      return e.promise;
    };
    if (e && "data" in e) {
      if (Date.now() - e.at > staleTime) refresh().then((d) => onUpdate && onUpdate(d)).catch(() => {});
      return e.data;
    }
    return refresh();
  }
  invalidate(prefix) {
    const p = JSON.stringify(prefix).slice(0, -1);
    for (const [k, e] of this.cache) if (k.startsWith(p)) e.at = 0;
  }
}
const queryClient = new QueryClient();

const Queries = {
  products: (category = "", daily = false, opts) =>
    queryClient.fetch(["products", category, daily], () => api(`/products?${new URLSearchParams({ ...(category && { category }), ...(daily && { daily: 1 }) })}`), opts),
  categories: (opts) => queryClient.fetch(["categories"], () => api("/categories"), opts),
  gallery: (opts) => queryClient.fetch(["gallery"], () => api("/gallery"), opts),
  campaigns: (opts) => queryClient.fetch(["campaigns"], () => api("/campaigns"), opts),
  tags: (opts) => queryClient.fetch(["tags"], () => api("/tags"), { staleTime: 300_000, ...opts }),
};

// ---------------------------------------------------------------- ortak parçalar
const LOGO = `<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="32" fill="#2F3A2C"/><ellipse cx="23" cy="20" rx="6" ry="14" fill="#F2C9C0"/><ellipse cx="41" cy="20" rx="6" ry="14" fill="#F2C9C0"/><ellipse cx="23" cy="21" rx="2.6" ry="9" fill="#C8793F"/><ellipse cx="41" cy="21" rx="2.6" ry="9" fill="#C8793F"/><ellipse cx="32" cy="42" rx="15" ry="13" fill="#FBF4E8"/><circle cx="26.5" cy="40" r="1.8" fill="#2F3A2C"/><circle cx="37.5" cy="40" r="1.8" fill="#2F3A2C"/><ellipse cx="32" cy="45" rx="2.4" ry="1.7" fill="#C8793F"/></svg>`;

const SITE = {
  address: "Balatçık, 8911/6. Sk. No: 3/A, 35620 Çiğli/İzmir",
  mapsUrl: "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent("Bum Bunny Coffee Balatçık 8911/6. Sk. No: 3/A 35620 Çiğli İzmir"),
  instagram: "https://www.instagram.com/bumbunnycoffee/",
};

function mountChrome(active) {
  const links = [["/", "Ana Sayfa", "home"], ["/menu", "Menü", "menu"], ["/venue", "Mekân", "venue"], ["/organizasyon", "Organizasyon", "events"], ["/location", "Konum", "location"]];
  const nav = h("nav", { class: "site-nav", id: "site-nav", "aria-label": "Main" },
    links.map(([href, label, key]) => h("a", { href, "aria-current": key === active ? "page" : false }, label)));
  const toggle = h("button", { class: "nav-toggle", "aria-expanded": "false", "aria-controls": "site-nav", "aria-label": "Toggle menu",
    onclick: () => { const open = nav.classList.toggle("open"); toggle.setAttribute("aria-expanded", String(open)); } }, h("span"));
  const brand = h("a", { class: "brand", href: "/", "aria-label": "Bum Bunny Coffee – home" });
  brand.insertAdjacentHTML("afterbegin", LOGO); // sabit, güvenilir SVG
  brand.append("Bum Bunny");
  $("#site-header").replaceWith(h("header", { class: "site-header" }, h("div", { class: "wrap" }, brand, toggle, nav)));

  const footer = h("footer", { class: "site-footer" }, h("div", { class: "wrap" },
    h("div", {}, h("h3", {}, "Bum Bunny Coffee"), h("p", {}, "Balatçık, İzmir’de taş kemerleri ve sıcak atmosferiyle bir konsept kafe."),
      h("p", { class: "small" }, "Costa Coffee ile")),
    h("div", {}, h("h3", {}, "Ziyaret"), h("p", { id: "footer-address" }, SITE.address), h("a", { id: "footer-map", href: SITE.mapsUrl, target: "_blank", rel: "noopener" }, "Yol tarifi")),
    h("div", {}, h("h3", {}, "Takip edin"), h("a", { id: "footer-instagram", href: SITE.instagram, target: "_blank", rel: "noopener" }, "@bumbunnycoffee"),
      h("p", { class: "small" }, h("a", { href: "/organizasyon" }, "Organizasyon talebi")))));
  $("#site-footer").replaceWith(footer);
  api("/settings").then(s => {
    $("#footer-address").textContent = s.address;
    $("#footer-map").href = directions(s.address);
    const ig = $("#footer-instagram");
    if (s.instagram) { ig.href = s.instagram; ig.textContent = "Instagram"; } else ig.remove();
    if (s.announcement) $(".site-header").after(h("div", {class:"demo-notice", role:"status"}, s.announcement));
    for (const el of $$("[data-site-address]")) el.textContent = s.address;
    for (const el of $$("[data-site-instagram]")) { if (s.instagram) el.href = s.instagram; else el.hidden = true; }
  }).catch(() => {});
}

/** Ürün kartı (menü ve ana sayfa ortak) */
function productCard(p, { showCategory = false } = {}) {
  return h("article", { class: "product" + (p.is_available ? "" : " sold") + (p.cover ? "" : " nophoto") },
    p.cover ? h("div", { class: "photo" }, h("img", { src: p.cover, alt: p.name, loading: "lazy" })) : null,
    p.is_daily ? h("span", { class: "pill daily" }, "Bugün mevcut") : null,
    p.is_available ? null : h("span", { class: "pill sold" }, "Tükendi"),
    h("div", { class: "body" },
      p.origin ? h("span", { class: "origin" }, "" + p.origin) : null,
      showCategory ? h("span", { class: "origin" }, p.category.name) : null,
      h("h3", {}, p.name),
      p.description ? h("p", { class: "desc" }, p.description) : null,
      p.tags.length ? h("div", { class: "tags" }, p.tags.map((t) => h("span", { class: "tag" }, t.name))) : null,
      h("div", { class: "prices" }, p.variants.map((v) =>
        h("span", { class: "price" }, p.variants.length > 1 || v.label !== "Regular" ? h("small", {}, v.label) : null, formatPrice(v.price))))));
}

function skeletons(n = 3) { return Array.from({ length: n }, () => h("div", { class: "skeleton" })); }

function stateBox(message, { error = false, retry } = {}) {
  return h("div", { class: "state" + (error ? " error" : "") }, h("p", {}, message), retry ? h("button", { class: "btn btn-dark", onclick: retry }, "Tekrar dene") : null);
}

function campaignBanner(c) {
  const list = (role) => c.products.filter((p) => p.role === role && p.is_available).map((p) => h("li", {}, p.name));
  return h("section", { class: "campaign", "aria-label": "Kampanya" },
    h("div", {}, h("span", { class: "eyebrow light" }, "Kampanya"), h("h2", {}, c.title), h("p", {}, c.description || ""),
      h("div", { class: "big" }, formatPrice(c.max_price))),
    c.products.length ? h("div", { class: "cols" }, h("div", {}, h("strong", {}, "Tatlı seç"), h("ul", {}, list("DESSERT"))),
      h("div", {}, h("strong", {}, "İçecek seç"), h("ul", {}, list("DRINK")))) : null);
}

function directions(address) { return "https://www.google.com/maps/dir/?api=1&destination=" + encodeURIComponent("Bum Bunny Coffee, " + address); }
