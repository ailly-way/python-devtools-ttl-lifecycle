from datetime import datetime, timedelta, timezone

from lifecycle_service import BuildEvent, diagnose


def test_finished_build_is_expired_after_ttl():
    finished = datetime(2025, 1, 1, tzinfo=timezone.utc)
    event = BuildEvent("cart-build-1", finished, "builds/cart-build-1.zip")
    decision = diagnose(event, finished + timedelta(hours=25), ttl_hours=24)
    assert decision.action == "expire-now"
    assert decision.expires_at == finished + timedelta(hours=24)
