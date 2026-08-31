import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.order_notifications import OrderUpdate, event_for


def test_receipt_transition_maps_to_customer_event():
    assert event_for(OrderUpdate("ord-7", "acct-2", "receipt")) == "order.receipt_ready"


def test_unknown_transition_is_rejected_before_publish():
    with pytest.raises(ValueError):
        event_for(OrderUpdate("ord-7", "acct-2", "cancelled"))
