"use strict";
const $ = id => document.getElementById(id);
const S = {goi: null, d: null, loc: null, tim: "", man: null, locSl: null};
const CB = {manh: ["Gần cả EMA 34 D và W", "tot", 0, "DW"], gan_d: ["Gần EMA 34 D", "tot", 1, "D"], gan_w: ["Gần EMA 34 W", "tot", 1, "W"], hoi: ["Theo dõi hồi: gần EMA 34 M", "giua", 2, "M"]};
const XU = {up: ["Up", "tot"], down: ["Down", "xau"]};
const LOC = {cb: ["Cảnh báo", x => x.ema34.canh_bao], up: ["Up", x => x.ema34.xu_huong === "up"], down: ["Down", x => x.ema34.xu_huong === "down"], het: ["Tất cả", () => true]};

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
const nhan = x => e("span", {class: "nhan " + x[1]}, x[0]);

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
const muc = (x, vni) => vni ? x.toLocaleString("vi-VN", {maximumFractionDigits: 1}) : so(Math.round(x * 100) * 10);
function cach(x, f) {
  const c = x.ema34.cach[f], cb = CB[x.ema34.canh_bao], gan = cb && cb[3].includes(f);
  return e("td", {class: "n", "data-n": "EMA 34 " + f}, c == null ? e("span", {class: "mo nho"}, "chưa đủ nến") : [e(gan ? "b" : "span", {class: c < 0 ? "down" : gan ? "up" : ""}, pt(c)), e("div", {class: "nho mo"}, muc(x.ema34.ema[f]))]);
}
function thamKhao(x) {
  const K = x.khung, v = f => K[f].vam == null ? "chưa đủ nến" : K[f].vam > 0 ? "tăng" : "giảm", tg = f => K[f].tam_giac && "tam giác " + (K[f].tam_giac.loai === "mua" ? "mua" : "bán") + " " + f + " " + ngay(K[f].tam_giac.ngay);
  return ["VAM D " + v("D") + ", W " + v("W"), tg("W"), tg("D"), K.D.rsi != null && "RSI D " + Math.round(K.D.rsi), K.D.stoch != null && "Stoch D " + Math.round(K.D.stoch)].filter(Boolean).join(" · ");
}
function oMa(x) {
  return e("div", {}, e("a", {class: "ma", href: "https://www.tradingview.com/chart/?symbol=" + encodeURIComponent(x.ma), target: "_blank", rel: "noopener noreferrer", title: "Mở " + x.ma + " trên TradingView"}, x.ma), e("div", {class: "nho"}, so(x.gia) + " đ"), x.ngay < S.d.den && e("div", {class: "nho down"}, "giá cũ " + ngay(x.ngay)));
}
function dong(x) {
  const k = x.ema34, cb = CB[k.canh_bao];
  return e("tr", {},
    e("td", {class: "o-ma"}, oMa(x)),
    e("td", {class: "o-xu"}, nhan(XU[k.xu_huong] || ["Thiếu dữ liệu", ""]), k.tu && e("div", {class: "nho mo"}, "từ " + ngay(k.tu)), k.tam_tinh && e("div", {class: "nho down"}, k.xu_huong === "up" ? "tạm tính: đang thủng" : "tạm tính: đang vượt")),
    e("td", {class: cb ? "o-cb" : "trong-o"}, cb && [nhan(cb), e("div", {class: "nho mo"}, k.so_phien_vao === 1 ? "mới vào vùng " + ngay(k.vao) : "trong vùng từ " + ngay(k.vao))]),
    cach(x, "W"), cach(x, "D"), cach(x, "M"),
    e("td", {class: "nho o-tk"}, thamKhao(x)),
    e("td", {class: "n o-gd", "data-n": "Tỷ đồng/phiên"}, x.gtgd.toLocaleString("vi-VN", {maximumFractionDigits: 1}), x.gtgd < 1 && e("span", {class: "down"}, " rất ít")));
}
function veBang() {
  const t = S.tim, ds = S.d.ds.filter(x => t ? x.ma.startsWith(t) : LOC[S.loc][1](x)).sort((a, b) => !t && S.loc === "cb"
    ? (a.ema34.vao < b.ema34.vao ? 1 : a.ema34.vao > b.ema34.vao ? -1 : 0) || CB[a.ema34.canh_bao][2] - CB[b.ema34.canh_bao][2] || b.gtgd - a.gtgd : b.gtgd - a.gtgd);
  document.querySelectorAll("[data-loc]").forEach(n => n.setAttribute("aria-pressed", String(!t && n.dataset.loc === S.loc)));
  $("bang").replaceChildren(ds.length ? e("table", {},
    e("thead", {}, e("tr", {}, ["Mã", "Xu hướng W", "Cảnh báo"].map(x => e("th", {}, x)), ["W", "D", "M"].map(x => e("th", {class: "n"}, "EMA 34 " + x)), e("th", {}, "Tham khảo"), e("th", {class: "n"}, "Tỷ đồng/phiên"))),
    e("tbody", {}, ds.map(dong))) : e("p", {class: "mo", style: "padding:0 14px"}, t ? "Không có mã nào bắt đầu bằng " + t + "." : "Không có mã nào ở nhóm này."));
}
function ve() {
  const d = S.d, v = d.vnindex, cu = Math.floor((Date.now() - Date.parse(d.den + "T15:00:00+07:00")) / 864e5);
  if (!S.loc) S.loc = d.ds.some(LOC.cb[1]) ? "cb" : "het";
  const coSl = d.ds.some(x => x.sl), ds = coSl ? d.ds.filter(x => x.sl) : d.ds;
  if (!S.man) S.man = coSl ? "sl" : "ema";
  const sl = S.man === "sl", L = sl ? LOCSL : LOC, veDs = sl ? veSl : veBang;
  if (!S.locSl) S.locSl = ds.some(x => x.sl && x.sl.buoc === 3) ? "qua" : "het";
  hien(e("header", {class: "dau"}, logo(), e("div", {}, e("h1", {}, sl ? "Sàng lọc" : "Chỉ báo EMA 34"), e("p", {class: "mo nho", style: "margin:0"}, "Giá đóng cửa " + d.den.split("-").reverse().join("/") + ", tính lúc " + d.tao_luc.slice(11) + " " + d.tao_luc.slice(0, 10).split("-").reverse().join("/")))),
    coSl ? e("div", {class: "hang", role: "group", "aria-label": "Màn hình"}, [["sl", "Sàng lọc"], ["ema", "EMA 34"]].map(([k, t]) => e("button", {class: "man", "aria-pressed": String(S.man === k), onclick: () => { S.man = k; S.tim = ""; ve(); }}, t))) : e("p", {class: "bao"}, "Lần cập nhật này không tải được P/B nên chưa có phần Sàng lọc."),
    cu >= 4 && e("p", {class: "bao"}, "Dữ liệu đã " + cu + " ngày chưa mới. Nếu không phải kỳ nghỉ, việc cập nhật tự động đang lỗi."),
    e("p", {}, e("b", {}, "VN-Index "), v.gia.toLocaleString("vi-VN") + " ", nhan(XU[v.ema34.xu_huong] || ["Thiếu dữ liệu", ""]), e("span", {class: "nho mo"}, " " + ["W", "D", "M"].filter(f => v.ema34.cach[f] != null).map(f => f + " " + pt(v.ema34.cach[f])).join(" · "))),
    d.thieu.length > 0 && e("p", {class: "nho down"}, "Không có giá: " + d.thieu.join(", ")),
    e("div", {class: "hang"}, Object.entries(L).map(([k, [t, f]]) => e("button", {"data-loc": k, onclick: () => { S[sl ? "locSl" : "loc"] = k; S.tim = $("tim").value = ""; veDs(); }}, t + " " + (sl ? ds : d.ds).filter(f).length)),
      e("input", {id: "tim", placeholder: "Tìm mã", "aria-label": "Tìm mã", autocomplete: "off", autocapitalize: "characters", oninput: x => { S.tim = x.target.value.trim().toUpperCase(); veDs(); }})),
    e("div", {class: sl ? "" : "bang", id: "bang"}),
    sl ? docSl() : e("details", {}, e("summary", {}, "Cách đọc"),
      e("p", {}, "Giá đóng cửa tuần trên EMA 34 W là Up, thủng là Down. Up: cảnh báo khi giá cao hơn EMA 34 D hoặc W từ 0 đến 5%. Down: chỉ canh EMA 34 tháng, cũng từ 0 đến 5% phía trên. Thủng xuống dưới thì tắt cảnh báo."),
      e("p", {}, "“Theo dõi hồi” không phải tín hiệu mua: thử từ 2018, nhóm này kém VN-Index trung bình 0,30% sau 20 phiên. VAM, tam giác, RSI, Stochastic chỉ để tham khảo."),
      e("p", {}, "Tính theo nến đã đóng và giá đã điều chỉnh của VNDirect, có thể lệch chút so với TradingView. Đây là công cụ canh vùng giá, không phải khuyến nghị mua bán.")),
    e("p", {}, e("button", {onclick: async () => { await kho(s => s.delete("khoa")).catch(() => {}); S.d = null; S.loc = S.man = S.locSl = null; S.tim = ""; veKhoa(); }}, "Khóa lại và quên thiết bị này")));
  veDs();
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
