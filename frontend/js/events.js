"use strict";
mountChrome("events");
(async function () {
  const form = $("#event-form"), fields = $("#event-fields"), result = $("#event-result"), availability = $("#event-availability");
  // The form remains disabled until the server confirms collection is enabled.
  let enabled = false;
  form.addEventListener("submit", async e => {
    e.preventDefault();
    if (!enabled || fields.disabled) return;
    const data = Object.fromEntries(new FormData(form));
    data.party_size = Number(data.party_size);
    const errors = {};
    if (data.contact_name.trim().length < 2) errors.contact_name = "Adınızı ve soyadınızı yazın.";
    if (data.purpose.trim().length < 2) errors.purpose = "Organizasyon amacını yazın.";
    if (!/^\S+@\S+\.\S{2,}$/.test(data.email)) errors.email = "Geçerli bir e-posta girin.";
    if (!/^\+?[0-9 ()-]{7,20}$/.test(data.phone) || data.phone.replace(/\D/g, "").length < 7) errors.phone = "Geçerli bir telefon girin.";
    const nowStr = istanbulNow();
    form.elements.event_date.min = nowStr;
    const selectedDate = new Date(data.event_date);
    if (
      !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(data.event_date) ||
      Number.isNaN(selectedDate.getTime()) ||
      data.event_date <= nowStr
    ) {
      errors.event_date = "İleri bir tarih ve saat seçin.";
    }
    if (!Number.isInteger(data.party_size) || data.party_size < 1 || data.party_size > 200) errors.party_size = "1–200 arasında bir kişi sayısı girin.";
    showErrors(errors);
    if (Object.keys(errors).length) return;
    fields.disabled = true; result.replaceChildren();
    try {
      await api("/events", {method:"POST", body:data});
      form.reset();
      result.replaceChildren(h("p", {class:"notice ok"}, "Talebiniz alındı. İşletmemiz sizinle iletişime geçecektir. Bu bir rezervasyon onayı değildir."));
    } catch (err) {
      fields.disabled = false; showErrors(err.details);
      result.replaceChildren(h("p", {class:"notice error"}, err.status === 429 ? "Çok fazla talep gönderildi. Daha sonra tekrar deneyin." : "Talep gönderilemedi. Bilgilerinizi kontrol edip tekrar deneyin."));
    } finally { fields.disabled = false; }
  });
  function showErrors(details = {}) {
    $$(".field", form).forEach(f => {
      const input = $("input,textarea", f), message = details[input.name];
      f.classList.toggle("invalid", !!message); $(".err", f).textContent = message || "";
      input.setAttribute("aria-invalid", String(!!message));
    });
    const first = $(".field.invalid input, .field.invalid textarea", form); if (first) first.focus();
  }
  function istanbulNow() {
    const parts = Object.fromEntries(new Intl.DateTimeFormat("en-GB", {timeZone:"Europe/Istanbul",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).formatToParts(new Date()).map(p => [p.type,p.value]));
    return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
  }
  form.elements.event_date.min = istanbulNow();
  if (document.body.dataset.preview === "true") { availability.textContent = "Yerel önizleme: form sadece gösterim içindir, bilgi girilemez ve gönderilemez."; return; }
  try {
    const policy = await api("/events/availability");
    if (policy.privacy_url) { const link = $("#event-privacy"); link.href = policy.privacy_url; link.hidden = false; }
    if (!policy.enabled) { availability.textContent = "Organizasyon talepleri şu anda kapalı. İşletmeye ulaşabilirsiniz."; return; }
    availability.textContent = policy.demo ? "Test modu: yalnızca hayali iletişim bilgileri kullanın." : "Talebinizi aşağıdaki formdan gönderebilirsiniz.";
    enabled = true; fields.disabled = false;
  } catch { availability.textContent = "Form durumu doğrulanamadı. Lütfen daha sonra tekrar deneyin."; }
})();
