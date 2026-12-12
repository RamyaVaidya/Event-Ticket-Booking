EVENT = {"code": "C1", "name": "Rock Night", "venue": "Arena", "category": "concert",
         "starts_at": "2099-01-01T18:00:00Z", "price": 500, "seats": 10}


def test_only_admin_can_create(client, login):
    assert client.post("/api/events", json=EVENT, headers=login("u@example.com")).status_code == 403


def test_duplicate_code_rejected_on_add_and_update(client, login):
    admin = login("admin@example.com")
    client.post("/api/events", json=EVENT, headers=admin)
    assert client.post("/api/events", json=EVENT, headers=admin).status_code == 409
    other = client.post("/api/events", json={**EVENT, "code": "C2"}, headers=admin).json()
    assert client.put(f"/api/events/{other['id']}", json=EVENT, headers=admin).status_code == 409


def test_search_add_seats_and_delete(client, login):
    admin = login("admin@example.com")
    event = client.post("/api/events", json=EVENT, headers=admin).json()
    search = lambda q: client.get(f"/api/events/search?{q}", headers=admin).json()
    assert len(search("name=rock&venue=are&category=concert&max_price=600")) == 1
    assert search("min_price=900") == []
    assert search("date_to=2098-01-01") == []
    url = f"/api/events/{event['id']}"
    assert client.post(url + "/add-seats", json={"seats": 5}, headers=admin).json()["seats"] == 15
    assert client.delete(url, headers=admin).status_code == 204
    assert client.delete(url, headers=admin).status_code == 404
