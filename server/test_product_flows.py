"""
HemoGO Product Completeness Pass - End-to-End Automated Test Suite

Covers:
- Flow A: Recipient Lifecycle (Registration, Profile edit, Request creation, Admin Approval, Match Generation, Donor Acceptance, Completion, Notifications)
- Flow B: Donor Lifecycle (Registration, Auto-provisioning of profiles/availability/locations, Profile edit, Standby & DND toggles, Settings, Notification read)
- Flow C: Admin Rejection Lifecycle (Request creation, Admin Rejection with mandatory clinical remarks, Persistence, Recipient notification)
"""

import time
import json
import urllib.request
import urllib.error
from sqlalchemy import text
from database import engine

BASE = "http://127.0.0.1:8000/api"

def api_call(method, endpoint, data=None, token=None):
    url = f"{BASE}{endpoint}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            status = resp.status
            content = resp.read().decode("utf-8")
            try:
                return status, json.loads(content) if content else {}
            except Exception:
                return status, {"raw": content}
    except urllib.error.HTTPError as e:
        status = e.code
        content = e.read().decode("utf-8")
        try:
            return status, json.loads(content) if content else {}
        except Exception:
            return status, {"raw": content}

def query_db(sql, params=None):
    with engine.connect() as conn:
        res = conn.execute(text(sql), params or {})
        return [dict(row._mapping) for row in res.fetchall()]

results = []

def record(flow, step_num, title, passed, details=""):
    results.append({
        "flow": flow,
        "step": step_num,
        "title": title,
        "passed": passed,
        "details": details
    })
    status_str = "PASS" if passed else "FAIL"
    print(f"[{flow} - Step {step_num}] {status_str}: {title} | {details}")

def run_flow_a():
    print("\n=======================================================")
    print("RUNNING FLOW A: RECIPIENT END-TO-END LIFECYCLE")
    print("=======================================================")
    ts = int(time.time())
    email = f"recipient.test.{ts}@hemogo.com"
    password = "Test_Recipient_Pass_2026!"
    phone = f"98765{str(ts)[-5:]}"
    
    # 1. Registration
    st, resp = api_call("POST", "/auth/register", {
        "full_name": "Ayesha Khan",
        "email": email,
        "phone": phone,
        "password": password,
        "role": "RECIPIENT",
        "blood_group": "O_POSITIVE",
        "gender": "FEMALE",
        "date_of_birth": "1997-04-12",
        "emergency_contact_name": "Dr. Tariq Khan",
        "emergency_contact_phone": "9811223344"
    })
    rec_id = resp.get("id") or resp.get("user", {}).get("id")
    record("Flow A", 1, "Register New Recipient", st in (200, 201) and rec_id is not None, f"ID: {rec_id}, Email: {email}")

    # 2. Login
    st, resp = api_call("POST", "/auth/login", {
        "email": email,
        "password": password
    })
    token = resp.get("access_token")
    rec_id = resp.get("user", {}).get("id", rec_id)
    record("Flow A", 2, "Login as New Recipient", st == 200 and token is not None, f"Token obtained for user {rec_id}")

    # 3. User Profile Fetch & Edit
    st, prof_resp = api_call("GET", "/users/profile", token=token)
    prof_ok = st == 200 and prof_resp.get("profile", {}).get("email") == email
    record("Flow A", 3, "Fetch User Profile", prof_ok, f"Name: {prof_resp.get('profile', {}).get('full_name')}")

    new_phone = f"98765{str(ts + 10)[-5:]}"
    st, edit_resp = api_call("PUT", "/users/profile", {
        "phone": new_phone,
        "emergency_contact_name": "Dr. Tariq Khan (Primary Kin)",
        "emergency_contact_phone": "9811229999"
    }, token=token)
    edit_ok = st == 200 and edit_resp.get("success") is True
    # Verify in DB
    db_rec_prof = query_db("SELECT * FROM recipient_profiles WHERE user_id = :uid", {"uid": rec_id})
    db_ok = len(db_rec_prof) > 0 and db_rec_prof[0]["emergency_contact_name"] == "Dr. Tariq Khan (Primary Kin)"
    record("Flow A", 4, "Edit Recipient Profile & Verify MySQL", edit_ok and db_ok, f"Emergency Kin: {db_rec_prof[0]['emergency_contact_name'] if db_rec_prof else 'None'}")

    # 4. Create Emergency Request
    _, hosp_resp = api_call("GET", "/hospitals")
    hosp = hosp_resp["hospitals"][0]
    st, req_resp = api_call("POST", "/requests", {
        "hospital_id": hosp["id"],
        "blood_group": "O_POSITIVE",
        "component_type": "WHOLE_BLOOD",
        "units_required": 2,
        "urgency": "CRITICAL",
        "medical_reason": "Acute Trauma Surgery",
        "patient_latitude": hosp["latitude"],
        "patient_longitude": hosp["longitude"]
    }, token=token)
    req_obj = req_resp.get("request", {})
    req_id = req_obj.get("id")
    req_code = req_obj.get("request_code")
    req_status = req_obj.get("status")
    record("Flow A", 5, "Create O+ Emergency Request", st == 200 and req_status == "PENDING_ADMIN", f"Code: {req_code}, Status: {req_status}")

    # 5. Check Notifications for Request Creation
    db_notifs = query_db("SELECT * FROM notifications WHERE user_id = :uid", {"uid": rec_id})
    has_create_notif = any(n["type"] == "BLOOD_REQUEST" for n in db_notifs)
    record("Flow A", 6, "Verify Recipient Notification in MySQL", has_create_notif, f"Found {len(db_notifs)} notifications for recipient")

    # 6. Admin Approval
    st, admin_login = api_call("POST", "/auth/login", {
        "email": "demo.admin@hemogo.com",
        "password": "HemoGO_Admin_2026!"
    })
    admin_token = admin_login.get("access_token")
    st, approve_resp = api_call("POST", f"/requests/{req_id}/approve", {
        "verification_notes": "Clinical authenticity verified with hospital chief resident."
    }, token=admin_token)
    appr_status = approve_resp.get("request", {}).get("status")
    matches_count = approve_resp.get("matches_count", 0)
    record("Flow A", 7, "Admin Approves Request & Triggers Matching", st == 200 and appr_status == "MATCHING" and matches_count > 0, f"Status: {appr_status}, Generated {matches_count} donor matches")

    # 7. Donor Accepts Match
    st, donor_login = api_call("POST", "/auth/login", {
        "email": "demo.donor@hemogo.com",
        "password": "HemoGO_Donor_2026!"
    })
    donor_token = donor_login.get("access_token")
    donor_user_id = donor_login.get("user", {}).get("id")

    # Find match for this donor
    st, matches_resp = api_call("GET", "/donor/matches", token=donor_token)
    target_match = next((m for m in matches_resp.get("matches", []) if m["request_id"] == req_id), None)
    match_found = target_match is not None
    record("Flow A", 8, "Donor Receives Dispatched Alert", match_found, f"Target Match ID: {target_match['match_id'] if target_match else 'None'}")

    if target_match:
        st, accept_resp = api_call("POST", f"/donor/matches/{target_match['match_id']}/respond", {
            "response": "ACCEPTED"
        }, token=donor_token)
        # Verify request is now DONOR_ASSIGNED
        db_req_row = query_db("SELECT status FROM blood_requests WHERE id = :id", {"id": req_id})
        assigned_ok = len(db_req_row) > 0 and db_req_row[0]["status"] == "DONOR_ASSIGNED"
        record("Flow A", 9, "Donor Accepts Match -> Request Becomes DONOR_ASSIGNED", assigned_ok, f"MySQL Status: {db_req_row[0]['status']}")

    # 8. Complete Request
    st, comp_resp = api_call("POST", f"/requests/{req_id}/complete", token=admin_token)
    comp_status = comp_resp.get("request", {}).get("status")
    db_final = query_db("SELECT status FROM blood_requests WHERE id = :id", {"id": req_id})
    final_ok = len(db_final) > 0 and db_final[0]["status"] == "COMPLETED"
    record("Flow A", 10, "Complete Request Lifecycle & Verify MySQL", st == 200 and final_ok, f"Final Status: {comp_status}")


def run_flow_b():
    print("\n=======================================================")
    print("RUNNING FLOW B: DONOR REGISTRATION & CLINICAL PROFILE")
    print("=======================================================")
    ts = int(time.time())
    email = f"donor.test.{ts}@hemogo.com"
    password = "Test_Donor_Pass_2026!"
    phone = f"98765{str(ts)[-5:]}"

    # 1. Registration
    st, resp = api_call("POST", "/auth/register", {
        "full_name": "Vikram Patel",
        "email": email,
        "phone": phone,
        "password": password,
        "role": "DONOR",
        "blood_group": "B_POSITIVE",
        "gender": "MALE",
        "date_of_birth": "1995-08-20"
    })
    donor_id = resp.get("id") or resp.get("user", {}).get("id")
    record("Flow B", 1, "Register New Donor with Clinical Info", st in (200, 201) and donor_id is not None, f"ID: {donor_id}, Blood: B+")

    # 2. Check Database Auto-provisioning
    db_dp = query_db("SELECT * FROM donor_profiles WHERE user_id = :uid", {"uid": donor_id})
    dp_id = db_dp[0]["id"] if db_dp else None
    db_da = query_db("SELECT * FROM donor_availability WHERE donor_id = :did", {"did": dp_id})
    db_dl = query_db("SELECT * FROM donor_locations WHERE donor_id = :did", {"did": dp_id})
    auto_ok = len(db_dp) > 0 and len(db_da) > 0 and len(db_dl) > 0
    details = f"Profile: {len(db_dp)}, Avail: is_avail={db_da[0]['is_available'] if db_da else 'N/A'}, Loc: {len(db_dl)}"
    record("Flow B", 2, "Verify MySQL Auto-Provisioning (Profiles, Availability, Location)", auto_ok, details)

    # 3. Login as New Donor
    st, resp = api_call("POST", "/auth/login", {
        "email": email,
        "password": password
    })
    token = resp.get("access_token")
    record("Flow B", 3, "Login as New Donor", st == 200 and token is not None, f"Authenticated as {email}")

    # 4. Fetch & Update Donor Profile
    st, prof_resp = api_call("GET", "/donor/profile", token=token)
    prof_data = prof_resp.get("profile", {})
    bg_match = prof_data.get("blood_group") == "B_POSITIVE"
    record("Flow B", 4, "Fetch Donor Clinical Profile", st == 200 and bg_match, f"Blood Group: {prof_data.get('blood_group')}")

    donor_new_phone = f"98765{str(ts + 20)[-5:]}"
    st, edit_resp = api_call("PUT", "/donor/profile", {
        "phone": donor_new_phone,
        "latitude": 17.4300,
        "longitude": 78.4200
    }, token=token)
    db_dl_new = query_db("SELECT latitude, longitude FROM donor_locations WHERE donor_id = :did", {"did": dp_id})
    loc_updated = len(db_dl_new) > 0 and float(db_dl_new[0]["latitude"]) == 17.4300
    record("Flow B", 5, "Update Donor Profile & GPS Location in MySQL", st == 200 and loc_updated, f"New Lat/Lng: {db_dl_new[0] if db_dl_new else 'N/A'}")

    # 5. Toggle Availability (Standby)
    st, avail_resp = api_call("PUT", "/donor/availability", {
        "is_available": False
    }, token=token)
    db_da_off = query_db("SELECT is_available, dnd_enabled FROM donor_availability WHERE donor_id = :did", {"did": dp_id})
    avail_off = len(db_da_off) > 0 and db_da_off[0]["is_available"] == 0
    record("Flow B", 6, "Toggle Standby Availability to OFF in MySQL", avail_off, f"is_available in MySQL: {db_da_off[0]['is_available'] if db_da_off else 'N/A'}")

    # 6. Toggle DND
    st, dnd_resp = api_call("PUT", "/donor/availability", {
        "dnd_enabled": True
    }, token=token)
    db_da_dnd = query_db("SELECT is_available, dnd_enabled FROM donor_availability WHERE donor_id = :did", {"did": dp_id})
    dnd_on = len(db_da_dnd) > 0 and db_da_dnd[0]["dnd_enabled"] == 1
    record("Flow B", 7, "Toggle Do Not Disturb (DND) to ON in MySQL", dnd_on, f"dnd_enabled in MySQL: {db_da_dnd[0]['dnd_enabled'] if db_da_dnd else 'N/A'}")

    # 7. Update Settings
    st, set_resp = api_call("PUT", "/users/settings", {
        "notify_sms": True,
        "notify_email": True,
        "notify_push": True,
        "max_travel_radius_km": 25,
        "auto_dnd_night": True
    }, token=token)
    record("Flow B", 8, "Update User Alert Settings", st == 200 and set_resp.get("success") is True, "Settings saved successfully")

    # 8. Notifications & Mark All Read
    st, notif_resp = api_call("GET", "/notifications", token=token)
    notifs = notif_resp.get("notifications", [])
    unread_before = notif_resp.get("unread_count", 0)
    record("Flow B", 9, "Fetch Notifications for Donor", st == 200 and len(notifs) > 0, f"Found {len(notifs)} notifications, {unread_before} unread")

    st, read_resp = api_call("PUT", "/notifications/read-all", token=token)
    st, notif_resp_after = api_call("GET", "/notifications", token=token)
    all_read = notif_resp_after.get("unread_count", 0) == 0
    record("Flow B", 10, "Mark All Notifications as Read in MySQL", all_read, f"Unread count after: {notif_resp_after.get('unread_count')}")


def run_flow_c():
    print("\n=======================================================")
    print("RUNNING FLOW C: ADMIN REJECTION WITH REMARKS")
    print("=======================================================")
    # 1. Recipient creates a request
    st, rec_login = api_call("POST", "/auth/login", {
        "email": "demo.recipient@hemogo.com",
        "password": "HemoGO_Recipient_2026!"
    })
    rec_token = rec_login.get("access_token")
    rec_uid = rec_login.get("user", {}).get("id")

    _, hosp_resp = api_call("GET", "/hospitals")
    hosp = hosp_resp["hospitals"][0]
    st, req_resp = api_call("POST", "/requests", {
        "hospital_id": hosp["id"],
        "blood_group": "AB_POSITIVE",
        "component_type": "WHOLE_BLOOD",
        "units_required": 1,
        "urgency": "GENERAL",
        "medical_reason": "Scheduled Elective Procedure",
        "patient_latitude": hosp["latitude"],
        "patient_longitude": hosp["longitude"]
    }, token=rec_token)
    req_id = req_resp.get("request", {}).get("id")
    req_code = req_resp.get("request", {}).get("request_code")
    record("Flow C", 1, "Recipient Creates AB+ General Request", st == 200 and req_id is not None, f"Code: {req_code}")

    # 2. Admin logs in
    st, admin_login = api_call("POST", "/auth/login", {
        "email": "demo.admin@hemogo.com",
        "password": "HemoGO_Admin_2026!"
    })
    admin_token = admin_login.get("access_token")

    # 3. Admin rejects request with mandatory remarks
    remarks = "Clinical review note: Hospital blood bank reports elective reserve stock is already allocated. No emergency dispatch required."
    st, rej_resp = api_call("POST", f"/requests/{req_id}/reject", {
        "reason": remarks
    }, token=admin_token)
    rej_status = rej_resp.get("request", {}).get("status")

    # 4. Verify in MySQL
    db_row = query_db("SELECT status, admin_notes FROM blood_requests WHERE id = :id", {"id": req_id})
    persisted_ok = len(db_row) > 0 and db_row[0]["status"] == "REJECTED" and db_row[0]["admin_notes"] == remarks
    record("Flow C", 2, "Admin Rejects Request with Mandatory Remarks", st == 200 and rej_status == "REJECTED", f"API Status: {rej_status}")
    record("Flow C", 3, "Verify Rejection & Admin Remarks in MySQL", persisted_ok, f"MySQL admin_notes: {db_row[0]['admin_notes'][:60]}...")

    # 5. Verify Recipient received notification
    db_notifs = query_db("SELECT * FROM notifications WHERE user_id = :uid ORDER BY id DESC LIMIT 5", {"uid": rec_uid})
    rej_notif = next((n for n in db_notifs if "rejected" in n["title"].lower() or "rejected" in n["message"].lower()), None)
    record("Flow C", 4, "Recipient Receives Rejection Notification with Reason", rej_notif is not None, f"Notif Message: {rej_notif['message'][:70] if rej_notif else 'None'}")


if __name__ == "__main__":
    print("Starting HemoGO Product Completeness Verification Suite...")
    run_flow_a()
    run_flow_b()
    run_flow_c()

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed

    print("\n=======================================================")
    print(f"VERIFICATION RESULTS: {passed}/{total} TESTS PASSED ({failed} FAILED)")
    print("=======================================================")

    if failed > 0:
        print("FAILED TESTS:")
        for r in results:
            if not r["passed"]:
                print(f" - [{r['flow']} Step {r['step']}] {r['title']}: {r['details']}")
        exit(1)
    else:
        print("ALL FLOWS VERIFIED 100% SUCCESSFUL AGAINST LIVE SERVER & MYSQL!")
        exit(0)
