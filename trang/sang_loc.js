"use strict";
// Phần Sàng lọc. Các hàm e, so, ngay, pt, S nằm trong app.js.
const mau = x => x > 0 ? "up" : x < 0 ? "down" : "";
const BUOC = ["Thanh khoản", "Định giá P/B", "Xu hướng"];
const XH = {up: ["Up", "tich_cuc"], up_yeu: ["Up yếu", "dieu_kien"], hoi: ["Đang hồi", "dieu_kien"], down: ["Down", "tranh"]};
const DUNG = {gia_cu: "Giá cũ, có thể đã ngừng giao dịch", it_giao_dich: "Giao dịch dưới 5 tỷ đồng/phiên", thieu_pb: "Chưa đủ lịch sử P/B", pb_am: "P/B âm, vốn chủ đã mất hết", dat: "Đắt: P/B trên 80% số ngày 5 năm",
  thieu_gia: "Chưa đủ lịch sử giá", up_yeu: "Giá tăng nhưng yếu hơn VN-Index", down: "Down: dưới đường tuần và yếu hơn VN-Index", cho_vung: "Chờ giá về gần EMA 34 D hoặc W", cho_dem: "Chờ đếm đủ 9 nhịp giảm", cho_gia: "Chờ giá vượt lại mốc ngắn hạn"};
const diemRs = x => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toLocaleString("vi-VN", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const so2 = x => x.toLocaleString("vi-VN", {minimumFractionDigits: 2, maximumFractionDigits: 2});
const dg = x => x == null ? "chưa đủ nến" : so(Math.round(x * 100) * 10);
const nhanXh = x => e("span", {class: "nhan " + (XH[x] ? XH[x][1] : "")}, XH[x] ? XH[x][0] : "Thiếu dữ liệu");
const KY = {M: "Tháng", W: "Tuần"};
function oPe(x) {
  const v = x.pe && x.pe.gia_tri > 0 ? x.pe.gia_tri : null, g = x.nganh, mot = y => y.toLocaleString("vi-VN", {minimumFractionDigits: 1, maximumFractionDigits: 1});
  const so_voi = (ten, moc, chu) => e("div", {class: "nho", title: chu}, ten + " ", moc == null ? e("span", {class: "mo"}, "chưa có") : [mot(moc) + " ", v != null && (Math.abs(v / moc - 1) < .005 ? "(ngang bằng)" : e("span", {class: v > moc ? "down" : "up"}, "(đang " + (v > moc ? "đắt" : "rẻ") + " hơn " + Math.round(Math.abs(v / moc - 1) * 100) + "%)"))]);
  return e("div", {class: "pe"}, e("div", {}, "P/E hiện tại ", v == null ? e("span", {class: "mo"}, "không có (lỗ hoặc thiếu số)") : e("b", {class: x.pe_giua == null ? "" : v > x.pe_giua ? "down" : "up"}, mot(v))),
    so_voi("Của mã, 5 năm", x.pe_giua), so_voi("Ngành", g && g.pe, g ? g.ten + ": mức giữa của " + g.so + " công ty có lãi, vốn hóa từ 500 tỷ đồng, ngày " + ngay(g.ngay) : null), g && e("div", {class: "nho mo"}, (g.ten === "Dịch vụ đầu tư" ? "Chứng khoán" : g.ten) + ", " + g.so + " công ty"));
}
function oPb(x) {
  const pv = x.pb && x.pb.phan_vi, m = x.pb_moc || {};
  if (!x.pb) return e("span", {class: "mo nho"}, "không có");
  const v = x.pb.gia_tri, so_voi = (ten, tb, them) => e("div", {class: "nho", title: them}, ten + " ", tb == null ? e("span", {class: "mo"}, "chưa có") : [so2(tb) + " ", e("span", {class: v > tb ? "down" : "up"}, "(" + (v > tb ? "đang cao hơn " : "đang thấp hơn ") + Math.round(Math.abs(v / tb - 1) * 100) + "%)")]);
  return [e("div", {}, "P/B hiện tại ", e("b", {class: m.tb == null ? "" : v > m.tb ? "down" : "up"}, so2(v))),
    so_voi("Trung bình 5 năm", m.tb), so_voi("Tại đáy lớn", m.day, m.cac_day && m.cac_day.length ? m.cac_day.map(([n, b]) => ngay(n) + ": " + so2(b)).join("\n") : null),
    m.cac_day && m.cac_day.length > 0 && e("div", {class: "nho mo"}, "trung bình " + m.cac_day.length + " đáy từ 2018"),
    e("div", {class: "nho mo"}, pv == null ? "Chưa đủ 2 năm P/B để xếp hạng" : pv < 50 ? "Xếp hạng: rẻ" : pv <= 80 ? "Xếp hạng: không rẻ" : "Xếp hạng: đắt"), oPe(x)];
}
function oXuHuong(x) {
  const g = x.gia, r = x.rs, n = (v, bat) => v > 0 !== bat && " (chưa đủ 3 để đổi trạng thái)";
  return [nhanXh(x.xu_huong),
    g.lech != null && e("div", {class: "nho " + mau(g.lech)}, "Giá " + (g.lech < 0 ? "thấp hơn" : "cao hơn") + " đường tuần " + pt(Math.abs(g.lech)).replace("+", ""), n(g.lech, g.bat)),
    r.diem != null && e("div", {class: "nho " + mau(r.diem)}, (r.diem < 0 ? "Yếu hơn" : "Mạnh hơn") + " VN-Index " + diemRs(Math.abs(r.diem)).replace("+", "") + " điểm %", n(r.diem, r.bat))];
}
function oDem(x) {
  if (!x.dem.M && !x.dem.W) return e("div", {class: "nho mo"}, "Đếm nhịp: chưa đủ nến");
  return ["M", "W"].filter(k => x.dem[k]).map(k => { const d = x.dem[k];
    return [e("div", {class: d.giam ? "down" : d.tang ? "up" : "mo"}, KY[k] + ": " + (d.giam ? "giảm nhịp " + d.giam + "/9" : d.tang ? "tăng nhịp " + d.tang + "/9" : "chưa vào nhịp")), d.xong && e("div", {class: "nho"}, e("b", {}, "Đã giảm đủ 9 nhịp"), " (" + ngay(d.xong) + ")")]; });
}
function oSc(x) {
  return ["M", "W"].filter(k => x.sc[k]).map(k => { const s = x.sc[k], m = s.muc, d = s.truoc == null ? 0 : m - s.truoc;
    return e("div", {class: "nho " + mau(d), title: "SC-Sub+Percent: 0 là thấp nhất, 100 là cao nhất trong vùng giá nhiều kỳ." + (s.du ? "" : " Mã này chưa đủ 243 nến nên số là ước tính.")}, "SC " + KY[k].toLowerCase() + ": " + Math.round(m) + "/100, vùng " + (m < 27 ? "thấp" : m < 67 ? "giữa" : "cao") + (d ? d > 0 ? ", đang tăng" : ", đang giảm" : "")); });
}
function oThoiDiem(x) {
  const m = x.moc.D, g = x.gia_dong / 1000, dong = (ten, qua, muc) => qua == null || muc == null ? e("div", {class: "mo"}, ten + ": chưa đủ dữ liệu")
    : e("div", {}, e("span", {class: qua ? "up" : "down"}, (qua ? "✓ Cao hơn " : "✗ Thấp hơn ") + ten + " " + pt(Math.abs(g / muc - 1) * 100).replace("+", "")), e("div", {class: "mo"}, "mốc " + dg(muc) + " đ"));
  return [dong("trung bình ngày", x.tren.ema34, x.ema.D), dong("mốc cân bằng tháng", x.tren.p, m && m.P)];
}
function mocGia(x) {
  const m = x.moc.D, q = x.moc_lon.W, n = x.moc_lon.M, g = x.gia_dong / 1000, L = x.ema_lon;
  const ds = [["R tháng", m && m.R], ["P tháng", m && m.P], ["S tháng", m && m.S], ["S quý", q && q.S], ["S năm", n && n.S], ["EMA 34 D", x.ema.D], ["EMA 34 W", x.ema.W], ["EMA 34 3M", L["34:3M"]], ["EMA 89 M", L["89:1M"]], ["EMA 13 6M", L["13:6M"]]].filter(y => y[1] > 0);
  const o = (t, y) => y.length > 0 && e("p", {}, e("b", {}, t), y.map(([a, b]) => a + " " + dg(b) + " (" + pt((b / g - 1) * 100) + ")").join(" · "));
  return e("details", {}, e("summary", {}, "Mốc giá"), o("Phía trên: ", ds.filter(y => y[1] > g).sort((a, b) => a[1] - b[1])), o("Phía dưới: ", ds.filter(y => y[1] <= g).sort((a, b) => b[1] - a[1])), e("p", {class: "mo"}, "Chỉ để lập kế hoạch giá và mức cắt lỗ; giá có thể xuyên qua các mốc này."));
}
const BI = {gan_duoi: ["Gần chấm dưới", "tich_cuc"], gan_tren: ["Gần chấm trên", "dieu_kien"], thung: ["Đang thủng chấm dưới", "canh_bao"], vuot: ["Đang vượt chấm trên", "tich_cuc"], xa_duoi: ["Xa chấm dưới", ""], xa_tren: ["Xa chấm trên", ""]}, BI_KY = {D: "Ngày (D)", W: "Tuần (W)", M: "Tháng (M)"};
function oBi(x) {
  const o = (t, y, m) => e("div", {}, e("span", {style: "color:var(--" + m + ")", "aria-hidden": "true"}, "● "), t + ": ", y ? [e("b", {}, dg(y.gia) + " đ"), " (" + pt(y.cach) + ")", y.muc_tieu && e("span", {class: "mo"}, " mục tiêu 13")] : e("span", {class: "mo"}, "hiện không có"));
  const dem = ([g, t], n) => !g && !t ? e("span", {class: "mo"}, "chưa có") : [g > 0 && e("span", {class: "down"}, "giảm " + g + "/" + n), g > 0 && t > 0 && ", ", t > 0 && e("span", {class: "up"}, "tăng " + t + "/" + n)];
  return e("div", {class: "bi"}, Object.entries(BI_KY).map(([k, t]) => { const b = x.bi[k];
    return e("div", {}, e("div", {class: "hang", style: "margin:0 0 2px;gap:6px"}, e("b", {}, t), b && b.canh.map(c => e("span", {class: "nhan " + BI[c][1]}, BI[c][0]))), b ? [e("div", {}, "Đếm 9: ", dem(b.dem9, 9), " · Đếm 13: ", dem([b.giam13, b.tang13], 13)), b.xong13 && e("div", {}, e("b", {}, "Đã " + (b.xong13[0] === "giam" ? "giảm" : "tăng") + " đủ 13 nhịp"), " (" + ngay(b.xong13[1]) + ")"), o("Chấm trên", b.tren, "giam"), o("Chấm dưới", b.duoi, "tang")] : e("span", {class: "mo"}, "chưa đủ nến")); }));
}
function tomBi(ds) {
  const d = ["gan_duoi", "gan_tren", "thung", "vuot"].map(c => [c, ds.map(x => [x, Object.keys(BI_KY).filter(k => x.bi[k] && x.bi[k].canh.includes(c))]).filter(y => y[1].length).sort((a, b) => b[1].length - a[1].length || a[0].ma.localeCompare(b[0].ma))]).filter(y => y[1].length);
  return e("div", {class: "the", style: "padding:12px 16px"}, e("b", {}, "Cảnh báo chấm bi"), d.length ? d.map(([c, y]) => e("div", {style: "margin-top:6px"}, e("span", {class: "nhan " + BI[c][1]}, BI[c][0]), " ", y.map(([x, k], i) => [i ? ", " : "", e("b", {}, x.ma), " " + k.join("+")]))) : e("div", {class: "mo"}, "Không có mã nào trong danh sách này gần hoặc đang xuyên qua chấm."));
}

// Nhận định: [hướng, tên báo cáo, ngày lập, ngày số liệu, tóm tắt, mức cắt lỗ] và [sắc, mã bản tin, câu tóm tắt]
const HUONG = {tich_cuc: "Tích cực", dieu_kien: "Có điều kiện", trung_lap: "Trung lập", tranh: "Thận trọng"};
const SAC = {tich_cuc: "Tích cực", canh_bao: "Cảnh báo", trung_tinh: "Trung tính", trai_chieu: "Trái chiều"};
const CA = {sang: "sáng", trua: "trưa", chieu: "chiều"};
const cachNgay = n => Math.round((Date.parse(S.d.den) - Date.parse(n)) / 864e5);
const btGan = y => y.nd ? y.nd.bt.filter(b => cachNgay(b[1].slice(0, 10)) <= 30) : [];
const duoiCl = (y, b) => b[5] && y.gia < b[5];
const coTot = y => !!y.nd && (y.nd.bc.some(b => b[0] === "tich_cuc") || btGan(y).some(b => b[0] === "tich_cuc"));
function nhanNd(y) {
  if (!y.nd) return null;
  const bc = y.nd.bc, bt = btGan(y), a = bc.filter(b => b[0] === "tich_cuc").length, t = bt.filter(b => b[0] === "tich_cuc").length, x = bc.filter(b => b[0] === "tranh").length + bt.filter(b => b[0] === "canh_bao" || b[0] === "trai_chieu").length;
  const n = (c, s) => e("span", {class: "nhan " + c}, s), ds = [a > 0 && n("tich_cuc", a + " báo cáo tích cực"), t > 0 && n("tich_cuc", t + " bản tin tích cực"), x > 0 && n("tranh", x + " ý kiến thận trọng"), bc.some(b => duoiCl(y, b)) && n("tranh", "Dưới mức cắt lỗ của báo cáo")].filter(Boolean);
  return ds.length > 0 && e("div", {class: "nhan-nd"}, ds);
}
function oNd(y) {
  if (!y.nd) return null;
  const bt = btGan(y), n = (c, s) => e("span", {class: "nhan " + c}, s);
  const ds = [...y.nd.bc.map(b => { const cu = b[3] || b[2], tuoi = cu ? cachNgay(cu) : 0; return e("div", {}, n(b[0], HUONG[b[0]]), " ", e("b", {}, b[1]), e("span", {class: "mo"}, " · " + (b[2] ? "lập " + ngay(b[2]) : "không ghi ngày") + (tuoi > 30 ? ", số liệu đã " + tuoi + " ngày" : "")), " · " + b[4], duoiCl(y, b) && [" ", n("tranh", "Giá dưới mức cắt lỗ " + so(b[5]) + " đ")], b[6] && e("div", {class: "mo"}, "Lưu ý: " + b[6])); }),
    ...bt.map(b => e("div", {}, n(b[0], SAC[b[0]]), " ", e("b", {}, "Bản tin " + CA[b[1].slice(11)] + " " + ngay(b[1].slice(0, 10))), " · " + b[2]))];
  return ds.length > 0 && e("details", {}, e("summary", {}, "Báo cáo và bản tin (" + ds.length + ")"), e("div", {class: "nd"}, ds));
}

const LOCSL = {qua: ["Qua 3 bước", x => x.sl.buoc === 3], b3: ["Dừng bước 3", x => x.sl.buoc === 2], b2: ["Dừng bước 2", x => x.sl.buoc === 1], b1: ["Dừng bước 1", x => x.sl.buoc === 0], het: ["Tất cả", () => true]};
function theSl(y) {
  const x = y.sl, tb = x.pb_moc && x.pb_moc.tb, o = (t, ...c) => e("div", {}, e("div", {class: "nho mo"}, t), ...c);
  return e("article", {class: "the"}, e("div", {class: "the-dau"}, oMa(y), e("div", {}, nhanXh(x.xu_huong), x.ly_do ? e("div", {class: "nho mo"}, "Dừng ở bước " + (x.buoc + 1) + ": " + DUNG[x.ly_do]) : e("div", {class: "nho up"}, "Qua 3 bước")),
      e("div", {class: "nho the-pb"}, x.pb && [e("div", {}, "P/B ", e("b", {class: tb == null ? "" : x.pb.gia_tri > tb ? "down" : "up"}, so2(x.pb.gia_tri))), tb != null && e("div", {class: "mo"}, "TB 5 năm " + so2(tb))])),
    nhanNd(y), oBi(x), oNd(y),
    e("details", {}, e("summary", {}, "Định giá, xu hướng, nhịp đếm"), e("div", {class: "luoi"}, o("Định giá", oPb(x)), o("Xu hướng", oXuHuong(x)), o("Nhịp đếm và SC (tham khảo)", oDem(x), oSc(x)), o("Thời điểm (tham khảo)", oThoiDiem(x)), o("Giao dịch", x.gtgd.toLocaleString("vi-VN", {maximumFractionDigits: 1}) + " tỷ đồng/phiên"))), mocGia(x));
}
function veSl() {
  const pv = y => y.sl.pb && y.sl.pb.phan_vi != null ? y.sl.pb.phan_vi : 101, t = S.tim, ds = S.d.ds.filter(y => y.sl && (t ? y.ma.startsWith(t) : LOCSL[S.locSl][1](y) && (!S.nd || coTot(y)) && (!S.toi || y.toi))).sort((a, b) => b.sl.buoc - a.sl.buoc || (pv(a) >= 50) - (pv(b) >= 50) || pv(a) - pv(b) || b.gtgd - a.gtgd);
  document.querySelectorAll("[data-loc]").forEach(n => n.setAttribute("aria-pressed", String(!t && n.dataset.loc === S.locSl)));
  $("bang").replaceChildren(...ds.length ? [tomBi(ds.map(y => y.sl)), ...ds.map(theSl)] : [e("p", {class: "mo"}, t ? "Không có mã nào bắt đầu bằng " + t + "." : "Không có mã nào ở nhóm này" + (S.nd ? " có nhận định tích cực." : "."))]);
}
const docSl = () => e("details", {}, e("summary", {}, "Cách đọc"),
  e("p", {}, "Máy lọc 3 bước: giao dịch từ 5 tỷ đồng/phiên; P/B không đắt hơn 80% số ngày trong 5 năm; xu hướng là Up hoặc Đang hồi. Mã qua 3 bước là danh sách để bạn đọc kỹ, không phải khuyến nghị mua."),
  e("p", {}, "Chấm trên là kháng cự, chấm dưới là hỗ trợ, tính từ Dual-Phase Reversal trên nến đã đóng. Gần là cách giá không quá 5%, xa là từ 20%. Nến đóng cửa xuyên qua thì chấm mất, khi đó ghi “hiện không có”."),
  e("p", {}, "Thử từ năm 2014: trong 60 phiên sau khi giá đến gần, chấm bị xuyên qua ở 52–62% số lần. Chấm bi, đếm 9, đếm 13, SC và thời điểm chỉ để tham khảo, không loại mã."),
  e("p", {}, "Nhận định lấy từ báo cáo sâu và bản tin trong 30 ngày gần nhất, chỉ để tham khảo, không làm mã qua hay dừng. Bản gốc báo cáo đọc trên máy tính. Nhận định chỉ mới khi bạn đẩy từ máy tính."),
  e("p", {}, "Chốt mã, ghi mua bán, thử quá khứ và đọc báo cáo làm trên máy tính. Giá và P/B của VNDirect, có thể lệch chút so với TradingView."));
