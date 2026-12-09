import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def main() -> None:
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"

        books = client.get("/api/books", params={"page": 1, "page_size": 5}).json()
        print(f"[book] total={books['total']} first={books['items'][0]['title']}")

        login = client.post("/api/auth/login", json={"account": "zhangwei", "password": "12345678"}).json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}
        print(f"[login] {login['user']['username']} role={login['user']['role']}")

        admin = client.post("/api/auth/login", json={"account": "admin", "password": "admin123456"}).json()
        ah = {"Authorization": f"Bearer {admin['access_token']}"}
        print(f"[admin login] {admin['user']['username']} role={admin['user']['role']}")

        rec = client.get("/api/recommend/home", params={"limit": 5}, headers=headers).json()
        for item in rec:
            print(f"[rec] {item['book']['title']} mode={item['mode']} score={item['score']}")

        ai = client.post("/api/ai/search", json={"query": "适合大一读的编程入门书", "limit": 5}).json()
        print(f"[ai] mode={ai['mode']} fallback={ai['fallback']} keywords={ai['intent'].get('keywords')}")
        for item in ai["items"]:
            print(f"  {item['score']:>6} {item['book']['title']} :: {item['reason']}")

        chat = client.post("/api/ai/assistant", json={"message": "我最多能借几本书？", "history": []}, headers=headers).json()
        print(f"[chat] mode={chat['mode']} answer={chat['answer'][:40]}")

        detail = client.get(f"/api/books/{books['items'][1]['id']}").json()
        borrow = client.post("/api/borrows", json={"book_id": detail["id"]}, headers=headers)
        print(f"[borrow] {borrow.status_code} {borrow.json().get('status')} due={borrow.json().get('due_date')}")

        my = client.get("/api/borrows/my", params={"scope": "active"}, headers=headers).json()
        print(f"[my] active={len(my)}")

        ebook = client.get(f"/api/books/{detail['id']}/ebook", headers=headers)
        print(f"[ebook] {ebook.status_code} pages={len(ebook.json().get('pages', []))}")

        progress = client.put(f"/api/reading/{detail['id']}", json={"last_page": 2, "total_pages": 5, "seconds": 120}, headers=headers)
        print(f"[progress] {progress.status_code} last_page={progress.json().get('last_page')}")

        similar = client.get(f"/api/recommend/similar/{detail['id']}", params={"limit": 4}, headers=headers).json()
        print(f"[similar] {len(similar)} -> {[s['book']['title'] for s in similar]}")

        stats = client.get("/api/admin/stats/overview", headers=ah).json()
        print(f"[stats] titles={stats['book_titles']} active={stats['borrow_active']} overdue={stats['overdue_count']}")

        trend = client.get("/api/admin/stats/trend", params={"days": 7}, headers=ah).json()
        print(f"[trend] {[(t['date'], t['count']) for t in trend]}")

        users = client.get("/api/admin/users", headers=ah).json()
        print(f"[admin users] {len(users)} first={users[0]['username']} active_borrow={users[0]['borrow_active']}")

        logs = client.get("/api/admin/borrows", params={"status": "all"}, headers=ah).json()
        print(f"[admin borrows] {len(logs)}")

        new_cat = client.post("/api/admin/categories", json={"name": "测试分类", "description": "smoke"}, headers=ah)
        print(f"[cat create] {new_cat.status_code}")
        client.delete(f"/api/admin/categories/{new_cat.json()['id']}", headers=ah)

        bundle = client.get("/api/categories").json()
        print(f"[categories] roots={len(bundle)} first={bundle[0]['name']} children={len(bundle[0]['children'])}")


if __name__ == "__main__":
    main()
