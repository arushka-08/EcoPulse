"""Тесттерге арналған қысқа helper-лер."""


def vol(client, headers, city="Almaty", name="Aidar"):
    return client.post("/api/volunteers", headers=headers, json={
        "name": name, "country": "Kazakhstan", "city": city})


def rep(client, headers, city="Almaty"):
    return client.post("/api/reports", headers=headers, json={
        "title": "Litter near river", "description": "Lots of plastic",
        "category": "Waste", "city": city, "country": "Kazakhstan"})


def new_event(client, headers, capacity=20, date="2030-01-01"):
    return client.post("/api/events", headers=headers, json={
        "title": "Test event", "description": "Some description", "city": "Almaty",
        "country": "Kazakhstan", "event_date": date, "capacity": capacity})
