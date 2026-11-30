mountChrome("location");

function hoursStatus(hours, now = new Date()) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-GB", {timeZone:"Europe/Istanbul", weekday:"short", hour:"2-digit", minute:"2-digit", hourCycle:"h23"}).formatToParts(now).map(p=>[p.type,p.value]));
  const days = ["mon","tue","wed","thu","fri","sat","sun"];
  const index = days.indexOf(parts.weekday.toLowerCase());
  const current = hours[days[index]], previous = hours[days[(index+6)%7]];
  const time = parts.hour + ":" + parts.minute;
  const pair = v => v && v !== "closed" ? v.split("-") : null;
  const today = pair(current), yesterday = pair(previous);
  if (yesterday && yesterday[0] > yesterday[1] && time < yesterday[1]) return "Şu an açık (normal çalışma saatleri)";
  if (today && time >= today[0] && (today[0] > today[1] || time < today[1])) return "Şu an açık (normal çalışma saatleri)";
  if (!current || !previous) return "Şu anki durum doğrulanamadı";
  return "Şu an kapalı (normal çalışma saatleri)";
}
(async () => {
  const details = $("#business-details");
  try {
    const s = await api("/settings");
    const google = directions(s.address);
    const apple = "https://maps.apple.com/?daddr=" + encodeURIComponent("Bum Bunny Coffee, " + s.address);
    const external = (href, text) => h("a", {href, target:"_blank", rel:"noopener", class:"btn btn-ghost"}, text);
    const status = h("strong", {role:"status"});
    const update = () => { status.textContent = hoursStatus(s.hours); }; update(); setInterval(update, 60000);
    const labels = ["Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar"];
    details.replaceChildren(h("p", {}, s.address), status,
      h("ul", {class:"info-list"}, ["mon","tue","wed","thu","fri","sat","sun"].map((d,i)=>h("li", {}, h("strong", {},labels[i]), " · " + (s.hours[d] === "closed" ? "Kapalı" : s.hours[d] || "Doğrulanmadı")))),
      h("p", {class:"small"}, "Özel günlerde saatler değişebilir."),
      h("div", {class:"hero-actions"}, external(google,"Google Maps yol tarifi"), external(apple,"Apple Maps yol tarifi"), s.phone ? h("a", {href:"tel:"+s.phone,class:"btn btn-dark"}, "Ara") : null, s.whatsapp ? external("https://wa.me/"+s.whatsapp.slice(1),"WhatsApp") : null, s.instagram ? external(s.instagram,"Instagram") : null));
    $(".map").src = "https://www.google.com/maps?q=" + encodeURIComponent("Bum Bunny Coffee, "+s.address) + "&output=embed";
  } catch(e) { details.replaceChildren(stateBox("İşletme bilgileri yüklenemedi. Lütfen tekrar deneyin.",{error:true})); }
})();
