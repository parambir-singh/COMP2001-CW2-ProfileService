import pytest
from app import db

# Use the error class the adapter itself catches (pyodbc.Error when installed).
DBError = db._DB_ERRORS[0]

class FakeCursor:
    def __init__(self, error=None):
        self.error = error
    def execute(self, statement, args=()):
        if self.error:
            raise self.error

def test_city_country_conflict_maps_to_conflict_error():
    cur = FakeCursor(DBError("The city already exists with a different country."))
    with pytest.raises(db.ConflictError):
        db.run_proc(cur, "usp_Location_GetOrCreate", City="Plymouth", Country="US")

def test_other_database_errors_are_not_masked():
    cur = FakeCursor(DBError("Some other failure"))
    with pytest.raises(DBError):
        db.run_proc(cur, "usp_Location_GetOrCreate", City="Plymouth", Country="UK")

def test_rejects_unexpected_procedure_name():
    with pytest.raises(ValueError):
        db.run_proc(FakeCursor(), "usp_Member_Read; DROP TABLE CW2.Member")
