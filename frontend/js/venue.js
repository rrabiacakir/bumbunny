mountChrome("venue");

// ---------------------------------------------------------------- galeri + lightbox
(function () {
  const grid = $("#gallery"), box = $("#lightbox");
  const img = $("img", box), cap = $("p", box);
  $(".close", box).addEventListener("click", () => box.close());
  box.addEventListener("click", (e) => { if (e.target === box) box.close(); });
  grid.replaceChildren(...skeletons(3));
  Queries.gallery().then((items) => {
    if (!items.length) { grid.replaceChildren(h("p", { class: "empty" }, "Photos coming soon.")); return; }
    grid.replaceChildren(...items.map((g) => h("button", { type: "button", "aria-label": "Open photo: " + (g.caption || "venue"),
      onclick: () => { img.src = g.url; img.alt = g.caption || "Bum Bunny interior"; cap.textContent = g.caption || ""; box.showModal(); } },
      h("img", { src: g.url, alt: g.caption || "Bum Bunny interior", loading: "lazy" }))));
  }).catch((e) => grid.replaceChildren(stateBox(e.message, { error: true })));
})();

