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
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 10000);
    try { res = await fetch("/api" + path, { method, headers, body: payload, credentials: "same-origin", signal: controller.signal }); }
    finally { clearTimeout(timer); }
  } catch {
    throw new ApiError(0, "Bağlantı kurulamadı. İnternet bağlantınızı kontrol edin.");
  }
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* boş gövde */ }
  if (!res.ok) throw new ApiError(res.status, (data && data.error) || "Bir sorun oluştu.", data && data.details);
  if (data === null) throw new ApiError(res.status, "Sunucudan geçerli yanıt alınamadı.");
  if (res.headers.get("X-Cache") === "STALE" && !$("#stale-notice")) {
    document.body.prepend(h("div", {id: "stale-notice", class: "demo-notice", role: "status"}, "Bağlantı yok. Son kaydedilen bilgiler gösteriliyor; fiyatlar değişmiş olabilir."));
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

function hoursStatus(hours, now = new Date()) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-GB", {timeZone:"Europe/Istanbul", weekday:"short", hour:"2-digit", minute:"2-digit", hourCycle:"h23"}).formatToParts(now).map(p=>[p.type,p.value]));
  const days = ["mon","tue","wed","thu","fri","sat","sun"];
  const index = days.indexOf(parts.weekday.toLowerCase());
  const current = hours?.[days[index]], previous = hours?.[days[(index+6)%7]];
  const minutes = value => Number(value.slice(0,2))*60 + Number(value.slice(3));
  const pair = value => typeof value === "string" && /^(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d$/.test(value) ? value.split("-").map(minutes) : null;
  const time = Number(parts.hour)*60+Number(parts.minute);
  const today = pair(current), yesterday = pair(previous);
  const ends = [];
  if (yesterday && yesterday[0] > yesterday[1] && time < yesterday[1]) ends.push(yesterday[1]);
  if (today && time >= today[0] && (today[0] > today[1] || time < today[1])) ends.push(today[1]+(today[0]>today[1]?1440:0));
  if (ends.length) {
    const end = Math.max(...ends), clock = end%1440;
    const label = String(Math.floor(clock/60)).padStart(2,"0")+":"+String(clock%60).padStart(2,"0");
    return "Şu an açık · "+(end>=1440?"yarın ":"")+label+"’a kadar";
  }
  if (!current || !previous) return "Çalışma saatleri doğrulanamadı";
  if (today && time < today[0]) return "Şu an kapalı · "+String(Math.floor(today[0]/60)).padStart(2,"0")+":"+String(today[0]%60).padStart(2,"0")+"’da açılıyor";
  return "Şu an kapalı (normal çalışma saatleri)";
}
function isSiteUpload(url) { return typeof url === "string" && /^\/uploads\/[a-f0-9]{32}\.webp$/.test(url); }

function copyText(values,key,fallback) { return typeof values?.[key] === "string" && values[key].trim() ? values[key] : fallback; }

function mountChrome(active) {
  const links = [["/", "Ana Sayfa", "home"], ["/menu", "Menü", "menu"], ["/venue", "Mekân", "venue"], ["/organizasyon", "Organizasyon", "events"], ["/location", "Konum", "location"]];
  const nav = h("nav", { class: "site-nav", id: "site-nav", "aria-label": "Ana menü" },
    links.map(([href, label, key]) => h("a", { href, "aria-current": key === active ? "page" : false, "data-copy": "nav."+key }, label)));
  const toggle = h("button", { class: "nav-toggle", "aria-expanded": "false", "aria-controls": "site-nav", "aria-label": "Menüyü aç veya kapat",
    onclick: () => { const open = nav.classList.toggle("open"); toggle.setAttribute("aria-expanded", String(open)); } }, h("span"));
  const brand = h("a", { class: "brand", href: "/", "aria-label": "Bum Bunny Coffee – ana sayfa" });
  brand.insertAdjacentHTML("afterbegin", LOGO); // sabit, güvenilir SVG
  brand.append(h("span",{"data-copy":"brand.name"},"Bum Bunny"));
  $("#site-header").replaceWith(h("header", { class: "site-header" }, h("div", { class: "wrap" }, brand, toggle, nav)));

  const footer = h("footer", { class: "site-footer" }, h("div", { class: "wrap" },
    h("div", {}, h("h3", {"data-copy":"footer.name"}, "Bum Bunny Coffee"), h("p", {"data-copy":"footer.about"}, "Balatçık, İzmir’de taş kemerleri ve sıcak atmosferiyle bir konsept kafe."),
      h("p", { class: "small", "data-copy":"footer.coffee" }, "Costa Coffee ile")),
    h("div", {}, h("h3", {"data-copy":"footer.visit"}, "Ziyaret"), h("p", { id: "footer-address" }, SITE.address), h("a", { id: "footer-map", "data-copy":"footer.map", href: SITE.mapsUrl, target: "_blank", rel: "noopener" }, "Yol tarifi")),
    h("div", {}, h("h3", {"data-copy":"footer.follow"}, "Takip edin"), h("a", { id: "footer-instagram", "data-copy":"footer.instagram", href: SITE.instagram, target: "_blank", rel: "noopener" }, "@bumbunnycoffee"),
      h("p", { class: "small" }, h("a", { href: "/organizasyon", "data-copy":"footer.event" }, "Organizasyon talebi")))));
  $("#site-footer").replaceWith(footer);
  return api("/settings").then(s => {
    const values=s.site_copy || {};
    $("#footer-address").textContent = s.address;
    $("#footer-map").href = directions(s.address);
    const ig = $("#footer-instagram");
    if (s.instagram) { ig.href = s.instagram; ig.textContent = "Instagram"; } else ig.remove();
    const openStatus = $("#home-hours-status");
    if (openStatus && s.hours) {
      const update = () => { const status=hoursStatus(s.hours); openStatus.textContent=status; openStatus.dataset.state=status.startsWith("Şu an açık")?"open":status.startsWith("Şu an kapalı")?"closed":"unknown"; openStatus.hidden = false; };
      update(); setInterval(update, 60000);
    }
    if (typeof s.whatsapp === "string" && /^\+[1-9][0-9]{7,14}$/.test(s.whatsapp)) {
      document.body.append(h("a", {class:"whatsapp-float", href:"https://wa.me/"+s.whatsapp.slice(1), target:"_blank", rel:"noopener noreferrer", "aria-label":"WhatsApp üzerinden iletişim"}, copyText(values,"shared.whatsapp","WhatsApp")));
      document.body.classList.add("has-whatsapp");
    }
    const images = s.site_images || {};
    for (const [slot, selector] of [["home","#home-cover"],["event","#event-cover"]]) {
      const img = $(selector), url = images[slot];
      if (img && isSiteUpload(url)) {
        const fallback = img.getAttribute("src");
        img.addEventListener("error", () => { img.src = fallback; }, {once:true});
        img.src = url;
        img.alt = slot === "home" ? "Bum Bunny Coffee" : "Bum Bunny organizasyon mekânı";
      }
    }
    if (isSiteUpload(images.logo)) {
      const logo = h("img", {class:"site-logo", alt:"", width:44, height:44});
      logo.addEventListener("error", () => { logo.remove(); if (!brand.querySelector("svg")) brand.insertAdjacentHTML("afterbegin", LOGO); }, {once:true});
      brand.querySelector("svg")?.remove(); brand.prepend(logo); logo.src=images.logo;
    }
    if (s.announcement) $(".site-header").after(h("div", {class:"demo-notice", role:"status"}, s.announcement));
    for (const el of $$("[data-site-address]")) el.textContent = s.address;
    for (const el of $$("[data-site-instagram]")) { if (s.instagram) el.href = s.instagram; else el.hidden = true; }
    // Apply only explicit text nodes; the server also renders public HTML for SEO.
    for (const el of $$("[data-copy]")) { const value=values[el.dataset.copy]; if(typeof value==="string"&&value.trim()) el.textContent=value; }
    for (const el of $$("[data-copy-placeholder]")) { const value=values[el.dataset.copyPlaceholder]; if(typeof value==="string"&&value.trim()) el.placeholder=value; }
    return values;
  }).catch(() => { const status=$("#home-hours-status"); if(status){status.textContent="Çalışma saatleri doğrulanamadı";status.dataset.state="unknown";status.hidden=false;} });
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
        h("span", { class: "price" }, p.variants.length > 1 || v.label !== "Regular" ? h("small", {}, ({"Regular":"Normal","Small":"Küçük","Medium":"Orta","Large":"Büyük"})[v.label] || v.label) : null, formatPrice(v.price))))));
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
