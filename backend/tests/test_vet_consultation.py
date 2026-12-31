"""Haider Ali Khan: booking (F1), video consultation (F2), chat (F3), directory (F4), reviews (F5)."""
from datetime import datetime, timedelta, timezone

from app.core import database
from app.models.appointment import Appointment
from tests.conftest import admin_headers, register

ALL_DAY = [{"dayOfWeek": d, "startTime": "00:00", "endTime": "23:30"} for d in range(7)]


def setup_vet(client, service_type="CHECKUP", verify=True):
    vet = register(client, "vet@example.com", "VET", "Rahman")
    clinic = client.post("/api/clinics", headers=vet, json={
        "name": "Paws Clinic", "address": "Road 2, Dhanmondi", "area": "Dhanmondi",
        "latitude": 23.746, "longitude": 90.376, "is24Hours": True,
        "hasEmergency": True, "openingHours": [],
    })
    assert clinic.status_code == 201, clinic.text
    profile = client.put("/api/providers/me", headers=vet, json={
        "clinicId": clinic.json()["id"], "area": "Dhanmondi", "specialization": "Small animals",
    })
    assert profile.status_code == 200, profile.text
    package = client.post("/api/providers/me/packages", headers=vet, json={
        "name": "General check-up", "serviceType": service_type, "durationMinutes": 30, "price": 500,
    })
    assert package.status_code == 201, package.text
    assert client.put("/api/providers/me/availability", headers=vet, json=ALL_DAY).status_code == 200
    provider_id = profile.json()["id"]
    if verify:
        admin = admin_headers(client)
        client.put(f"/api/providers/{provider_id}/verification", headers=admin, json={"status": "VERIFIED"})
        client.put(f"/api/clinics/{clinic.json()['id']}/verification", headers=admin, json={"status": "VERIFIED"})
    return vet, provider_id, package.json()["id"]


def slots(client, headers, provider_id, package_id):
    r = client.get(f"/api/providers/{provider_id}/slots", headers=headers, params={"packageId": package_id, "days": 3})
    assert r.status_code == 200, r.text
    return [s for s in r.json() if s["available"]]


def add_pet(client, headers, name="Milo"):
    r = client.post("/api/pets", headers=headers, json={"name": name, "species": "Dog"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def move_appointment(appointment_id, start):
    with database.SessionLocal() as db:
        a = db.get(Appointment, appointment_id)
        a.start_at = start
        a.end_at = start + timedelta(minutes=30)
        db.commit()


def test_unverified_provider_hidden_and_not_bookable(client):
    vet, provider_id, package_id = setup_vet(client, verify=False)
    owner = register(client, "owner@example.com")
    assert client.get("/api/providers", headers=owner).json() == []
    start = slots(client, vet, provider_id, package_id)[0]["start"]
    r = client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": start, "petName": "Milo"})
    assert r.status_code == 400


def test_search_compare_and_book_without_double_booking(client):
    _, provider_id, package_id = setup_vet(client)
    owner = register(client, "owner@example.com")
    other = register(client, "other@example.com")
    found = client.get("/api/providers", headers=owner, params={"q": "paws", "service": "CHECKUP"}).json()
    assert found[0]["id"] == provider_id and found[0]["minPrice"] == 500 and found[0]["verified"]

    start = slots(client, owner, provider_id, package_id)[0]["start"]
    body = {"providerId": provider_id, "packageId": package_id, "start": start, "petId": add_pet(client, owner)}
    booked = client.post("/api/appointments", headers=owner, json=body)
    assert booked.status_code == 201 and booked.json()["petName"] == "Milo"

    clash = client.post("/api/appointments", headers=other, json={**body, "petId": None, "petName": "Rex"})
    assert clash.status_code == 409
    assert start not in [s["start"] for s in slots(client, other, provider_id, package_id)]


def test_rejects_times_outside_weekly_hours(client):
    _, provider_id, package_id = setup_vet(client)
    owner = register(client, "owner@example.com")
    odd = slots(client, owner, provider_id, package_id)[0]["start"].replace(":00:00", ":07:00").replace(":30:00", ":37:00")
    r = client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": odd, "petName": "Milo"})
    assert r.status_code == 400


def test_cancel_and_reschedule_blocked_within_two_hours(client):
    _, provider_id, package_id = setup_vet(client)
    owner = register(client, "owner@example.com")
    available = slots(client, owner, provider_id, package_id)
    soon = client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": available[0]["start"], "petName": "Milo"}).json()
    move_appointment(soon["id"], datetime.now(timezone.utc) + timedelta(minutes=90))
    assert client.post(f"/api/appointments/{soon['id']}/cancel", headers=owner).status_code == 400
    later_start = available[10]["start"]
    assert client.patch(f"/api/appointments/{soon['id']}/reschedule", headers=owner, json={"start": later_start}).status_code == 400

    far = client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": available[20]["start"], "petName": "Rex"}).json()
    assert far["canChange"] is True
    moved = client.patch(f"/api/appointments/{far['id']}/reschedule", headers=owner, json={"start": available[30]["start"]})
    assert moved.status_code == 200 and moved.json()["start"].startswith(available[30]["start"][:16])
    assert client.post(f"/api/appointments/{far['id']}/cancel", headers=owner).json()["status"] == "CANCELLED"


def test_video_consultation_access_and_signaling(client):
    vet, provider_id, package_id = setup_vet(client, service_type="ONLINE")
    owner = register(client, "owner@example.com")
    stranger = register(client, "stranger@example.com")
    pet_id = add_pet(client, owner)
    start = slots(client, owner, provider_id, package_id)[0]["start"]
    appt = client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": start, "petId": pet_id}).json()
    move_appointment(appt["id"], datetime.now(timezone.utc) + timedelta(minutes=5))

    room = client.get(f"/api/consultations/{appt['id']}", headers=owner).json()
    assert room["canJoin"] is True and room["myRole"] == "OWNER"
    assert client.get(f"/api/consultations/{appt['id']}", headers=stranger).status_code == 404

    owner_token = owner["Authorization"].split()[1]
    vet_token = vet["Authorization"].split()[1]
    with client.websocket_connect(f"/api/consultations/{appt['id']}/ws?token={owner_token}") as a:
        with client.websocket_connect(f"/api/consultations/{appt['id']}/ws?token={vet_token}") as b:
            assert a.receive_json() == {"type": "peer-joined"}
            a.send_json({"type": "offer", "sdp": "x"})
            assert b.receive_json() == {"type": "offer", "sdp": "x"}
    stranger_token = stranger["Authorization"].split()[1]
    with client.websocket_connect(f"/api/consultations/{appt['id']}/ws?token={stranger_token}") as s:
        assert s.receive_json()["type"] == "not-allowed"

    move_appointment(appt["id"], datetime.now(timezone.utc) - timedelta(minutes=10))
    notes = client.put(f"/api/consultations/{appt['id']}/notes", headers=vet, json={"notes": "Mild ear infection, clean daily."})
    assert notes.status_code == 200
    records = client.get("/api/health-records", headers=owner, params={"petId": pet_id}).json()
    assert records[0]["recordType"] == "VISIT" and "ear infection" in records[0]["details"]


def test_chat_with_assigned_vet_and_media(client, png):
    vet, provider_id, package_id = setup_vet(client)
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    assert client.post("/api/chats", headers=owner, json={"providerId": provider_id, "petId": pet_id}).status_code == 403
    start = slots(client, owner, provider_id, package_id)[0]["start"]
    client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": start, "petId": pet_id})

    thread = client.post("/api/chats", headers=owner, json={"providerId": provider_id, "petId": pet_id})
    assert thread.status_code == 201
    tid = thread.json()["id"]
    assert client.post(f"/api/chats/{tid}/messages", headers=owner, json={"body": "Hello doctor"}).status_code == 201
    media = client.post(f"/api/chats/{tid}/media", headers=owner, files={"file": ("ear.png", png, "image/png")}, data={"caption": "Ear"})
    assert media.status_code == 201 and media.json()["mediaType"] == "image"
    assert client.get(media.json()["mediaUrl"]).status_code == 200
    vet_view = client.get(f"/api/chats/{tid}/messages", headers=vet).json()
    assert [m["body"] for m in vet_view] == ["Hello doctor", "Ear"]
    assert client.get("/api/chats", headers=vet, params={"petId": pet_id}).json()[0]["petName"] == "Milo"


def test_reviews_only_after_completed_visit(client):
    vet, provider_id, package_id = setup_vet(client)
    owner = register(client, "owner@example.com")
    review = {"targetType": "PROVIDER", "targetId": provider_id, "rating": 5, "comment": "Great"}
    assert client.post("/api/reviews", headers=owner, json=review).status_code == 403

    start = slots(client, owner, provider_id, package_id)[0]["start"]
    appt = client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": start, "petName": "Milo"}).json()
    move_appointment(appt["id"], datetime.now(timezone.utc) - timedelta(hours=1))
    assert client.post(f"/api/appointments/{appt['id']}/complete", headers=vet).json()["status"] == "COMPLETED"

    assert client.post("/api/reviews", headers=owner, json=review).status_code == 201
    assert client.post("/api/reviews", headers=owner, json=review).status_code == 409
    listed = client.get("/api/reviews", headers=owner, params={"targetType": "PROVIDER", "targetId": provider_id}).json()
    assert listed["average"] == 5 and listed["count"] == 1
    assert client.get(f"/api/providers/{provider_id}", headers=owner).json()["rating"] == 5


def test_clinic_directory_and_open_now(client):
    vet = register(client, "vet@example.com", "VET")
    created = client.post("/api/clinics", headers=vet, json={
        "name": "Night Clinic", "address": "Road 9", "area": "Gulshan",
        "openingHours": [{"dayOfWeek": d, "open": "00:00", "close": "23:59"} for d in range(7)],
    }).json()
    assert client.get("/api/clinics", headers=vet).json() == []  # pending: hidden
    client.put(f"/api/clinics/{created['id']}/verification", headers=admin_headers(client), json={"status": "VERIFIED"})
    listed = client.get("/api/clinics", headers=vet, params={"area": "gulshan"}).json()
    assert listed[0]["name"] == "Night Clinic" and listed[0]["verificationStatus"] == "VERIFIED"
    bad = client.post("/api/clinics", headers=vet, json={"name": "X", "address": "Road", "area": "Area",
                                                         "openingHours": [{"dayOfWeek": 1, "open": "18:00", "close": "09:00"}]})
    assert bad.status_code == 422
