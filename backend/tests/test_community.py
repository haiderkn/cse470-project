"""Hasan Al Tanzim: map (F11), lost & found (F12), adoption (F13), videos (F14), Q&A (F15)."""
from datetime import datetime, timedelta, timezone

from tests.conftest import admin_headers, register

ALWAYS_OPEN = [{"dayOfWeek": d, "open": "00:00", "close": "23:59"} for d in range(7)]


def make_clinic(client, vet, admin, name, lat, lng, **extra):
    body = {"name": name, "address": "Road 1", "area": "Dhaka", "latitude": lat, "longitude": lng, **extra}
    clinic = client.post("/api/clinics", headers=vet, json=body).json()
    client.put(f"/api/clinics/{clinic['id']}/verification", headers=admin, json={"status": "VERIFIED"})
    return clinic


def test_map_distance_open_now_and_emergency(client):
    vet = register(client, "vet@example.com", "VET")
    admin = admin_headers(client)
    make_clinic(client, vet, admin, "Near & open", 23.7500, 90.3900, openingHours=ALWAYS_OPEN)
    make_clinic(client, vet, admin, "Emergency 24h", 23.7600, 90.3900, is24Hours=True, hasEmergency=True)
    make_clinic(client, vet, admin, "Closed", 23.7510, 90.3900, openingHours=[])
    make_clinic(client, vet, admin, "Far away", 22.3500, 91.7800, is24Hours=True)

    user = register(client, "u@example.com")
    near = client.get("/api/map/clinics", headers=user, params={"lat": 23.7500, "lng": 90.3900, "radiusKm": 10}).json()
    assert [c["name"] for c in near] == ["Near & open", "Closed", "Emergency 24h"]
    assert near[0]["distanceKm"] == 0 and near[1]["openNow"] is False and near[1]["todayHours"].startswith("Closed")

    open_now = client.get("/api/map/clinics", headers=user, params={"lat": 23.75, "lng": 90.39, "openNow": True}).json()
    assert "Closed" not in [c["name"] for c in open_now]
    emergency = client.get("/api/map/clinics", headers=user, params={"lat": 23.75, "lng": 90.39, "emergency": True}).json()
    assert [c["name"] for c in emergency] == ["Emergency 24h"]


def report(client, headers, png, report_type, lat, lng, color="orange white", species="Cat", **extra):
    data = {
        "reportType": report_type, "species": species, "color": color,
        "latitude": str(lat), "longitude": str(lng),
        "seenAt": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
        "locationText": "Dhanmondi 27", **extra,
    }
    r = client.post("/api/lost-found", headers=headers, data=data, files={"photo": ("p.png", png, "image/png")})
    assert r.status_code == 201, r.text
    return r.json()


def test_lost_found_matching_and_alerts(client, png):
    loser = register(client, "loser@example.com")
    finder = register(client, "finder@example.com")
    neighbour = register(client, "neighbour@example.com")
    client.put("/api/users/me", headers=neighbour, json={"name": "Neighbour", "latitude": 23.7460, "longitude": 90.3760})

    lost = report(client, loser, png, "LOST", 23.7465, 90.3765, petName="Kitty")
    assert any("near you" in n["title"] for n in client.get("/api/notifications", headers=neighbour).json())

    found = report(client, finder, png, "FOUND", 23.7480, 90.3780, color="Orange and white")
    report(client, finder, png, "FOUND", 23.7480, 90.3780, species="Dog")  # wrong species: no match
    alerts = [n["title"] for n in client.get("/api/notifications", headers=loser).json()]
    assert "Possible match for your report" in alerts

    matches = client.get(f"/api/lost-found/{lost['id']}/matches", headers=loser).json()
    assert [m["id"] for m in matches] == [found["id"]] and matches[0]["matchScore"] >= 80
    assert client.get(f"/api/lost-found/{lost['id']}/matches", headers=finder).status_code == 403

    nearby = client.get("/api/lost-found", headers=finder, params={"type": "LOST", "lat": 23.7465, "lng": 90.3765, "radiusKm": 1}).json()
    assert nearby[0]["id"] == lost["id"] and nearby[0]["distanceKm"] == 0
    assert client.post(f"/api/lost-found/{lost['id']}/resolve", headers=loser).json()["status"] == "RESOLVED"
    assert client.get("/api/lost-found", headers=finder, params={"type": "LOST"}).json() == []


def test_adoption_flow_transfers_ownership(client, png):
    shelter = register(client, "shelter@example.com", "SHELTER")
    profile = client.put("/api/shelters/me", headers=shelter, json={
        "name": "Happy Tails", "registrationNumber": "REG-9", "address": "Road 4", "area": "Uttara", "phone": "01800000000",
    }).json()
    listing_body = {"petName": "Bella", "species": "cat", "sex": "FEMALE", "description": "Calm and friendly"}
    assert client.post("/api/adoptions", headers=shelter, json=listing_body).status_code == 403  # not verified
    client.put(f"/api/shelters/{profile['id']}/verification", headers=admin_headers(client), json={"status": "VERIFIED"})
    listing = client.post("/api/adoptions", headers=shelter, json=listing_body).json()
    assert client.post(f"/api/pets/{listing['petId']}/photo", headers=shelter,
                       files={"file": ("b.png", png, "image/png")}).status_code == 200

    alice = register(client, "alice@example.com")
    bob = register(client, "bob@example.com")
    application = {"phone": "01900000000", "housingDetails": "Flat with a balcony, two adults", "experience": "Had cats"}
    a = client.post(f"/api/adoptions/{listing['id']}/applications", headers=alice, json=application).json()
    b = client.post(f"/api/adoptions/{listing['id']}/applications", headers=bob, json=application).json()
    assert client.post(f"/api/adoptions/{listing['id']}/applications", headers=alice, json=application).status_code == 409
    assert client.get("/api/adoptions", headers=alice).json()[0]["myApplicationStatus"] == "SUBMITTED"

    meeting = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    met = client.put(f"/api/adoptions/applications/{a['id']}/meeting", headers=shelter, json={"meetingAt": meeting})
    assert met.json()["status"] == "MEETING_SCHEDULED"
    assert client.put(f"/api/adoptions/applications/{a['id']}/decision", headers=alice, json={"approve": True}).status_code == 403

    approved = client.put(f"/api/adoptions/applications/{a['id']}/decision", headers=shelter, json={"approve": True})
    assert approved.json()["status"] == "APPROVED"
    my_pets = client.get("/api/pets", headers=alice).json()
    assert my_pets[0]["name"] == "Bella" and my_pets[0]["photoUrl"]
    assert client.get("/api/adoptions/applications/me", headers=bob).json()[0]["status"] == "REJECTED"
    assert client.get("/api/adoptions", headers=bob).json() == []
    assert b["id"] != a["id"]


def test_training_videos_and_favourites(client):
    admin = admin_headers(client)
    user = register(client, "u@example.com")
    body = {"title": "Teach sit", "category": "OBEDIENCE", "species": "Dog", "youtubeUrl": "https://youtu.be/abcdefghijk?t=3"}
    assert client.post("/api/training-videos", headers=user, json=body).status_code == 403
    video = client.post("/api/training-videos", headers=admin, json=body).json()
    assert video["youtubeId"] == "abcdefghijk"
    bad = client.post("/api/training-videos", headers=admin, json={**body, "youtubeUrl": "https://vimeo.com/123"})
    assert bad.status_code == 400

    assert client.get("/api/training-videos", headers=user, params={"q": "sit", "species": "Dog"}).json()[0]["id"] == video["id"]
    assert client.get("/api/training-videos", headers=user, params={"category": "FEEDING"}).json() == []
    assert client.post(f"/api/training-videos/{video['id']}/favorite", headers=user).json()["isFavorite"] is True
    assert len(client.get("/api/training-videos/favorites", headers=user).json()) == 1
    client.delete(f"/api/training-videos/{video['id']}/favorite", headers=user)
    assert client.get("/api/training-videos/favorites", headers=user).json() == []


def test_community_qa_votes_disclaimer_and_moderation(client):
    asker = register(client, "asker@example.com")
    helper = register(client, "helper@example.com")
    medical = client.post("/api/community/questions", headers=asker, json={
        "title": "My dog keeps vomiting after meals", "body": "Since yesterday, twice a day.", "tags": ["Dog", "food"],
    }).json()
    assert medical["isMedical"] and medical["disclaimer"] and medical["tags"] == ["dog", "food"]
    plain = client.post("/api/community/questions", headers=asker, json={
        "title": "Best toys for a kitten?", "body": "Looking for ideas for indoor play.",
    }).json()
    assert plain["isMedical"] is False and plain["disclaimer"] is None

    answer = client.post(f"/api/community/questions/{medical['id']}/answers", headers=helper, json={"body": "Try smaller meals and see a vet."}).json()
    assert client.post(f"/api/community/questions/{medical['id']}/vote", headers=asker).status_code == 400  # own post
    assert client.post(f"/api/community/answers/{answer['id']}/vote", headers=asker).json() == {"upvotes": 1, "votedByMe": True}
    assert client.post(f"/api/community/answers/{answer['id']}/vote", headers=asker).json() == {"upvotes": 0, "votedByMe": False}

    for i in range(3):
        reporter = register(client, f"r{i}@example.com")
        assert client.post(f"/api/community/questions/{plain['id']}/report", headers=reporter).status_code == 204
    titles = [q["title"] for q in client.get("/api/community/questions", headers=helper).json()]
    assert plain["title"] not in titles  # auto-hidden after 3 reports

    admin = admin_headers(client)
    queue = client.get("/api/community/moderation", headers=admin).json()
    assert queue["questions"][0]["id"] == plain["id"]
    client.put(f"/api/community/questions/{plain['id']}/moderation", headers=admin, json={"hidden": False})
    assert plain["title"] in [q["title"] for q in client.get("/api/community/questions", headers=helper).json()]
