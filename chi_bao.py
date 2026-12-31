"""Chỉ báo kỹ thuật tính lại trên máy theo mã Pine trong layout TradingView "Claude".

Luật chính (EMA 34 của Deviation Channels, tính trên nến Heikin Ashi ĐÃ ĐÓNG):
  1. Giá đóng cửa tuần nằm trên EMA 34 W là Up, thủng là Down.
  2. Up: cảnh báo khi giá cao hơn EMA 34 D hoặc EMA 34 W từ 0 đến 5%.
     Down: cảnh báo khi giá cao hơn EMA 34 M từ 0 đến 5%.
     Thủng xuống dưới đường nào thì tắt cảnh báo của đường đó. Mã Up mà giá đang thủng EMA 34 W thì tắt hết.
VAM, tam giác, RSI và Stochastic chỉ để đọc thêm, không tạo hay tắt cảnh báo.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import urllib.request

API = "https://api-finfo.vndirect.com.vn/v4/"
CHI_SO = "VNINDEX"
KHUNG = ("D", "W", "M", "3M", "6M")
DU_NEN = 58             # đủ cho VAM và các chỉ báo tham khảo
VUNG = 5                # cảnh báo khi giá cao hơn EMA 34 từ 0 đến 5%
VAM = ((5, 1.05, 1.15, 1), (8, 1.1, 1.2, 1), (13, 1.15, 1.25, 2), (21, 1.2, 1.3, 2), (34, 1.25, 1.35, 3))


# ---------- tải giá dài ----------

def _tai(duong):
    ra, trang = [], 1
    while trang <= 60:
        yc = urllib.request.Request(f"{API}{duong}&size=1000&page={trang}",
                                    headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        with urllib.request.urlopen(yc, timeout=30) as r:
            d = json.loads(r.read())["data"]
        ra += d
        if len(d) < 1000:
            return ra
        trang += 1
    raise ValueError("quá nhiều trang")


def _lay(ma, tu, den):
    """Giá đã điều chỉnh của các mã: {mã: {ngày: [ngày, mở, cao, thấp, đóng, khối lượng, đóng gốc]}}."""
    ix = ma == [CHI_SO]
    cot = ("open", "high", "low", "close") if ix else ("adOpen", "adHigh", "adLow", "adClose")
    truong = "code,date,nmVolume,close," + ",".join(c for c in cot if c != "close")
    ra = {}
    for x in _tai(f"{'vnmarket' if ix else 'stock'}_prices?sort=date:asc&q=code:{','.join(ma)}~date:gte:{tu}~date:lte:{den}&fields={truong}"):
        g = [x.get(c) for c in cot]
        if all(g) and x.get("close"):
            ra.setdefault(x["code"], {})[x["date"]] = [x["date"], *g, x.get("nmVolume") or 0, x["close"]]
    return ra


def _ghi(tep, d):
    tam = tep.with_suffix(".tmp")
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tam, tep)


def _doc(tep):
    try:
        d = json.loads(tep.read_text(encoding="utf-8"))
        return d if d["dong"] and all(len(x) == 7 for x in d["dong"]) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def cap_nhat(thu_muc, ma, nay):
    """Nối thêm phiên mới. Giá điều chỉnh của phiên cũ đã đổi (sau cổ tức, chia tách) thì tải lại toàn bộ mã đó."""
    den = nay.date() if nay.time() >= dt.time(15, 15) else nay.date() - dt.timedelta(days=1)
    den = den.isoformat()
    thu_muc.mkdir(parents=True, exist_ok=True)
    cu = {m: _doc(thu_muc / f"{m}.json") for m in sorted(set(ma) | {CHI_SO})}
    lo, ca = {}, [m for m, d in cu.items() if not d]
    for m, d in cu.items():
        if d and d["dong"][-1][0] < den:
            lo.setdefault((d["dong"][-1][0], m == CHI_SO), []).append(m)
    viec = [(ds[i:i + 10], tu) for (tu, _), ds in lo.items() for i in range(0, len(ds), 10)]

    def luu(m, dong):
        _ghi(thu_muc / f"{m}.json", {"ma": m, "tai_luc": nay.strftime("%Y-%m-%d %H:%M:%S"), "dong": dong})
    with cf.ThreadPoolExecutor(4) as nhom:
        for (ds, tu), moi in zip(viec, nhom.map(lambda v: _lay(v[0], v[1], den), viec)):
            for m in ds:
                x, cuoi = moi.get(m, {}), cu[m]["dong"][-1]
                if tu not in x or any(abs(a / b - 1) > 1e-4 for a, b in zip(x[tu][1:5], cuoi[1:5])):
                    ca.append(m)
                elif len(x) > 1:
                    luu(m, cu[m]["dong"] + [x[n] for n in sorted(x) if n > tu])
        thieu = []
        for m, moi in zip(ca, nhom.map(lambda m: _lay([m], "2000-01-01", den), ca)):
            if moi.get(m):
                luu(m, [moi[m][n] for n in sorted(moi[m])])
            else:
                thieu.append(m)
    return thieu


# ---------- hàm giống Pine ----------

def _tron(x, n, a):
    """Trung bình lũy thừa của Pine: chưa đủ n giá trị thì trống, khởi đầu bằng trung bình cộng."""
    ra, dau, v = [None] * len(x), [], None
    for i, z in enumerate(x):
        if z is None:
            continue
        if v is None:
            dau.append(z)
            if len(dau) == n:
                v = sum(dau) / n
        else:
            v += a * (z - v)
        ra[i] = v
    return ra


def ema(x, n):
    return _tron(x, n, 2 / (n + 1))


def rma(x, n):
    return _tron(x, n, 1 / n)


def rsi(c, n):
    u = rma([None] + [max(b - a, 0) for a, b in zip(c, c[1:])], n)
    d = rma([None] + [max(a - b, 0) for a, b in zip(c, c[1:])], n)
    return [None if a is None else 100.0 if b == 0 else 100 - 100 / (1 + a / b) for a, b in zip(u, d)]


def ky(ngay, khung):
    """Khóa của nến chứa ngày này."""
    d = dt.date.fromisoformat(ngay)
    return {"D": ngay, "W": (d - dt.timedelta(d.weekday())).isoformat(), "M": ngay[:7],
            "3M": f"{d.year}-{(d.month - 1) // 3}", "6M": f"{d.year}-{(d.month - 1) // 6}"}[khung]


def gop(dong, khung):
    ra, khoa = [], None
    for r in dong:
        k = r[0] if khung == "D" else ky(r[0], khung)
        if k != khoa:
            khoa = k
            ra.append([r[0], *r[1:5]])
        else:
            b = ra[-1]
            b[0], b[2], b[3], b[4] = r[0], max(b[2], r[2]), min(b[3], r[3]), r[4]
    return ra       # ngày ghi ở mỗi nến là phiên cuối của nến


def heikin(nen):
    o, h, l, c = [], [], [], []
    for _, mo, cao, thap, dong in nen:
        tb = (mo + cao + thap + dong) / 4
        dau = (o[-1] + c[-1]) / 2 if o else (mo + dong) / 2
        o.append(dau)
        c.append(tb)
        h.append(max(cao, dau, tb))
        l.append(min(thap, dau, tb))
    return o, h, l, c


def bien_do(h, l, c):
    return [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]


def dang_tang(x, i):
    """1 tăng, -1 giảm so với cả 3 nến trước, 0 đi ngang, None chưa đủ dữ liệu."""
    if i < 3 or x[i - 3] is None:
        return None
    return 1 if x[i] > max(x[i - 3:i]) else -1 if x[i] < min(x[i - 3:i]) else 0


def kenh(h, l, c, tr):
    """Deviation Channels bộ 55: đường giữa, nửa dải, RSI làm mượt và các tam giác (chỉ số nến, loại)."""
    giua, atr, r = ema(c, 55), rma(tr, 100), rsi(c, 21)
    n = len(c)
    rs = [sum(r[i - 4:i + 1]) / 5 if i >= 4 and r[i - 4] is not None else None for i in range(n)]
    du = [None not in (giua[i], atr[i], rs[i]) for i in range(n)]
    duoi = [giua[i] - 1.5 * atr[i] if du[i] and rs[i] < 50 else None for i in range(n)]
    tren = [giua[i] + 1.5 * atr[i] if du[i] and rs[i] >= 50 else None for i in range(n)]
    tam_giac, cuoi = [], {"mua": None, "ban": None}
    for i in range(1, n):
        mua = duoi[i] is not None and duoi[i - 1] is not None and any(x[i] > duoi[i] and x[i - 1] <= duoi[i - 1] for x in (l, c))
        ban = tren[i] is not None and tren[i - 1] is not None and any(x[i] < tren[i] and x[i - 1] >= tren[i - 1] for x in (h, c))
        for ten, co in (("mua", mua), ("ban", ban)):
            if co:
                if cuoi[ten] is None or i - 1 - cuoi[ten] >= 5:
                    tam_giac.append((i, ten))
                cuoi[ten] = i
    return giua, atr, tam_giac


def vam(gia, tr):
    """Điểm VAM (-1..1, dương là tăng) và kênh của bộ giữa."""
    n, diem, giua = len(gia), [0] * len(gia), None
    for dai, hs, bang, mem in VAM:
        r = ema([x * hs for x in ema(tr, dai) if x is not None], mem)
        r = [None] * (n - len(r)) + r
        tam, t = [], gia[0]
        for x, q in zip(gia, r):
            if q is not None:
                if x - t > q:
                    t = x - q
                elif x - t < -q:
                    t = x + q
            tam.append(t)
        tren = ema([None if q is None else a + q * bang for a, q in zip(tam, r)], mem)
        duoi = ema([None if q is None else a - q * bang for a, q in zip(tam, r)], mem)
        phia = 1
        for i in range(n):
            if i and tren[i - 1] is not None:
                if gia[i] > tren[i] and gia[i - 1] <= tren[i - 1]:
                    phia = 1
                elif gia[i] < duoi[i] and gia[i - 1] >= duoi[i - 1]:
                    phia = -1
            diem[i] += phia / 5
        if dai == 13:
            giua = duoi, tren
    return diem, giua


def stoch_tb(h, l, c, i):
    """Stochastic Candles: trung bình 27 Stochastic chu kỳ 9, 18, ... 243."""
    if i + 1 < 243:
        return None
    ra, cao, thap = 0, h[i], l[i]
    for k in range(243):
        cao, thap = max(cao, h[i - k]), min(thap, l[i - k])
        if (k + 1) % 9 == 0:
            ra += 100 * (c[i] - thap) / (cao - thap) if cao > thap else 50
    return ra / 27


# ---------- kết quả ----------

def dien_bien(dong, phien_ke):
    """Trạng thái EMA 34 cuối từng phiên, mỗi phiên chỉ dùng các nến đã đóng đến phiên đó."""
    n, duong = len(dong), {}
    for k in ("D", "W", "M"):
        nen = gop(dong, k)
        tb, j, ra = ema(heikin(nen)[3], 34), -1, []
        for i, r in enumerate(dong):
            ke = dong[i + 1][0] if i + 1 < n else phien_ke
            if ky(r[0], k) != ky(ke, k):
                j += 1
            ra.append((tb[j], nen[j][4], nen[j][0]) if j >= 0 and tb[j] is not None else None)
        duong[k] = ra
    ket = []
    for i, r in enumerate(dong):
        e = {k: duong[k][i] for k in duong}
        cach = {k: (r[4] / v[0] - 1) * 100 if v else None for k, v in e.items()}
        gan = {k: v is not None and 0 <= v <= VUNG for k, v in cach.items()}
        xu = None if not e["W"] else "up" if e["W"][1] > e["W"][0] else "down"
        cb = None
        if xu == "up" and cach["W"] >= 0:
            cb = "manh" if gan["D"] and gan["W"] else "gan_d" if gan["D"] else "gan_w" if gan["W"] else None
        elif xu == "down" and gan["M"]:
            cb = "hoi"
        ket.append({"ngay": r[0], "xu_huong": xu, "canh_bao": cb, "cach": cach, "ema": {k: v and v[0] for k, v in e.items()}})
    return ket


def tom_ema34(dong, phien_ke):
    """Trạng thái hiện tại, kèm ngày bắt đầu xu hướng và ngày giá vào vùng cảnh báo."""
    kb = dien_bien(dong, phien_ke)
    x, i, j = kb[-1], len(kb) - 1, len(kb) - 1
    while i and kb[i - 1]["xu_huong"] == x["xu_huong"]:
        i -= 1
    # vùng của Up và vùng của Down là hai đợt khác nhau
    while j and kb[j - 1]["canh_bao"] and kb[j - 1]["xu_huong"] == x["xu_huong"]:
        j -= 1
    w = x["cach"]["W"]
    return dict(x, tu=kb[i]["ngay"] if x["xu_huong"] else None, vao=kb[j]["ngay"] if x["canh_bao"] else None,
                so_phien_vao=len(kb) - j if x["canh_bao"] else None,
                tam_tinh=(x["xu_huong"] == "up" and w < 0) or (x["xu_huong"] == "down" and w > 0))


def tinh_khung(dong, khung, phien_ke):
    """Các chỉ báo tham khảo ở một khung. phien_ke: phiên giao dịch kế tiếp của thị trường, để biết nến cuối đã đóng chưa."""
    nen = gop(dong, khung)
    dong_roi = ky(nen[-1][0], khung) != ky(phien_ke, khung)
    i = len(nen) - (1 if dong_roi else 2)
    if i < 0:
        return {"so_nen": 0}
    o, h, l, c = heikin(nen)
    ra = {"so_nen": i + 1, "ngay": nen[i][0]}
    if khung in ("3M", "6M"):       # không đủ nến cho EMA 55: chỉ xem EMA 13 của bộ ngắn
        ra["ema13"] = dang_tang(ema(c, 13), i)
        return ra
    if i + 1 < DU_NEN:
        return ra
    tr = bien_do(h, l, c)
    giua, atr, tam_giac = kenh(h, l, c, tr)
    diem, (duoi, tren) = vam(c, tr)
    r = rsi(c, 21)[i]
    tg = next((t for t in reversed(tam_giac) if t[0] <= i), None)
    nua = atr[i] and 1.5 * atr[i]
    ra.update(huong=dang_tang(giua, i), vam=round(diem[i], 1), ema55=giua[i], kenh55=[giua[i] - nua, giua[i] + nua] if nua else None, kenh_vam=[duoi[i], tren[i]],
              tam_giac={"loai": tg[1], "ngay": nen[tg[0]][0], "cach": i - tg[0]} if tg and i - tg[0] <= 10 else None,
              rsi=r, stoch=stoch_tb(h, l, c, i))
    return ra


class ChiBao:
    def __init__(self, thu_muc):
        self.thu_muc, self._nho = thu_muc, {}

    def den(self):
        d = _doc(self.thu_muc / f"{CHI_SO}.json")
        return d and d["dong"][-1][0]

    def ds_ma(self):
        return sorted(t.stem for t in self.thu_muc.glob("*.json"))

    def lay(self, ma, phien_ke):
        tep = self.thu_muc / f"{ma}.json"
        try:
            khoa = (tep.stat().st_mtime_ns, phien_ke)
        except OSError:
            return None
        if self._nho.get(ma, (None,))[0] != khoa:
            d, kq = _doc(tep), None
            if d:
                x = d["dong"]
                khung = {k: tinh_khung(x, k, phien_ke) for k in KHUNG}
                gan = x[-20:]
                kq = {"ma": ma, "ngay": x[-1][0], "gia": round(x[-1][6] * (1 if ma == CHI_SO else 1000), 2),
                      "gtgd": None if ma == CHI_SO else round(sum(r[5] * r[6] for r in gan) / len(gan) / 1e6, 2),
                      "khung": khung, "ema34": tom_ema34(x, phien_ke)}
            self._nho[ma] = (khoa, kq)
        return self._nho[ma][1]
