"""Business logic. Persistence is exclusively through CW2 stored procedures."""
from . import db
from .errors import ApiError

def profile_rows(rows):
    profiles = {}
    for row in rows:
        mid = row["MemberID"]
        profile = profiles.setdefault(mid, {
            "memberId": mid, "username": row["Username"], "email": row["Email"],
            "city": row.get("City"), "country": row.get("Country"),
            "accountRole": row["AccountRole"], "activities": [],
        })
        if row.get("ActivityTypeID") is not None:
            activity = {"activityTypeId": row["ActivityTypeID"], "name": row["ActivityName"]}
            if activity not in profile["activities"]:
                profile["activities"].append(activity)
    return list(profiles.values())

def list_profiles(cur):
    return profile_rows(db.run_proc(cur, "usp_MemberProfile_Read"))

def get_profile(cur, member_id):
    rows = db.run_proc(cur, "usp_MemberProfile_Read", MemberID=member_id)
    profiles = profile_rows(rows)
    if not profiles:
        raise ApiError(404, "Member not found.")
    return profiles[0]

def _location_id(cur, city, country):
    if not city:
        return None
    rows = db.run_proc(cur, "usp_Location_GetOrCreate", City=city, Country=country)
    return rows[0]["LocationID"]

def create_member(cur, data):
    location_id = _location_id(cur, data.get("city"), data.get("country"))
    rows = db.run_proc(cur, "usp_Member_Create",
        Username=data["username"], Email=data["email"], LocationID=location_id,
        AccountRole=data.get("accountRole") or "Member")
    return int(rows[0]["NewMemberID"])

def update_member(cur, member_id, data, role):
    location_id = _location_id(cur, data.get("city"), data.get("country"))
    rows = db.run_proc(cur, "usp_Member_Update",
        MemberID=member_id, Username=data["username"], Email=data["email"],
        LocationID=location_id, AccountRole=role)
    if not rows or rows[0]["RowsAffected"] == 0:
        raise ApiError(404, "Member not found.")

def delete_member(cur, member_id):
    rows = db.run_proc(cur, "usp_Member_Delete", MemberID=member_id)
    if not rows or rows[0]["RowsAffected"] == 0:
        raise ApiError(404, "Member not found.")

def add_activity(cur, member_id, activity_type_id):
    known = {r["ActivityTypeID"] for r in db.run_proc(cur, "usp_ActivityType_Read")}
    if activity_type_id not in known:
        raise ApiError(400, "Unknown activity type.", {"activityTypeId": "Choose an existing activity type."})
    db.run_proc(cur, "usp_MemberActivity_Add", MemberID=member_id, ActivityTypeID=activity_type_id)

def remove_activity(cur, member_id, activity_type_id):
    rows = db.run_proc(cur, "usp_MemberActivity_Remove",
                       MemberID=member_id, ActivityTypeID=activity_type_id)
    if not rows or rows[0]["RowsAffected"] == 0:
        raise ApiError(404, "Activity preference not found.")
