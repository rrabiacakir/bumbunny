mountChrome("home");

(async function () {
  const daily = $("#daily"), gallery = $("#gallery-preview"), campaign = $("#campaign");
  daily.replaceChildren(...skeletons(3));

  const load = async () => {
    try {
      const items = (await Queries.products("desserts", false)).filter((p) => p.is_available);
      daily.replaceChildren(...(items.length ? items.slice(0, 3).map((p) => productCard(p)) : [h("p", { class: "empty" }, "Tatlılar yakında burada listelenecek.")]));
    } catch (e) { daily.replaceChildren(stateBox(e.message, { error: true, retry: load })); }
  };
  load();

  Queries.gallery().then((imgs) => {
    gallery.replaceChildren(...imgs.slice(0, 3).map((g) =>
      h("a", { href: "/venue", class: "gal-link" }, h("img", { src: g.url, alt: g.caption || "Bum Bunny interior", loading: "lazy" }))));
    gallery.classList.add("preview");
  }).catch(() => gallery.replaceChildren(stateBox("Gallery is temporarily unavailable.", {error: true})));

  Queries.campaigns().then((list) => {
    campaign.replaceChildren(list.length
      ? h("div", {}, h("p", {}, list[0].description || ""), h("p", {}, h("strong", {}, list[0].title + " · " + formatPrice(list[0].max_price))), h("a", { href: "/menu", class: "btn btn-amber" }, "Menüyü görüntüle"))
      : h("p", {}, "No campaign right now — check back soon!"));
  }).catch(() => campaign.replaceChildren(h("p", {}, "Campaign information is temporarily unavailable.")));
})();
