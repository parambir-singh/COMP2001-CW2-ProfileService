import pytest
from app.validation import clean_login, clean_member, clean_activity, clean_username
from app.errors import ApiError

def test_valid_member():
    result = clean_member({"username":"Jamie Walker","email":"jamie@example.org","city":"Plymouth","country":"UK"})
    assert result["username"] == "Jamie Walker"
    assert result.get("accountRole") is None

def test_city_and_country_must_be_paired():
    with pytest.raises(ApiError):
        clean_member({"username":"Jamie Walker","email":"jamie@example.org","city":"Plymouth"})

def test_reject_unknown_fields():
    with pytest.raises(ApiError):
        clean_member({"username":"Jamie Walker","email":"jamie@example.org","isAdmin":True})

def test_invalid_role():
    with pytest.raises(ApiError):
        clean_member({"username":"Jamie Walker","email":"jamie@example.org","accountRole":"Root"})

def test_activity_requires_positive_integer():
    with pytest.raises(ApiError):
        clean_activity({"activityTypeId":True})

def test_login_requires_password():
    with pytest.raises(ApiError):
        clean_login({"email":"a@example.org"})

def test_username_only_is_enough_for_registration():
    assert clean_username("  Grace Hopper ") == "Grace Hopper"

def test_username_rejects_short_or_symbol_values():
    for bad in ("Jo", "x" * 51, "bad<script>", None):
        with pytest.raises(ApiError):
            clean_username(bad)

def test_partial_update_keeps_only_supplied_fields():
    assert clean_member({"username": "New Name"}, partial=True) == {"username": "New Name"}

def test_partial_update_still_requires_city_country_pair():
    with pytest.raises(ApiError):
        clean_member({"city": "London"}, partial=True)
