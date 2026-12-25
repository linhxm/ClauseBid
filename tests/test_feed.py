"""Tự lấy gói mời thầu và văn bản mới từ nguồn công khai. Mọi trang ở đây là trang giả lập, không gọi mạng thật."""
import datetime as dt
import io
import json

import docx
import httpx
import pytest

from clausebid.tender import feed
from clausebid.tender.laws import LawTable

TABLE = LawTable.load()
SOON = (dt.date.today() + dt.timedelta(days=9)).strftime("%d/%m/%Y")
TODAY = dt.date.today().isoformat()
NEWS = "https://baodauthau.vn"


def page(title, *paras, day=TODAY):
    return (f'<html><meta property="article:published_time" content="{day}"><h1 class="t">{title}</h1><div class="article__sapo cms">{paras[0]}</div>'
            f'<div class="article__body cms">{"".join(f"<p>{x}</p>" for x in paras[1:])}<div class="article__tag">x</div></div></html>')


POSTS = {
    "/ban-qlda-a-thong-bao-moi-thau-post1001.html": page("Ban QLDA xã A thông báo mời thầu", "Thông tin gói thầu", "Tên gói thầu: Thi công nâng cấp đường liên xã A", "Chủ đầu tư: Ban Quản lý dự án xã A, tỉnh Đắk Lắk",
                                                         "Giá gói thầu: 12.500.000.000 đồng", f"Thời điểm đóng thầu: 9 giờ 00 ngày {SOON}"),
    "/moi-thau-thiet-bi-post1002.html": page("Mời thầu mua thiết bị y tế", "Bài không đủ khuôn câu", "Bệnh viện B dự kiến mua một số thiết bị trong thời gian tới."),
}
RSS = "<rss>" + "".join(f"<item><title><![CDATA[{t}]]></title><link>{NEWS}{u}</link></item>" for u, t in
                        [("/ban-qlda-a-thong-bao-moi-thau-post1001.html", "Ban QLDA xã A thông báo mời thầu"), ("/moi-thau-thiet-bi-post1002.html", "Mời thầu mua thiết bị y tế"),
                         ("/cong-ty-c-trung-thau-post1003.html", "Công ty C trúng thầu gói mời thầu tháng trước")]) + "</rss>"


def card(slug, title, day="10/12/2026", start="01/02/2027"):
    return f'<a href="/van-ban/{slug}.htm" title="{title}" class="sapo">{title}</a><p>Ban hành: {day}</p><p>Hiệu lực: {start}</p>'


GAZETTE = (card("thong-tu-so-999-2026-tt-btc-1", "Thông tư số 999/2026/TT-BTC sửa đổi, bổ sung một số điều của Thông tư số 79/2025/TT-BTC")
           + card("thong-tu-so-998-2026-tt-btc-2", "Thông tư số 998/2026/TT-BTC quy định về lệ phí môn bài")
           + card("thong-tu-so-168-2026-tt-btc-3", "Thông tư số 168/2026/TT-BTC quy định chi tiết về lập hồ sơ đấu thầu"))


PORTAL = "".join(f"<tr><td><a href='/?pageid=27160&docid={d}&classid=1&typegroupid=4'><span class=\"code\">{i}</span><span class=\"issue-v2\">20/12/2026</span></a></td>"
                 f"<td><a href='#'><span class=\"substract\">{t}</span></a></td></tr>" for d, i, t in
                 [(7, "997/2026/NĐ-CP", "Sửa đổi quy định về lựa chọn nhà thầu"), (8, "996/2026/NĐ-CP", "Quy định về đấu thầu lựa chọn nhà đầu tư"), (9, "995/2026/NĐ-CP", "Quy định về phí đường bộ")])


def law_file():
    d, b = docx.Document(), io.BytesIO()
    for x in ("Số: 999/2026/TT-BTC", "THÔNG TƯ", "Sửa đổi, bổ sung một số điều của Thông tư số 79/2025/TT-BTC", "Điều 1. Sửa đổi, bổ sung Điều 5 của Thông tư số 79/2025/TT-BTC",
              "1. Sửa đổi khoản 2 như sau:", "Điều 2. Hiệu lực thi hành", "Thông tư này có hiệu lực thi hành từ ngày 01 tháng 02 năm 2027."):
        d.add_paragraph(x)
    d.save(b)
    return b.getvalue()


def web(calls=None, down=(), extra=None):
    def answer(r):
        if calls is not None:
            calls.append(str(r.url))
        if r.url.host in down:
            raise httpx.ConnectError("mất mạng")
        p = r.url.path
        if extra and p in extra:
            return extra[p]
        if r.url.host == "baodauthau.vn":
            return httpx.Response(200, text=RSS if p.startswith("/rss") else POSTS.get(p, "<html></html>"))
        if r.url.host == "congbaocdn.chinhphu.vn":
            return httpx.Response(200, content=law_file())
        if p.startswith("/van-ban/"):
            return httpx.Response(200, text='<a href="https://congbaocdn.chinhphu.vn/a/999.docx">Tải</a><a href="https://xau.example/999.docx">Tải</a>')
        if r.url.host == "vanban.chinhphu.vn":
            detail = "<td>Ngày có hiệu lực</td><td>15-02-2027</td>" if "docid" in r.url.params else PORTAL if r.url.params["typegroupid"] == "4" else ""
            return httpx.Response(200, text=f"<html>{detail}</html>")
        return httpx.Response(200, text=GAZETTE if "bo-tai-chinh" in p else "<html></html>")
    return httpx.Client(transport=httpx.MockTransport(answer))


def test_one_round_brings_packages_and_new_laws(tmp_path):
    f = feed.Feed(tmp_path)
    assert f.due() and f.update(TABLE, web(), pause=0)["goi"]["moi"] == 1 and not f.due()
    x, = f.notices()                                                    # bài trúng thầu và bài không đủ dữ kiện không thành gói
    assert (x.price, x.place, x.kind) == (12_500_000_000, "Đắk Lắk", "xay_lap")
    assert x.close == (dt.date.today() + dt.timedelta(days=9)).isoformat() and x.source.endswith("post1001.html")
    new, law = f.laws(TABLE)                                            # đã có trong bảng, về nhà đầu tư, hoặc không liên quan thì không đề xuất
    assert (new["id"], new["tu"]) == ("997/2026/NĐ-CP", "2027-02-15") and new["ten"].startswith("Nghị định số 997/2026/NĐ-CP: Sửa đổi")
    assert law["id"] == "999/2026/TT-BTC" and law["lien_quan"] == ["79/2025/TT-BTC"] and law["tu"] == "2027-02-01"
    f.dismiss(law["id"])
    f.dismiss(new["id"])
    f.update(TABLE, web(), pause=0)
    assert f.laws(TABLE) == []                                          # đã bỏ qua thì không nhắc lại


def test_read_articles_are_not_fetched_again_and_packages_stay(tmp_path):
    f, calls = feed.Feed(tmp_path), []
    f.update(TABLE, web(), pause=0)
    f.update(TABLE, web(calls), pause=0)
    assert not [u for u in calls if "post100" in u] and len(f.notices()) == 1


def test_broken_source_keeps_old_data_and_says_why(tmp_path):
    f = feed.Feed(tmp_path)
    f.update(TABLE, web(), pause=0)
    s = f.update(TABLE, web(down=("baodauthau.vn",)), pause=0)
    assert "không kết nối được baodauthau.vn" in s["goi"]["loi"] and not s["luat"]["loi"]
    assert len(f.notices()) == 1 and len(f.laws(TABLE)) == 2


def test_expired_packages_drop_out(tmp_path):
    f = feed.Feed(tmp_path)
    f.update(TABLE, web(), pause=0)
    p = tmp_path / "tu-dong" / "goi-thau.csv"
    p.write_text(p.read_text(encoding="utf-8").replace((dt.date.today() + dt.timedelta(days=9)).isoformat(), "2026-01-01"), encoding="utf-8")
    f.update(TABLE, web(), pause=0)
    assert f.notices() == []


def test_only_approved_hosts_even_after_redirect():
    calls = []
    for url in ("http://baodauthau.vn/x", "https://127.0.0.1/x", "https://baodauthau.vn.example/x", "https://baodauthau.vn:8443/x"):
        with pytest.raises(feed.FeedError, match="nguồn đã duyệt"):
            feed.get(web(calls), url)
    away = web(calls, extra={"/di": httpx.Response(302, headers={"location": "http://169.254.169.254/latest"})})
    with pytest.raises(feed.FeedError, match="nguồn đã duyệt"):
        feed.get(away, "https://baodauthau.vn/di")
    assert calls == ["https://baodauthau.vn/di"]
    with pytest.raises(feed.FeedError):
        feed.full_text("https://baodauthau.vn/van-ban/a.htm", web())


def test_switch_off_stops_daily_refresh(tmp_path):
    f = feed.Feed(tmp_path)
    f.switch(False)
    assert not f.due() and feed.Feed(tmp_path).state["tu_dong"] is False


@pytest.mark.parametrize("text, extended, want", [
    ("Thời điểm đóng thầu là 9 giờ ngày 30 tháng 12 năm 2026.", False, "2026-12-30"),
    ("Gia hạn thời điểm đóng thầu từ ngày 20/12/2026 sang ngày 05/01/2027.", False, "2027-01-05"),
    ("Thời điểm đóng thầu mới là 05/01/2027, thay cho 20/12/2026.", True, "2027-01-05"),
    ("Phát hành hồ sơ từ ngày 01/12/2026.", False, ""),
    ("Đóng thầu ngày 31/02/2027.", False, "")])
def test_closing_day(text, extended, want):
    assert feed.closing(text, extended) == want


def test_web_flow_proposes_law_but_user_saves(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from clausebid.app import server
    from clausebid.tender.pipeline import Service
    monkeypatch.setattr(server, "svc", Service(tmp_path))
    monkeypatch.setattr(server, "LOGIN", False)          # tệp kiểm khác có thể đã bật đăng nhập
    monkeypatch.setattr(feed, "client", web)
    monkeypatch.setattr(feed.time, "sleep", lambda s: None)
    c = TestClient(server.app)
    got = c.post("/api/feed").json()
    assert got["goi"]["moi"] == 1 and "999/2026/TT-BTC" in {x["id"] for x in got["van_ban_moi"]}
    assert any(x["ten"].startswith("Thi công nâng cấp đường liên xã A") for x in c.get("/api/find").json()["goi"])
    before = json.dumps(c.get("/api/status").json()["van_ban"])
    r = c.post("/api/feed/law", json={"id": "999/2026/TT-BTC"}).json()
    assert r["de_xuat"]["tu"] == "2027-02-01" and r["de_xuat"]["nguon"].startswith("https://congbao.chinhphu.vn/") and r["de_xuat"]["sua"][0]["id"] == "79/2025/TT-BTC"
    assert json.dumps(c.get("/api/status").json()["van_ban"]) == before          # đọc xong chưa có gì vào bảng hiệu lực
    assert c.post("/api/feed/law", json={"id": "1/2026/TT-BTC"}).status_code == 404
    assert c.put("/api/feed", json={"bat": False}).json()["tu_dong"] is False
    assert c.post("/api/feed/dismiss", json={"id": "999/2026/TT-BTC"}).json()["van_ban_moi"][0]["id"] == "997/2026/NĐ-CP"
