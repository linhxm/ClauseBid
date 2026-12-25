"""In kết quả toàn luồng trên dữ liệu mẫu để đọc bằng mắt."""
import glob
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from clausebid.tender.fit import load_profile
from clausebid.tender.pipeline import Service

ROOT = Path(__file__).resolve().parents[1]
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")        # cửa sổ lệnh Windows mặc định không in được tiếng Việt
s = Service(tempfile.mkdtemp())
pr = load_profile(ROOT / "data/profiles/sample-company.json")
first = None
for f in sorted(glob.glob(str(ROOT / "data/samples/*.pdf"))):
    r = s.review(f, pr)
    first = first or r
    g, n = r["goi"], r["nang_luc"]
    print(f"\n## {r['tep']} | {g['loai']} | {g['gia']} | {g['phat_hanh']} -> {g['dong_thau']} | hạn làm rõ {r['han'].get('han_lam_ro')} | {r['giay']}s", *r["canh_bao"])
    for c in r["phat_hien"]:
        print("  ", c["verdict"], c["claim_id"], "|", c["condition"][:170])
    print("   NĂNG LỰC", n["quyet_dinh"], f"{n['dat']}/{n['tong']}", [(x["can"], x["co"], x["status"]) for x in n["dong"] if x["status"] != "DAT"])
print()
for f in sorted(glob.glob(str(ROOT / "data/bids/*.pdf"))):
    h = s.check_bid(first["id"], [f])["hsdt"]
    t = h["tai_lieu"][0]
    print(t["tep"], h["ket_luan"], [(i["id"], i["detail"][:120]) for i in t["muc"] if i["status"] == "LOI"], "xem:", [i["id"] for i in t["muc"] if i["status"] == "CAN_XEM"])
