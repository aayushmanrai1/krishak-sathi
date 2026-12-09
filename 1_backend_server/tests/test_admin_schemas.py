import pytest
from pydantic import ValidationError

from app.admin_schemas import UserStatusChange


def test_status_change_ok():
    assert UserStatusChange(status="suspended", reason="  Fake  listings ").reason == "Fake listings"


@pytest.mark.parametrize("over", [dict(status="deleted"), dict(status="admin"), dict(reason=""), dict(reason="x"), dict(reason="  ")])
def test_status_change_rejects(over):
    data = dict(status="suspended", reason="Repeated non-payment")
    data.update(over)
    with pytest.raises(ValidationError):
        UserStatusChange(**data)
