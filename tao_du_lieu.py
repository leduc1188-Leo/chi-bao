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
import time
import urllib.error
from pathlib import Path

import chi_bao as C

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
    ds = [kq[m] for m in ma if m in kq]
    json.dump({"den": cuoi, "tao_luc": nay.strftime("%Y-%m-%d %H:%M"), "vnindex": kq[C.CHI_SO], "ds": ds,
               "thieu": [m for m in ma if m not in kq]}, sys.stdout, ensure_ascii=False)
    print(f"Xong: {len(ds)}/{len(ma)} mã, giá đến {cuoi}", file=sys.stderr)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as e:      # không để lộ mã trong vết lỗi
        dung(f"lỗi {type(e).__name__}")
