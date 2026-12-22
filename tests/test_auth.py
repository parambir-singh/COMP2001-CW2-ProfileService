from app.auth import _authenticator_accepted

def test_authenticator_success_object():
    assert _authenticator_accepted({"verified": True})

def test_authenticator_rejects_ambiguous_object():
    assert not _authenticator_accepted({"message": "Welcome"})

def test_authenticator_success_list():
    assert _authenticator_accepted(["Verified", "True"])
