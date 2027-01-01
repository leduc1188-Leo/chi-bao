"""Tải giá, tính chỉ báo và in kết quả JSON ra stdout cho khoa.mjs mã hóa.

Danh sách mã lấy từ biến môi trường DANH_SACH. Nhật ký GitHub của kho công khai ai cũng đọc được,
nên không bao giờ in mã cổ phiếu hay kết quả ra stderr.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
from pathlib import Path

import chi_bao as C
import sang_loc as SL

VN = dt.timezone(dt.timedelta(hours=7))
GOC = Path(__file__).resolve().parent


def dung(loi):
    print("DỪNG:", loi, file=sys.stderr)
    sys.exit(1)


def danh_sach(chu):
    chu = " ".join(d.split("#")[0] for d in chu.upper().splitlines())
    return list(dict.fromkeys(re.findall(r"(?<![A-Z0-9])[A-Z][A-Z0-9]{2}(?![A-Z0-9])", chu)))


def phien_sau(ngay):
    nghi = {d.split("#")[0].strip() for d in (GOC / "ngay_nghi.txt").read_text(encoding="utf-8-sig").splitlines()}
    d = dt.date.fromisoformat(ngay) + dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in nghi:
        d += dt.timedelta(days=1)
    return d.isoformat()


def tai(ma, den):
    for lan in range(3):
        try:
            d = C._lay([ma], "2000-01-01", den).get(ma) or {}
            return [d[n] for n in sorted(d)]
        except (OSError, ValueError, KeyError, TypeError) as e:
            loi = f"HTTP {e.code}" if isinstance(e, urllib.error.HTTPError) else type(e).__name__
            time.sleep(2 * lan + 1)
    return loi


def tinh(ma, dong, ke):
    k, gan = {f: C.tinh_khung(dong, f, ke) for f in ("D", "W", "M")}, dong[-20:]
    return {"ma": ma, "ngay": dong[-1][0], "gia": round(dong[-1][6] * (1 if ma == C.CHI_SO else 1000), 2),
            "gtgd": None if ma == C.CHI_SO else round(sum(r[5] * r[6] for r in gan) / len(gan) / 1e6, 2),
            "ema34": C.tom_ema34(dong, ke),
            "khung": {f: {x: v.get(x) for x in ("vam", "rsi", "stoch", "tam_giac")} for f, v in k.items()}}


def gon(x):
    """Bớt số lẻ cho tệp nhẹ."""
    if isinstance(x, float):
        return round(x, 4)
    return {k: gon(v) for k, v in x.items()} if isinstance(x, dict) else [gon(v) for v in x] if isinstance(x, (list, tuple)) else x


def sang_loc(gia, ma, ke, cuoi, nay):
    """Kết quả sàng lọc từng mã; lỗi tải P/B thì trả rỗng để phần EMA 34 vẫn được đăng."""
    with tempfile.TemporaryDirectory() as t:
        o, p = Path(t) / "ohlc", Path(t) / "dinh_gia"
        o.mkdir()
        for m, d in gia.items():
            if d:
                C._ghi(o / f"{m}.json", {"ma": m, "dong": d})
        for lan in range(3):
            try:
                SL.cap_nhat(p, ma, nay)
                break
            except (OSError, ValueError, KeyError, TypeError) as e:
                print("P/B lỗi", type(e).__name__, file=sys.stderr)
                time.sleep(3 * lan + 2)
        else:
            return {}
        try:
            SL.cap_nhat_nganh(p.parent / "nganh.json", p, ma)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("P/E ngành lỗi", type(e).__name__, file=sys.stderr)
        s = SL.SangLoc(o, p)
        return {m: gon(x) for m in ma if (x := s.lay(m, ke, cuoi))}


def main():
    ma, nay = danh_sach(os.environ.get("DANH_SACH", "")), dt.datetime.now(VN)
    if not ma:
        dung("chưa có danh sách mã (secret DANH_SACH)")
    den = (nay.date() if nay.time() >= dt.time(15, 15) else nay.date() - dt.timedelta(days=1)).isoformat()
    with cf.ThreadPoolExecutor(6) as nhom:
        gia = dict(zip([C.CHI_SO, *ma], nhom.map(lambda m: tai(m, den), [C.CHI_SO, *ma])))
    hong = [v for v in gia.values() if isinstance(v, str)]
    # Thiếu giá thì giữ nguyên trang cũ, không đăng bảng khuyết
    if hong or not gia[C.CHI_SO]:
        dung(f"không tải được giá của {len(hong) or 1} mã ({', '.join(sorted(set(hong))) or 'không có dữ liệu chỉ số'})")
    cuoi = gia[C.CHI_SO][-1][0]
    ke = phien_sau(cuoi)
    kq = {m: tinh(m, d, ke) for m, d in gia.items() if d}
    sl = sang_loc(gia, ma, ke, cuoi, nay)
    ds = [{**kq[m], "sl": sl.get(m)} for m in ma if m in kq]
    json.dump({"den": cuoi, "tao_luc": nay.strftime("%Y-%m-%d %H:%M"), "vnindex": kq[C.CHI_SO], "ds": ds,
               "thieu": [m for m in ma if m not in kq]}, sys.stdout, ensure_ascii=False)
    print(f"Xong: {len(ds)}/{len(ma)} mã, sàng lọc {len(sl)}, giá đến {cuoi}", file=sys.stderr)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as e:      # không để lộ mã trong vết lỗi
        dung(f"lỗi {type(e).__name__}")
