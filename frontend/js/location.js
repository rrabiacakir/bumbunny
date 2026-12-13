mountChrome("location");

(async () => {
  const details = $("#business-details");
  try {
    const s = await api("/settings");
    const copy=s.site_copy || {};
    const google = directions(s.address);
    const apple = "https://maps.apple.com/?daddr=" + encodeURIComponent("Bum Bunny Coffee, " + s.address);
    const external = (href, text) => h("a", {href, target:"_blank", rel:"noopener", class:"btn btn-ghost"}, text);
    const status = h("strong", {role:"status"});
    const update = () => { status.textContent = hoursStatus(s.hours); }; update(); setInterval(update, 60000);
    const labels = ["Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar"];
    details.replaceChildren(h("p", {}, s.address), status,
      h("ul", {class:"info-list"}, ["mon","tue","wed","thu","fri","sat","sun"].map((d,i)=>h("li", {}, h("strong", {},labels[i]), " · " + (s.hours[d] === "closed" ? "Kapalı" : s.hours[d] || "Doğrulanmadı")))),
      h("p", {class:"small"}, "Özel günlerde saatler değişebilir."),
      h("div", {class:"hero-actions"}, external(google,copyText(copy,"location.google","Google Maps yol tarifi")), external(apple,copyText(copy,"location.apple","Apple Maps yol tarifi")), s.phone ? h("a", {href:"tel:"+s.phone,class:"btn btn-dark"}, copyText(copy,"location.call","Ara")) : null, s.whatsapp ? external("https://wa.me/"+s.whatsapp.slice(1),copyText(copy,"location.whatsapp","WhatsApp")) : null, s.instagram ? external(s.instagram,copyText(copy,"location.instagram","Instagram")) : null));
    $(".map").src = "https://www.google.com/maps?q=" + encodeURIComponent("Bum Bunny Coffee, "+s.address) + "&output=embed";
  } catch(e) { details.replaceChildren(stateBox("İşletme bilgileri yüklenemedi. Lütfen tekrar deneyin.",{error:true})); }
})();
