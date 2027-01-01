"use strict";
const $ = id => document.getElementById(id);
const S = {goi: null, d: null, tim: "", locSl: null, toi: false, nd: false};

// Mọi nội dung đều đưa vào trang dưới dạng chữ, không bao giờ là HTML
function e(the, tt, ...con) {
  const n = document.createElement(the);
  for (const [k, v] of Object.entries(tt || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v === true ? "" : v);
  }
  n.append(...con.flat(Infinity).filter(c => c != null && c !== false && c !== ""));
  return n;
}
const hien = (...x) => $("noi").replaceChildren(...x.flat(Infinity).filter(Boolean));
const so = x => x.toLocaleString("vi-VN", {maximumFractionDigits: 0});
const ngay = s => { const [y, m, d] = s.split("-"); return d + "/" + m + (y === S.d.den.slice(0, 4) ? "" : "/" + y); };
const pt = x => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toLocaleString("vi-VN", {minimumFractionDigits: 1, maximumFractionDigits: 1}) + "%";
const logo = () => e("img", {src: "bieu-tuong.png", alt: "LMĐ"});

/* ---------- khóa ---------- */
// Trình duyệt giữ khóa ở dạng không đọc ra được, không giữ mật khẩu
function kho(viec) {
  return new Promise((ok, loi) => {
    const m = indexedDB.open("chi-bao:" + location.pathname, 1);
    m.onupgradeneeded = () => m.result.createObjectStore("k");
    m.onerror = () => loi(m.error);
    m.onsuccess = () => { const t = m.result.transaction("k", "readwrite"), r = viec(t.objectStore("k")); t.oncomplete = () => { m.result.close(); ok(r.result); }; t.onabort = t.onerror = () => loi(t.error); };
  });
}
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
async function taiVe(t) { const r = await fetch(t, {cache: "no-store"}); if (!r.ok) throw new Error("Không tải được dữ liệu (lỗi " + r.status + ")."); return r; }
async function taoKhoa(mk) {
  const muoi = (await (await taiVe("muoi.txt")).text()).trim();
  const goc = await crypto.subtle.importKey("raw", new TextEncoder().encode(mk.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({name: "PBKDF2", hash: "SHA-256", salt: Uint8Array.from(muoi.match(/../g), x => parseInt(x, 16)), iterations: 600000}, goc, {name: "AES-GCM", length: 256}, false, ["decrypt"]);
}
const giai = async k => JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name: "AES-GCM", iv: b64(S.goi.iv)}, k, b64(S.goi.du_lieu))));

function veKhoa(loi) {
  const o = e("input", {type: "password", id: "mk", autocomplete: "current-password", required: true});
  const nho = e("input", {type: "checkbox", id: "nho"}), n = e("button", {class: "chinh"}, "Mở");
  hien(e("form", {class: "khoa", onsubmit: async v => {
    v.preventDefault(); n.disabled = true; n.textContent = "Đang mở…";
    let k; try { k = await taoKhoa(o.value); } catch (x) { return veKhoa(x.message); }
    try { S.d = await giai(k); } catch { return veKhoa("Mật khẩu không đúng."); }
    if (nho.checked) await kho(s => s.put(k, "khoa")).catch(() => {});
    ve();
  }}, logo(), e("h1", {}, "Chỉ báo"), loi && e("p", {class: "down", role: "alert"}, loi), e("label", {for: "mk"}, "Mật khẩu"), o,
    e("label", {}, nho, " Nhớ trên thiết bị này"), e("p", {class: "mo nho"}, "Chỉ bật trên điện thoại hoặc máy của riêng bạn."), n));
  o.focus();
}

/* ---------- bảng ---------- */
function oMa(x) {
  return e("div", {}, e("a", {class: "ma", href: "https://www.tradingview.com/chart/?symbol=" + encodeURIComponent(x.ma), target: "_blank", rel: "noopener noreferrer", title: "Mở " + x.ma + " trên TradingView"}, x.ma), e("div", {class: "nho"}, so(x.gia) + " đ"), x.ngay < S.d.den && e("div", {class: "nho down"}, "giá cũ " + ngay(x.ngay)));
}
function ve() {
  const d = S.d, moi = d.ds.filter(x => x.sl), ds = moi.filter(x => !S.toi || x.toi), cu = Math.floor((Date.now() - Date.parse(d.den + "T15:00:00+07:00")) / 864e5);
  if (!S.locSl) S.locSl = ds.some(x => x.sl.buoc === 3) ? "qua" : "het";
  hien(e("header", {class: "dau"}, logo(), e("div", {}, e("h1", {}, "Sàng lọc"), e("p", {class: "mo nho", style: "margin:0"}, "Giá đóng cửa " + d.den.split("-").reverse().join("/") + ", tính lúc " + d.tao_luc.slice(11) + " " + d.tao_luc.slice(0, 10).split("-").reverse().join("/")))),
    cu >= 4 && e("p", {class: "bao"}, "Dữ liệu đã " + cu + " ngày chưa mới. Nếu không phải kỳ nghỉ, việc cập nhật tự động đang lỗi."),
    d.thieu.length > 0 && e("p", {class: "nho down"}, "Không có giá: " + d.thieu.join(", ")),
    moi.some(x => !x.toi) && e("div", {class: "hang", role: "group", "aria-label": "Danh sách mã"}, [[false, "Mọi mã"], [true, "Mã của tôi"]].map(([k, t]) => e("button", {"aria-pressed": String(S.toi === k), onclick: () => { S.toi = k; S.tim = ""; ve(); }}, t + " " + (k ? moi.filter(x => x.toi) : moi).length))),
    e("div", {class: "hang"}, Object.entries(LOCSL).map(([k, [t, f]]) => e("button", {"data-loc": k, onclick: () => { S.locSl = k; S.tim = $("tim").value = ""; veSl(); }}, t + " " + ds.filter(f).length)),
      ds.some(x => x.nd) && e("button", {"aria-pressed": String(S.nd), onclick: () => { S.nd = !S.nd; ve(); }}, "Có nhận định tích cực"),
      e("input", {id: "tim", placeholder: "Tìm mã", "aria-label": "Tìm mã", autocomplete: "off", autocapitalize: "characters", oninput: x => { S.tim = x.target.value.trim().toUpperCase(); veSl(); }})),
    e("div", {id: "bang"}), docSl(),
    e("p", {}, e("button", {onclick: async () => { await kho(s => s.delete("khoa")).catch(() => {}); S.d = S.locSl = null; S.tim = ""; S.toi = S.nd = false; veKhoa(); }}, "Khóa lại và quên thiết bị này")));
  veSl();
}
(async () => {
  try {
    if (!window.isSecureContext || !crypto.subtle) throw new Error("Trình duyệt này không mở khóa được. Hãy mở bằng địa chỉ https.");
    S.goi = await (await taiVe("du_lieu.json")).json();
    const k = await kho(s => s.get("khoa")).catch(() => null);
    if (k) try { S.d = await giai(k); } catch { await kho(s => s.delete("khoa")).catch(() => {}); return veKhoa("Mật khẩu đã đổi, hãy nhập lại."); }
    S.d ? ve() : veKhoa();
  } catch (x) { hien(e("p", {class: "bao"}, x.message), e("button", {onclick: () => location.reload()}, "Thử lại")); }
})();
