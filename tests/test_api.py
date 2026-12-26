"""Запуск:  .venv\\Scripts\\python -m pytest"""

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100
BASE = "/recipes"


def names(r):
    assert r.status_code == 200, r.text
    return [i["title"] for i in r.json()["items"]]


def test_first_page_matches_mockup(api, alina):
    r = api.get(BASE, headers=alina)
    assert names(r) == ["Праздничный плов", "Панкейки", "Том ям", "Шакшука", "Борщ", "Тирамису", "Рамен", "Медовик"]
    b = r.json()
    assert (b["total"], b["pages"], b["range_from"], b["range_to"]) == (24, 3, 1, 8)
    assert [i["amount"] for i in b["items"]] == [90, 25, 40, 20, 120, 45, 110, 150]


def test_stats_match_mockup(api, alina):
    s = api.get(f"{BASE}/stats", headers=alina).json()
    assert (s["total"], s["average_minutes"], s["week_count"], s["change_percent"]) == (24, 45, 6, -9)
    assert (s["progress"]["done"], s["progress"]["total"]) == (6, 9)
    assert len(s["chart"]) == 7 and all(p["minutes"] for p in s["chart"])


def test_detail_matches_mockup(api, alina):
    item = api.get(f"{BASE}/24", headers=alina).json()
    assert item["title"] == "Праздничный плов" and item["date"] == "2027-01-12" and item["planned_at"] == "2027-01-16T18:00:00"
    assert item["updated_at"].startswith("2027-01-13") and item["updated_at"].endswith("Z")
    assert [r["text"] for r in item["tips"]] == [
        "Чеснок кладите целиком, не чистите.", "Рис промывать до прозрачной воды."]
    assert api.get(item["image_url"]).headers["content-type"].startswith("image/svg")


def test_search_filter_sort_pages(api, alina):
    get = lambda **p: api.get(BASE, headers=alina, params=p)
    assert names(get(q="ПЛОв")) == ["Праздничный плов"]
    assert names(get(q="узбек")) == ["Праздничный плов"]
    assert names(get(q="%")) == []
    assert get(q="нет такого").json()["range_from"] == 0
    for c in ("Завтраки", "Супы", "Горячее", "Десерты"):
        items = get(category=c, limit=50).json()["items"]
        assert items and all(i["category"] == c for i in items)
    assert get(category="", status="").json()["total"] == 24
    assert get(status="Для шефа").json()["total"] == 2
    titles = names(get(sort="title", limit=50))
    assert titles == sorted(titles, key=str.lower)
    amounts = [i["amount"] for i in get(sort="amount", limit=50).json()["items"]]
    assert amounts == sorted(amounts, reverse=True)
    pages = [t for p in (1, 2, 3) for t in names(get(page=p))]
    assert len(set(pages)) == 24
    assert get(page=99).json()["page"] == 3
    assert get(category="Закуски").json()["errors"] == {"category": "Выберите значение из списка"}


def test_crud(api, alina):
    r = api.post(BASE, headers=alina, json={"title": "  Новый  ", "subtitle": "", "category": "", "status": "",
                                            "date": "", "amount": "", "description": "", "image_url": ""})
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["title"] == "Новый" and item["subtitle"] is None and item["status"] == "Легко" and item["date"]
    url = f"{BASE}/{item['id']}"
    assert names(api.get(BASE, headers=alina))[0] == "Новый"
    r = api.patch(url, headers=alina, json={"amount": 90})
    assert r.json()["amount"] == 90 and r.json()["title"] == "Новый"
    assert api.patch(url, headers=alina, json={"amount": None}).json()["amount"] is None
    for bad in (None, "", "   "):
        r = api.patch(url, headers=alina, json={"title": bad})
        assert r.status_code == 422 and r.json()["errors"] == {"title": "Заполните это поле"}
    r = api.post(f"{url}/tips", headers=alina, json={"text": "Отлично"})
    assert r.status_code == 201 and r.json()["author"] == "Алина Ким"
    assert api.post(f"{url}/tips", headers=alina, json={"text": " "}).status_code == 422
    assert api.delete(url, headers=alina).status_code == 204
    assert api.get(url, headers=alina).status_code == 404
    from sqlalchemy import text
    from app.database import engine
    with engine.connect() as c:
        assert c.scalar(text("select count(*) from tips")) == 2  # каскад сработал


def test_form_errors(api, alina):
    r = api.post(BASE, headers=alina, json={"description": "я" * 501, "amount": "abc", "date": "12.01.2027",
                                            "category": "Закуски", "image_url": "javascript:alert(1)"})
    assert r.status_code == 422
    assert r.json()["errors"] == {
        "title": "Заполните это поле", "description": "Не больше 500 символов", "amount": "Введите целое число",
        "date": "Дата в формате ГГГГ-ММ-ДД", "category": "Выберите значение из списка",
        "image_url": "Нужна ссылка из /upload или адрес https://"}


def test_other_user_sees_nothing(api, timur):
    assert api.get(BASE, headers=timur).json()["total"] == 1
    assert api.get(f"{BASE}/stats", headers=timur).json()["total"] == 1
    assert api.get(f"{BASE}/24", headers=timur).status_code == 404
    assert api.patch(f"{BASE}/24", headers=timur, json={"title": "x"}).status_code == 404
    assert api.delete(f"{BASE}/24", headers=timur).status_code == 404
    assert api.post(f"{BASE}/24/tips", headers=timur, json={"text": "x"}).status_code == 404


def test_closed_without_login(api):
    for method, url in [("GET", BASE), ("GET", f"{BASE}/stats"), ("GET", f"{BASE}/24"), ("POST", BASE),
                        ("PATCH", f"{BASE}/24"), ("DELETE", f"{BASE}/24"), ("GET", "/me"), ("POST", "/upload")]:
        assert api.request(method, url).status_code == 401, (method, url)
    assert api.get("/me", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_register_profile_password(api):
    data = {"name": "Новый", "email": "New@Example.com", "password": "12345678"}
    r = api.post("/auth/register", json=data)
    assert r.status_code == 201 and r.json()["user"]["email"] == "new@example.com"
    assert "password_hash" not in r.text
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    assert api.post("/auth/register", json=data).status_code == 409
    empty = api.get(f"{BASE}/stats", headers=h).json()
    assert empty["total"] == 0 and empty["change_percent"] is None and empty["progress"]["percent"] == 0
    r = api.post("/auth/register", json={"name": " ", "email": "abc", "password": "123"})
    assert r.json()["errors"] == {"name": "Заполните это поле", "email": "Проверьте адрес почты",
                                  "password": "Не меньше 8 символов"}
    assert api.patch("/me", headers=h, json={"name": "Другое имя"}).json()["name"] == "Другое имя"
    assert api.patch("/me", headers=h, json={"email": "alina@example.com"}).status_code == 409
    bad = {"current_password": "wrong", "new_password": "87654321"}
    assert api.patch("/me", headers=h, json=bad).status_code == 400
    assert api.patch("/me", headers=h, json=bad | {"current_password": "12345678"}).status_code == 200
    login = lambda p: api.post("/auth/login", json={"email": "new@example.com", "password": p}).status_code
    assert login("12345678") == 401 and login("87654321") == 200


def test_upload(api, alina):
    send = lambda data: api.post("/upload", headers=alina, files={"file": ("a.png", data)})
    r = send(PNG)
    assert r.status_code == 201 and api.get(r.json()["image_url"]).content == PNG
    assert send(b"<svg></svg>").status_code == 400
    assert send(PNG + b"0" * 5 * 1024 * 1024).status_code == 413


def test_cors_and_docs(api):
    for origin in ("http://localhost:5173", "https://student.vercel.app"):
        r = api.get("/docs", headers={"Origin": origin})
        assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "*"


def test_guide_shows_real_address(api):
    r = api.get("/openapi.json", headers={"Host": "my-api.vercel.app", "X-Forwarded-Proto": "https"})
    assert "АДРЕС-API" not in r.text and "https://my-api.vercel.app/files/api.js" in r.text
    for path, methods in r.json()["paths"].items():
        for method, op in methods.items():
            assert "Как вызвать в Redux" in op["description"], (method, path)
    for name in ("api.js", "store.js", "authSlice.js", "recipesSlice.js", "format.js"):
        assert api.get(f"/files/{name}").status_code == 200, name
    assert "https://my-api.vercel.app" in api.get(
        "/files/api.js", headers={"Host": "my-api.vercel.app", "X-Forwarded-Proto": "https"}).text
    assert api.get("/files/../app/config.py").status_code == 404
    assert api.get("/files/config.py").status_code == 404
