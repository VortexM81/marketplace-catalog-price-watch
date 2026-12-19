from src.price_watch import BuyerUpdate, choose_handoff


def test_available_catalog_item_is_handed_off_when_under_target():
    update = BuyerUpdate("creator-notebook", "riverstone-books", True, 18.50)
    result = choose_handoff(update, 20.00)
    assert result.action == "handoff"


def test_unavailable_item_stays_on_hold():
    update = BuyerUpdate("creator-notebook", "riverstone-books", False, 18.50)
    assert choose_handoff(update, 20.00).action == "hold"
