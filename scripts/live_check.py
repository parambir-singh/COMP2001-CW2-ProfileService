"""Live endpoint check for the CW2 ProfileService.

Run this over the university VPN against the deployed API and database. It logs in with
two Table 2 accounts, checks success and failure cases for each endpoint group, creates one
test member, and deletes it again at the end.

Set these in the environment (never in code):
    BASE_URL           e.g. http://localhost:8000 or the deployed address
    GRACE_PASSWORD     password for grace@plymouth.ac.uk (Member)
    ADA_PASSWORD       password for ada@plymouth.ac.uk (Admin)

Usage:
    python scripts/live_check.py | tee live_check_output.txt

Exit code 0 means every check passed. Keep the output as evidence for the Evaluation section.
"""
import os
import sys
import uuid

import requests

BASE = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")
API = BASE + "/api/v1"
TIMEOUT = 20
results = []


def check(label, resp, expected):
    ok = resp.status_code == expected
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {label:<58} HTTP {resp.status_code} (expected {expected})")
    return resp


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def login(email, password):
    return requests.post(API + "/auth/login", json={"email": email, "password": password}, timeout=TIMEOUT)


def main():
    grace_pw = os.environ.get("GRACE_PASSWORD")
    ada_pw = os.environ.get("ADA_PASSWORD")
    if not grace_pw or not ada_pw:
        sys.exit("Set GRACE_PASSWORD and ADA_PASSWORD in the environment.")

    print(f"Target: {BASE}")
    check("health check", requests.get(BASE + "/health", timeout=TIMEOUT), 200)

    # Logins. Keep these to a few calls: the login endpoint is rate limited.
    check("login with wrong password", login("grace@plymouth.ac.uk", "definitely-wrong"), 401)
    grace = check("login Grace Hopper (Member)", login("grace@plymouth.ac.uk", grace_pw), 200)
    ada = check("login Ada Lovelace (Admin)", login("ada@plymouth.ac.uk", ada_pw), 200)
    if grace.status_code != 200 or ada.status_code != 200:
        print("\nLogin failed, so the remaining checks cannot run. Check the Authenticator contract in auth.py.")
        return finish()

    g = grace.json()
    a = ada.json()
    grace_h = auth_header(g["token"])
    ada_h = auth_header(a["token"])
    grace_id = g["memberId"]
    ada_id = a["memberId"]

    check("no token on a protected route", requests.get(API + "/members", timeout=TIMEOUT), 401)
    check("Member lists all profiles (must be refused)", requests.get(API + "/members", headers=grace_h, timeout=TIMEOUT), 403)
    check("Admin lists all profiles", requests.get(API + "/members", headers=ada_h, timeout=TIMEOUT), 200)
    check("Member reads own profile", requests.get(f"{API}/members/{grace_id}", headers=grace_h, timeout=TIMEOUT), 200)
    check("Member reads another profile (must be refused)", requests.get(f"{API}/members/{ada_id}", headers=grace_h, timeout=TIMEOUT), 403)
    check("Admin reads any profile", requests.get(f"{API}/members/{grace_id}", headers=ada_h, timeout=TIMEOUT), 200)

    types = check("lookup: activity types", requests.get(API + "/lookups/activity-types", headers=grace_h, timeout=TIMEOUT), 200).json()
    check("lookup: locations", requests.get(API + "/lookups/locations", headers=grace_h, timeout=TIMEOUT), 200)

    check("Member changes own email (must be refused)",
          requests.put(f"{API}/members/{grace_id}", headers=grace_h, timeout=TIMEOUT,
                       json={"username": "Grace Hopper", "email": "other@plymouth.ac.uk"}), 403)
    check("Member self-promotes to Admin (must be refused)",
          requests.put(f"{API}/members/{grace_id}", headers=grace_h, timeout=TIMEOUT,
                       json={"accountRole": "Admin"}), 403)

    # One throwaway member, created by the Admin and always removed at the end.
    suffix = uuid.uuid4().hex[:8]
    test_name = f"Live Check {suffix}"
    test_email = f"live.check.{suffix}@plymouth.ac.uk"
    test_id = None
    try:
        created = check("Admin creates a test member (Plymouth, UK)",
                        requests.post(API + "/members", headers=ada_h, timeout=TIMEOUT,
                                      json={"username": test_name, "email": test_email,
                                            "city": "Plymouth", "country": "UK"}), 201)
        test_id = created.json()["memberId"]
        check("Admin creates duplicate username (must be refused)",
              requests.post(API + "/members", headers=ada_h, timeout=TIMEOUT,
                            json={"username": test_name, "email": "dup." + test_email}), 409)
        check("Admin: city already used with another country (must be refused)",
              requests.post(API + "/members", headers=ada_h, timeout=TIMEOUT,
                            json={"username": f"Other {suffix}", "email": "other." + test_email,
                                  "city": "Plymouth", "country": "US"}), 409)
        check("Admin updates test member (username only)",
              requests.put(f"{API}/members/{test_id}", headers=ada_h, timeout=TIMEOUT,
                           json={"username": test_name + " Edited"}), 200)
        check("Admin adds an activity to test member",
              requests.post(f"{API}/members/{test_id}/activities", headers=ada_h, timeout=TIMEOUT,
                            json={"activityTypeId": types[0]["activityTypeId"]}), 201)
        check("Admin adds the same activity again (must be refused)",
              requests.post(f"{API}/members/{test_id}/activities", headers=ada_h, timeout=TIMEOUT,
                            json={"activityTypeId": types[0]["activityTypeId"]}), 409)
        check("Activity with unknown type id (must be refused)",
              requests.post(f"{API}/members/{test_id}/activities", headers=ada_h, timeout=TIMEOUT,
                            json={"activityTypeId": 999999}), 400)
        check("Admin removes the activity",
              requests.delete(f"{API}/members/{test_id}/activities/{types[0]['activityTypeId']}",
                              headers=ada_h, timeout=TIMEOUT), 204)
    finally:
        if test_id is not None:
            check("Admin deletes test member (cleanup)",
                  requests.delete(f"{API}/members/{test_id}", headers=ada_h, timeout=TIMEOUT), 204)
            check("Deleted test member is no longer found",
                  requests.get(f"{API}/members/{test_id}", headers=ada_h, timeout=TIMEOUT), 404)

    return finish()


def finish():
    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if results and passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
