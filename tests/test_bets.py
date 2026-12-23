from harness import bets


def test_add_numbers_bets():
    items = []
    bets.add(items, {"variant_id": "1"})
    bets.add(items, {"variant_id": "2"})
    assert [b["n"] for b in items] == [1, 2]
    assert items[0]["state"] == "queued" and items[0]["history"] == []


def test_add_refuses_duplicate_variant():
    items = []
    assert bets.add(items, {"variant_id": "1"})
    assert not bets.add(items, {"variant_id": "1"})
    assert len(items) == 1


def test_find_by_number_and_title():
    items = []
    bets.add(items, {"variant_id": "101", "title": "Silicone Pet Bowl", "asin": "B0TEST1234"})
    bets.add(items, {"variant_id": "102", "title": "Car Seat Organiser"})
    assert bets.find(items, "2")[0]["variant_id"] == "102"
    assert bets.find(items, "pet bowl")[0]["variant_id"] == "101"
    assert bets.find(items, "B0TEST1234")[0]["n"] == 1
    assert bets.find(items, "101")[0]["n"] == 1


def test_update_sets_fields():
    items = []
    bets.add(items, {"variant_id": "1"})
    bets.update(items, "1", state="live", asin="B0X")
    assert items[0]["state"] == "live" and items[0]["asin"] == "B0X"


def test_edit_saves_and_loads_in_number_order():
    with bets.edit() as items:
        bets.add(items, {"variant_id": "9", "title": "x"})
        bets.add(items, {"variant_id": "1"})
    assert [(b["variant_id"], b["n"]) for b in bets.load()] == [("9", 1), ("1", 2)] and bets.load()[0]["title"] == "x"


