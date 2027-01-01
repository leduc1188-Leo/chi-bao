"""Sàng lọc từng bước theo luật đã chốt ngày 01/01/2027. Mọi số chỉ dùng nến ĐÃ ĐÓNG và giá đóng cửa.

  1. Thanh khoản: trung bình 20 phiên từ 5 tỷ đồng/phiên.
  2. Định giá: P/B đứng ở đâu trong 5 năm của chính mã đó. Dưới 50% đạt, 50-80% đạt nhưng xếp sau, trên 80% loại.
  3. Xu hướng, gồm hai phần có vùng đệm 3% để bớt đổi qua lại:
       Giá: đóng cửa tuần so với EMA 34 W.  RS: hơn kém VN-Index, trung bình 60 và 125 phiên.
       Giá bật + RS bật = Up; Giá bật + RS tắt = Up yếu (dừng); Giá tắt + RS bật = Đang hồi; cùng tắt = Down.
  4. Chỉ báo theo nhánh. Up: giá cao hơn EMA 34 D hoặc W từ 0 đến 5%.
     Down: Dual-Phase Reversal đếm đủ 9 nhịp giảm ở khung M hoặc W trong 65 phiên gần nhất. Đang hồi: qua thẳng bước 5.
  5. Thời điểm: giá trên EMA 34 D và trên mốc P tháng.
Qua cả 5 bước nghĩa là đáng để người dùng đọc kỹ, không phải tín hiệu mua.
"""
import bisect
import concurrent.futures as cf
import datetime as dt
import json
import statistics

import chi_bao as cb

THANH_KHOAN = 5         # tỷ đồng/phiên
DEM = .03               # vùng đệm của Giá và RS
VUNG = 5
HAN_DEM_9 = 65          # số phiên một lần đếm đủ 9 còn hiệu lực
BI_GAN, BI_XA = 5, 20        # chấm bi: cách giá dưới 5% là gần, từ 20% là xa
DU_PB, NAM_NAM = 500, 1250
PB, PE = "51012", "51006"
VON = "51003"


# ---------- tải P/B, P/E ----------

def doc_dinh_gia(tep):
    try:
        d = json.loads(tep.read_text(encoding="utf-8"))
        return d if all(len(x) == 2 for k in ("pb", "pe") for x in d[k]) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def cap_nhat(thu_muc, ma, nay):
    """Nối thêm P/B, P/E. Tải lại 100 ngày cuối vì nguồn có thể sửa số sau khi có báo cáo quý."""
    thu_muc.mkdir(parents=True, exist_ok=True)
    den = (nay.date() if nay.time() >= dt.time(15, 15) else nay.date() - dt.timedelta(days=1)).isoformat()
    cu, lo, viec = {m: doc_dinh_gia(thu_muc / f"{m}.json") for m in sorted(set(ma) - {cb.CHI_SO})}, {}, []
    for m, d in cu.items():
        cuoi = d and d["pb"] and d["pb"][-1][0]
        if cuoi:
            lo.setdefault((dt.date.fromisoformat(cuoi) - dt.timedelta(days=100)).isoformat(), []).append(m)
        else:
            viec.append(([m], "2017-01-01"))
    viec += [(ds[i:i + 10], tu) for tu, ds in lo.items() for i in range(0, len(ds), 10)]

    def lay(v):
        return cb._tai(f"ratios?sort=code:asc~reportDate:asc~itemCode:asc&q=code:{','.join(v[0])}~itemCode:{PB},{PE}~reportDate:gte:{v[1]}~reportDate:lte:{den}")
    thieu = []
    with cf.ThreadPoolExecutor(6) as nhom:
        for (ds, tu), dong in zip(viec, nhom.map(lay, viec)):
            moi = {}
            for r in dong:
                if r.get("value") is not None and r.get("reportDate"):
                    moi.setdefault(r["code"], {"pb": {}, "pe": {}})["pb" if str(r["itemCode"]) == PB else "pe"][r["reportDate"][:10]] = r["value"]
            for m in ds:
                if not moi.get(m, {}).get("pb"):
                    if not cu[m]:
                        thieu.append(m)
                    continue
                g = {k: {**{n: v for n, v in (cu[m] or {k: []})[k] if n < tu}, **moi[m][k]} for k in ("pb", "pe")}
                cb._ghi(thu_muc / f"{m}.json", {"ma": m, "nguon": "VNDirect", "tai_luc": nay.strftime("%Y-%m-%d %H:%M:%S"),
                                               **{k: [[n, x[n]] for n in sorted(x)] for k, x in g.items()}})
    return thieu


def doc_nganh(tep):
    try:
        d = json.loads(tep.read_text(encoding="utf-8"))
        return d if dt.date.fromisoformat(d["ngay"]) and isinstance(d["ma"], dict) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def cap_nhat_nganh(tep, thu_muc, ma):
    """P/E giữa của từng ngành ở ngày P/E mới nhất: công ty có lãi, vốn hóa từ 500 tỷ đồng, ngành nhỏ nhất còn ít nhất 5 công ty."""
    ngay = sorted({d["pe"][-1][0] for m in ma if (d := doc_dinh_gia(thu_muc / f"{m}.json")) and d["pe"]})
    for n in ngay[:-4:-1]:
        cu = doc_nganh(tep)
        if cu and cu.get("ngay") == n:
            return
        pe, von = ({r["code"]: r["value"] for r in cb._tai(f"ratios?sort=code&q=itemCode:{k}~reportDate:{n}") if r.get("value")} for k in (PE, VON))
        gia = {m: v for m, v in pe.items() if v > 0 and von.get(m, 0) >= 5e11}
        if len(gia) < 200:      # nguồn chưa đăng đủ cho ngày này
            continue
        ra = {}
        for x in sorted(cb._tai("industry_classification?sort=industryCode&q=industryLevel:2,3,4"), key=lambda x: -int(x["industryLevel"])):
            ds = [m for m in (x.get("codeList") or "").split(",") if m]
            co = sorted(gia[m] for m in set(ds) if m in gia)
            if len(co) >= 5:
                for m in ds:
                    ra.setdefault(m, {"ten": x["vietnameseName"], "pe": statistics.median(co), "so": len(co)})
        if ra:
            cb._ghi(tep, {"ngay": n, "nguon": "VNDirect", "ma": ra})
        return


# ---------- từng thành phần ----------

def phan_vi(ds, ngay):
    """(giá trị, % số ngày trong 5 năm có giá trị thấp hơn, ngày). Chỉ nhìn đến ngày này."""
    j = bisect.bisect_right(ds, [ngay, float("inf")])
    if not j or (dt.date.fromisoformat(ngay) - dt.date.fromisoformat(ds[j - 1][0])).days > 10:
        return None
    n, v = ds[j - 1]
    cua = [x for _, x in ds[max(0, j - NAM_NAM):j] if x > 0]
    return {"gia_tri": v, "ngay": n, "phan_vi": 100 * sum(x < v for x in cua) / len(cua) if v > 0 and j >= DU_PB and cua else None}


def nho(ds):
    """Bật khi vượt +3%, tắt khi xuống dưới -3%, ở giữa thì giữ trạng thái cũ."""
    ra, s = [], None
    for z in ds:
        if z is not None:
            s = True if z > DEM else False if z < -DEM else z > 0 if s is None else s
        ra.append(s)
    return ra


def day_lon(p):
    """Các đáy lớn: sau đáy, giá tăng từ 60% trong ít nhất 120 phiên trước khi giảm lại 25%. Chỉ biết chắc khi nhìn lại."""
    moc, tang, hi, lo = [], None, 0, 0
    for i, z in enumerate(p):
        if z > p[hi]:
            hi = i
        if z < p[lo]:
            lo = i
        if tang is not True and z >= p[lo] / .75:
            moc.append((lo, True))
            tang, hi = True, i
        elif tang is not False and z <= p[hi] * .75:
            moc.append((hi, False))
            tang, lo = False, i
    moc.append((hi if tang else lo, not tang))
    return [a for (a, day), (b, _) in zip(moc, moc[1:]) if day and p[b] / p[a] >= 1.6 and b - a >= 120]


def moc_pb(ds, dong):
    """P/B trung bình 5 năm và P/B trung bình tại các đáy lớn đã qua."""
    ngay = dong[-1][0]
    gan = [v for n, v in ds if n <= ngay][-NAM_NAM:]
    gan = [v for v in gan if v > 0] if len(gan) >= DU_PB else []
    day = [(dong[i][0], phan_vi(ds, dong[i][0])) for i in day_lon([r[4] for r in dong])]
    day = [[n, x["gia_tri"]] for n, x in day if x and x["gia_tri"] > 0]
    return {"tb": sum(gan) / len(gan) if gan else None, "day": sum(v for _, v in day) / len(day) if day else None, "cac_day": day}


def moc_pe(ds, ngay):
    """P/E giữa 5 năm của chính mã. Dùng mức giữa vì năm lãi gần 0 làm trung bình cộng vọt lên vô nghĩa."""
    gan = [v for n, v in ds if n <= ngay][-NAM_NAM:]
    gan = [v for v in gan if v > 0] if len(gan) >= DU_PB else []
    return statistics.median(gan) if len(gan) >= DU_PB else None


def dem_9(c):
    """Dual-Phase Reversal: số nhịp giảm, tăng liên tiếp (đóng cửa so với 4 nến trước) cuối mỗi nến."""
    ra, g, t = [], 0, 0
    for i in range(len(c)):
        if i < 5 or c[i] == c[i - 4]:
            g = t = 0
        elif c[i] < c[i - 4]:
            g, t = (int(c[i - 1] > c[i - 5]) if g in (0, 9) else g + 1), 0
        else:
            g, t = 0, (int(c[i - 1] < c[i - 5]) if t in (0, 9) else t + 1)
        ra.append((g, t))
    return ra


def muc_sc(h, l, c, i):
    """SC-Sub+Percent: trung bình 27 Stochastic chu kỳ 9..243. Trả (mức, đủ 243 nến chưa)."""
    if i < 59:
        return None
    ra, cao, thap = 0, h[i], l[i]
    for k in range(243):
        if i >= k:
            cao, thap = max(cao, h[i - k]), min(thap, l[i - k])
        if (k + 1) % 9 == 0:
            ra += 100 * (c[i] - thap) / (cao - thap) if cao > thap else 50
    return {"muc": ra / 27, "du": i >= 242}


def cham_bi(h, l, c, dem):
    """Các hàng chấm của Dual-Phase Reversal sau mỗi nến: (hỗ trợ, kháng cự, mục tiêu dưới, mục tiêu trên, nhịp giảm 0-13, nhịp tăng 0-13); 0 là không có.
    Hỗ trợ, kháng cự đặt khi đếm đủ 9 nhịp; mục tiêu đặt khi đếm đủ 13. Nến đóng cửa xuyên qua thì chấm mất."""
    ra, ho_tro, can = [], 0.0, 0.0
    # Hai chiều đếm 13 như nhau: d = 1 là chuỗi giảm, d = -1 là chuỗi tăng (đổi dấu giá)
    bat, so, mau8 = {1: False, -1: False}, {1: 0, -1: 0}, {1: 0.0, -1: 0.0}
    xa, goc, xa_nen, goc_nen = {1: 0.0, -1: 0.0}, {1: 0.0, -1: 0.0}, {1: 0.0, -1: 0.0}, {1: 0.0, -1: 0.0}
    dich, chan = {1: 0.0, -1: 0.0}, {1: 0.0, -1: 0.0}
    for i, x in enumerate(c):
        g, t = dem[i]
        can = max(h[i - 8:i + 1]) if g == 9 else 0.0 if x > can else can
        ho_tro = min(l[i - 8:i + 1]) if t == 9 else 0.0 if x < ho_tro else ho_tro
        for d, n9, n9_kia, pha, cao, thap in ((1, g, t, x > can, h[i], l[i]), (-1, t, g, x < ho_tro, l[i], h[i])):
            cu, lui2 = so[d], i >= 2 and (x <= l[i - 2] if d == 1 else x >= h[i - 2])
            bat[d] = True if n9 == 9 and cu == 0 else False if n9_kia == 9 or cu == 13 or pha else bat[d]
            so[d] = (int(lui2) if n9 == 9 else cu + int(lui2)) if bat[d] else 0
            if so[d] == 13 and lui2 and thap * d >= mau8[d] * d:
                so[d] = 12
            if so[d] == 8 and cu != 8:
                mau8[d] = x
            if so[d] == 1:
                goc[d], xa[d] = cao, thap
            if bat[d]:
                if cao * d >= goc[d] * d:
                    goc[d], goc_nen[d] = cao, thap
                if thap * d <= xa[d] * d:
                    xa[d], xa_nen[d] = thap, cao
            if so[d] == 13:
                dich[d] = 2 * goc[d] - goc_nen[d]
            elif x * d > dich[d] * d or chan[d] == 0 and so[-d] == 13:
                dich[d] = 0.0
            if so[d] == 13:
                chan[d] = 2 * xa[d] - xa_nen[d]
            elif x * d < chan[d] * d or dich[d] == 0 and so[-d] == 13:
                chan[d] = 0.0
        ra.append((ho_tro, can, dich[-1], dich[1], so[1], so[-1]))
    return ra


def xet_bi(muc, gia):
    """Chấm gần nhất phía trên, phía dưới giá và các cảnh báo: gần, xa, đang xuyên qua (nến chưa đóng hoặc giá thật lệch nến)."""
    ho_tro, can, duoi, tren = muc[:4]
    o = lambda g, dich: {"gia": g, "cach": (g / gia - 1) * 100, "muc_tieu": dich}
    len_, xuong = [o(g, d) for g, d in ((can, False), (tren, True)) if g], [o(g, d) for g, d in ((ho_tro, False), (duoi, True)) if g]
    ra = {"tren": min((y for y in len_ if y["cach"] >= 0), key=lambda y: y["cach"], default=None),
          "duoi": max((y for y in xuong if y["cach"] <= 0), key=lambda y: y["cach"], default=None), "canh": [], "giam13": muc[4], "tang13": muc[5]}
    for ten in ("duoi", "tren"):
        if ra[ten]:
            k = abs(ra[ten]["cach"])
            if k <= BI_GAN or k >= BI_XA:
                ra["canh"].append(("gan_" if k <= BI_GAN else "xa_") + ten)
    if any(y["cach"] > 0 for y in xuong):
        ra["canh"].append("thung")
    if any(y["cach"] < 0 for y in len_):
        ra["canh"].append("vuot")
    return ra


def moc_rps(o, h, l, c):
    """Mốc R, P, S kiểu DeMark từ giá mở, cao, thấp, đóng của kỳ trước."""
    x = h + 2 * l + c if c < o else 2 * h + l + c if c > o else h + l + 2 * c
    return {"R": x / 2 - l, "P": x / 4, "S": x / 2 - h}


def cua_ky(khung, ngay):
    """Kỳ dùng để tính mốc: biểu đồ ngày theo tháng, tuần theo quý, tháng theo năm."""
    return ngay[:7] if khung == "D" else cb.ky(cb.ky(ngay, "W"), "3M") if khung == "W" else ngay[:4]


class Chuoi:
    """Tính sẵn các chuỗi của một mã. tai(i, phiên kế tiếp) chỉ dùng dữ liệu có đến phiên i."""

    def __init__(self, dong, vni, dinh_gia):
        self.dong, self.ngay, self.dg = dong, [r[0] for r in dong], dinh_gia
        self.nen = {k: cb.gop(dong, k) for k in ("D", "W", "M")}
        self.ha = {k: cb.heikin(n) for k, n in self.nen.items()}
        self.het = {k: [b[0] for b in n] for k, n in self.nen.items()}
        self.e34 = {k: cb.ema(self.ha[k][3], 34) for k in self.nen}
        self.lech = [None if e is None else n[4] / e - 1 for n, e in zip(self.nen["W"], self.e34["W"])]
        self.gia_bat = nho(self.lech)
        vn, vg = [r[0] for r in vni], [r[4] for r in vni]
        v = [vg[j - 1] if (j := bisect.bisect_right(vn, n)) and vn[j - 1] == n else None for n in self.ngay]
        p = [r[4] for r in dong]
        self.rs = [sum(p[i] / p[i - k] - v[i] / v[i - k] for k in (60, 125)) / 2
                   if i >= 125 and v[i] and v[i - 60] and v[i - 125] else None for i in range(len(p))]
        self.rs_bat = nho(self.rs)
        self.dem = {k: dem_9(self.ha[k][3]) for k in self.nen}
        self.bi = {k: cham_bi(*self.ha[k][1:], self.dem[k]) for k in self.nen}

    def cuoi(self, k, i, ke):
        """Chỉ số nến khung k đã đóng gần nhất tính đến hết phiên i."""
        j = bisect.bisect_right(self.het[k], self.ngay[i]) - 1
        if j + 1 < len(self.nen[k]) and cb.ky(self.nen[k][j + 1][0], k) == cb.ky(self.ngay[i], k):
            return j        # nến chứa phiên i còn chạy tiếp
        return j if cb.ky(self.ngay[i], k) != cb.ky(ke, k) else j - 1

    def moc(self, k, i, ke):
        """Mốc R, P, S áp dụng cho phiên kế tiếp, lấy từ kỳ liền trước đã xong."""
        j, ky_ke, x, ky = self.cuoi(k, i, ke), cua_ky(k, ke), None, None
        o, h, l, c = self.ha[k]
        while j >= 0:
            q = cua_ky(k, self.nen[k][j][0])
            if q != ky_ke:
                if ky and q != ky:
                    break
                ky = q
                x = [o[j], h[j], l[j], c[j]] if x is None else [o[j], max(h[j], x[1]), min(l[j], x[2]), x[3]]
            j -= 1
        return x and moc_rps(*x)

    def dem_xong(self, k, i, ke):
        """Ngày của lần đếm đủ 9 nhịp giảm gần nhất còn hiệu lực."""
        for j in range(self.cuoi(k, i, ke), -1, -1):
            cach = i - (bisect.bisect_right(self.ngay, self.het[k][j]) - 1)
            if cach > HAN_DEM_9:
                return None
            if self.dem[k][j][0] == 9:
                return self.het[k][j]

    def xong_13(self, k, i, ke):
        """Lần đếm đủ 13 gần nhất trong HAN_DEM_9 phiên: [chiều, ngày]."""
        for j in range(self.cuoi(k, i, ke), -1, -1):
            if i - (bisect.bisect_right(self.ngay, self.het[k][j]) - 1) > HAN_DEM_9:
                return None
            for n, ten in ((4, "giam"), (5, "tang")):
                if self.bi[k][j][n] == 13:
                    return [ten, self.het[k][j]]

    def tai(self, i, ke):
        r, n = self.dong[i], self.ngay[i]
        gan = self.dong[max(0, i - 19):i + 1]
        gtgd = sum(a[5] * a[6] for a in gan) / len(gan) / 1e6
        j = {k: self.cuoi(k, i, ke) for k in self.nen}
        e = {k: self.e34[k][j[k]] if j[k] >= 0 else None for k in self.nen}
        cach = {k: None if v is None else (r[4] / v - 1) * 100 for k, v in e.items()}
        pb = phan_vi(self.dg["pb"], n) if self.dg else None
        w = j["W"]
        gia_bat = self.gia_bat[w] if w >= 0 else None
        rs_bat = self.rs_bat[i] if self.rs[i] is not None else None
        xu = None if gia_bat is None or rs_bat is None else ("up" if rs_bat else "up_yeu") if gia_bat else "hoi" if rs_bat else "down"
        dem = {k: {"giam": self.dem[k][j[k]][0], "tang": self.dem[k][j[k]][1], "xong": self.dem_xong(k, i, ke)}
               for k in ("M", "W", "D") if j[k] >= 5}
        mo = self.moc("D", i, ke)
        tren = {"ema34": None if cach["D"] is None else cach["D"] > 0, "p": None if not mo else r[4] > mo["P"]}
        ra = {"ngay": n, "gtgd": gtgd, "pb": pb, "xu_huong": xu, "cach": cach, "ema": e, "dem": dem, "moc": {"D": mo}, "tren": tren,
              "gia": {"bat": gia_bat, "lech": None if w < 0 or self.lech[w] is None else self.lech[w] * 100},
              "rs": {"bat": rs_bat, "diem": None if self.rs[i] is None else self.rs[i] * 100}}
        ra["buoc"], ra["ly_do"] = ket_luan(ra)
        ra["phu"] = phu(ra)
        ra["bi"] = {k: {**xet_bi(self.bi[k][j[k]], r[4]), "dem9": self.dem[k][j[k]], "xong13": self.xong_13(k, i, ke)} if j[k] >= 12 else None for k in ("D", "W", "M")}
        return ra

    def them(self, i, ke):
        """Phần chỉ để đọc: P/E, SC, mốc quý, mốc năm và các EMA lớn."""
        x, moc = self.dong[:i + 1], {k: self.moc(k, i, ke) for k in ("W", "M")}
        sc = {}
        for k in ("W", "M"):
            j = self.cuoi(k, i, ke)
            sc[k] = muc_sc(*self.ha[k][1:], j)
            if sc[k]:
                truoc = muc_sc(*self.ha[k][1:], j - 1)
                sc[k]["truoc"] = truoc and truoc["muc"]
        lon = {}
        for dai, k in ((34, "3M"), (89, "M"), (13, "6M")):
            n = self.nen["M"] if k == "M" else cb.gop(x, k)
            j = self.cuoi("M", i, ke) if k == "M" else len(n) - (1 if cb.ky(x[-1][0], k) != cb.ky(ke, k) else 2)
            lon[f"{dai}:{'1M' if k == 'M' else k}"] = cb.ema(cb.heikin(n)[3], dai)[j] if j >= 0 else None
        return {"pb_moc": moc_pb(self.dg["pb"], x) if self.dg else None, "pe": phan_vi(self.dg["pe"], self.ngay[i]) if self.dg else None, "pe_giua": moc_pe(self.dg["pe"], self.ngay[i]) if self.dg else None, "sc": sc, "moc_lon": moc, "ema_lon": lon}


def ket_luan(x):
    """(số bước đã qua, mã lý do dừng ở bước kế tiếp). Qua cả 3 thì lý do là None."""
    if x["gtgd"] < THANH_KHOAN:
        return 0, "it_giao_dich"
    pv = x["pb"] and x["pb"]["phan_vi"]
    if x["pb"] and x["pb"]["gia_tri"] <= 0:
        return 1, "pb_am"
    if pv is None:
        return 1, "thieu_pb"
    if pv > 80:
        return 1, "dat"
    xu, c = x["xu_huong"], x["cach"]
    if xu is None:
        return 2, "thieu_gia"
    if xu in ("up_yeu", "down"):
        return 2, xu
    return 3, None


def phu(x):
    """Hai khâu tham khảo, không loại mã: giá gần vùng mua hay đủ 9 nhịp giảm; giá trên hai mốc ngắn hạn."""
    xu, c = x["xu_huong"], x["cach"]
    return {"chi_bao": any(c[k] is not None and 0 <= c[k] <= VUNG for k in ("D", "W")) if xu == "up" else
            any(x["dem"].get(k, {}).get("xong") for k in ("M", "W")) if xu == "down" else None,
            "thoi_diem": bool(x["tren"]["ema34"] and x["tren"]["p"])}


class SangLoc:
    def __init__(self, ohlc, dinh_gia):
        self.ohlc, self.dinh_gia, self.nganh, self._nho, self._ng = ohlc, dinh_gia, dinh_gia.parent / "nganh.json", {}, (None, None)
        self._cu, self._cu_khoa = {}, None

    def lui(self, ds_ma, ngay, phien_ke):
        """Sàng lọc như đang đứng ở cuối ngày này: mọi phép tính chỉ đọc dữ liệu đến ngày đó."""
        v = cb._doc(self.ohlc / f"{cb.CHI_SO}.json")
        khoa = v and v["dong"][-1]
        if self._cu_khoa != khoa:
            self._cu, self._cu_khoa = {}, khoa
        ra = []
        for ma in ds_ma:
            if ma not in self._cu:
                d = cb._doc(self.ohlc / f"{ma}.json")
                self._cu[ma] = d and Chuoi(d["dong"], v["dong"], doc_dinh_gia(self.dinh_gia / f"{ma}.json"))
            c = self._cu[ma]
            i = bisect.bisect_right(c.ngay, ngay) - 1 if c else -1
            if i < 0:
                continue        # chưa niêm yết
            kq = {"ma": ma, "gia_dong": round(c.dong[i][6] * 1000), **c.tai(i, phien_ke), **c.them(i, phien_ke), "nganh": None}
            if kq["ngay"] < ngay:
                kq["buoc"], kq["ly_do"] = 0, "gia_cu"
            ra.append(kq)
        return ra

    def lay(self, ma, phien_ke, den):
        """Trạng thái hiện tại của một mã, hoặc None nếu chưa có giá."""
        def moc(tep):
            try:
                return tep.stat().st_mtime_ns
            except OSError:
                return None
        gia, dg, ix = (self.ohlc / f"{ma}.json"), (self.dinh_gia / f"{ma}.json"), (self.ohlc / f"{cb.CHI_SO}.json")
        khoa = (moc(gia), moc(dg), moc(ix), phien_ke)
        if khoa[0] is None or khoa[2] is None:
            return None
        if self._nho.get(ma, (None,))[0] != khoa:
            d, v, kq = cb._doc(gia), cb._doc(ix), None
            if d and v:
                c = Chuoi(d["dong"], v["dong"], doc_dinh_gia(dg))
                i = len(d["dong"]) - 1
                kq = {"ma": ma, "gia_dong": round(d["dong"][-1][6] * 1000), **c.tai(i, phien_ke), **c.them(i, phien_ke)}
                if kq["ngay"] < den:       # mã ngừng giao dịch: giá cũ không dùng để sàng lọc
                    kq["buoc"], kq["ly_do"] = 0, "gia_cu"
            self._nho[ma] = (khoa, kq)
        kq, moi = self._nho[ma][1], moc(self.nganh)
        if self._ng[0] != moi:
            self._ng = (moi, doc_nganh(self.nganh))
        g = self._ng[1]
        if not kq or not g:
            return kq
        cach = (dt.date.fromisoformat(kq["ngay"]) - dt.date.fromisoformat(g["ngay"])).days
        return {**kq, "nganh": {**g["ma"][ma], "ngay": g["ngay"]} if 0 <= cach <= 10 and ma in g["ma"] else None}
