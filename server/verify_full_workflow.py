import json
import urllib.request
from sqlalchemy import text
from database import engine

BASE = "http://localhost:5173/api"

def api_call(method, endpoint, data=None, token=None):
    url = f"{BASE}{endpoint}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            status = resp.status
            content = resp.read().decode("utf-8")
            return status, json.loads(content) if content else {}
    except urllib.error.HTTPError as e:
        status = e.code
        content = e.read().decode("utf-8")
        return status, json.loads(content) if content else {}

def query_db(sql, params=None):
    with engine.connect() as conn:
        res = conn.execute(text(sql), params or {})
        return [dict(row._mapping) for row in res.fetchall()]

results = []

def record(step_num, title, endpoint, http_status, response_summary, db_result, status_check):
    results.append({
        "step": step_num,
        "title": title,
        "endpoint": endpoint,
        "http_status": http_status,
        "response": response_summary,
        "database": db_result,
        "status": "PASS" if status_check else "FAIL"
    })

# --- STEP 1: RECIPIENT LOGIN ---
st, resp = api_call("POST", "/auth/login", {
    "email": "demo.recipient@hemogo.com",
    "password": "HemoGO_Recipient_2026!"
})
rec_token = resp.get("access_token")
record(1, "Recipient Login", "POST /api/auth/login", st, 
       f"Token received, User: {resp.get('user', {}).get('full_name')}", 
       f"User ID: {resp.get('user', {}).get('id')}", 
       st == 200 and rec_token is not None)

# --- STEP 2 & 3: CREATE O+ EMERGENCY REQUEST FOR 2 UNITS ---
# First get hospital
_, hosp_resp = api_call("GET", "/hospitals")
hosp_id = hosp_resp["hospitals"][0]["id"]
hosp_name = hosp_resp["hospitals"][0]["name"]

st, create_resp = api_call("POST", "/requests", {
    "hospital_id": hosp_id,
    "blood_group": "O_POSITIVE",
    "component_type": "WHOLE_BLOOD",
    "units_required": 2,
    "urgency": "CRITICAL",
    "medical_reason": "Emergency Trauma Surgery",
    "patient_latitude": 17.4156,
    "patient_longitude": 78.4124
}, token=rec_token)
created_req = create_resp.get("request", {})
req_id = created_req.get("id")
req_code = created_req.get("request_code")

record(2, "Create O+ Emergency Request", "POST /api/requests", st,
       f"Request ID: {req_id}, Code: {req_code}, Blood: {created_req.get('blood_group')}, Units: {created_req.get('units_required')}",
       f"Target Hospital ID: {hosp_id} ({hosp_name})",
       st == 200 and req_id is not None)

# --- STEP 4 & 5: VERIFY IN MYSQL & STATUS = PENDING_ADMIN ---
db_req = query_db("SELECT id, request_code, recipient_id, hospital_id, blood_group, units_required, urgency, status FROM blood_requests WHERE id = :id", {"id": req_id})
db_row = db_req[0] if db_req else {}
status_pending = db_row.get("status") == "PENDING_ADMIN"
record(4, "Verify Request in MySQL", "MySQL: blood_requests", "N/A",
       f"API returned status: {created_req.get('status')}",
       f"MySQL Row: id={db_row.get('id')}, code={db_row.get('request_code')}, status={db_row.get('status')}, units={db_row.get('units_required')}",
       len(db_req) == 1 and status_pending)

# --- STEP 6: LOGIN AS ADMIN ---
st, admin_resp = api_call("POST", "/auth/login", {
    "email": "demo.admin@hemogo.com",
    "password": "HemoGO_Admin_2026!"
})
admin_token = admin_resp.get("access_token")
record(6, "Admin Login", "POST /api/auth/login", st,
       f"Admin authenticated: {admin_resp.get('user', {}).get('full_name')}",
       f"Role: {admin_resp.get('user', {}).get('role')}",
       st == 200 and admin_token is not None)

# --- STEP 7: RETRIEVE REQUEST FROM BACKEND ---
st, get_req_resp = api_call("GET", f"/requests/{req_id}", token=admin_token)
retrieved = get_req_resp.get("request", {})
record(7, "Retrieve Request in Admin Queue", f"GET /api/requests/{req_id}", st,
       f"Retrieved Code: {retrieved.get('request_code')}, Current Status: {retrieved.get('status')}",
       f"Recipient Name: {retrieved.get('recipient_name')}",
       st == 200 and retrieved.get("id") == req_id)

# --- STEP 8 & 9: APPROVE REQUEST ---
st, appr_resp = api_call("POST", f"/requests/{req_id}/approve", {
    "remarks": "Urgency verified by Emergency Response Coordinator"
}, token=admin_token)
appr_req = appr_resp.get("request", {})
status_matching = appr_req.get("status") == "MATCHING"

# Check DB for request status and request_approvals record
db_appr = query_db("SELECT id, request_id, admin_id, decision, remarks, decided_at FROM request_approvals WHERE request_id = :req_id", {"req_id": req_id})
db_req_after = query_db("SELECT status, approved_at FROM blood_requests WHERE id = :id", {"id": req_id})
record(8, "Approve Request & Initiate Matching", f"POST /api/requests/{req_id}/approve", st,
       f"New Status: {appr_req.get('status')}, Matches Found: {appr_resp.get('matches_count')}",
       f"MySQL Status: {db_req_after[0]['status']}, Approvals row: decision={db_appr[0]['decision'] if db_appr else 'None'}",
       st == 200 and status_matching and len(db_appr) > 0)

# --- STEP 10: VERIFY MATCHING ENGINE CREATES DONOR_MATCHES RECORDS ---
db_matches = query_db("SELECT id, request_id, donor_id, priority_rank, match_score, distance_km, estimated_travel_minutes, status FROM donor_matches WHERE request_id = :req_id ORDER BY priority_rank", {"req_id": req_id})
matches_created = len(db_matches) > 0
match_summary_str = "; ".join([f"Rank {m['priority_rank']}: Donor #{m['donor_id']} (Score: {m['match_score']}, {m['distance_km']} km, Status: {m['status']})" for m in db_matches[:3]])
record(10, "Verify Matching Records in MySQL", "MySQL: donor_matches", "N/A",
       f"Matching engine returned {len(appr_resp.get('matches', []))} matches",
       f"MySQL donor_matches count: {len(db_matches)} rows. Top matches: {match_summary_str}",
       matches_created)

# --- STEP 11: LOGIN AS DONOR ---
st, donor_resp = api_call("POST", "/auth/login", {
    "email": "demo.donor@hemogo.com",
    "password": "HemoGO_Donor_2026!"
})
donor_token = donor_resp.get("access_token")
donor_id = donor_resp.get("user", {}).get("id")
record(11, "Donor Login", "POST /api/auth/login", st,
       f"Donor authenticated: {donor_resp.get('user', {}).get('full_name')}",
       f"User ID: {donor_id}, Role: {donor_resp.get('user', {}).get('role')}",
       st == 200 and donor_token is not None)

# --- STEP 12: GET /api/donor/matches RETURNS ACTUAL MATCH ---
st, donor_matches_resp = api_call("GET", "/donor/matches", token=donor_token)
matches_list = donor_matches_resp.get("matches", [])
target_donor_match = next((m for m in matches_list if m["request_id"] == req_id), None)
record(12, "Donor Retrieves Matched Alert", "GET /api/donor/matches", st,
       f"Total Matches: {len(matches_list)}, Found Target Request {req_code}: {target_donor_match is not None}",
       f"Match Details: Match ID {target_donor_match.get('match_id') if target_donor_match else 'None'}, Hospital: {target_donor_match.get('hospital_name') if target_donor_match else 'None'}, Distance: {target_donor_match.get('distance_km') if target_donor_match else 'None'} km",
       st == 200 and target_donor_match is not None)

# --- STEP 13: VERIFY DONOR AVAILABILITY FROM DATABASE ---
st, avail_resp = api_call("GET", "/donor/availability", token=donor_token)
db_avail = query_db("SELECT donor_id, is_available, dnd_enabled FROM donor_availability WHERE donor_id = (SELECT id FROM donor_profiles WHERE user_id = :uid)", {"uid": donor_id})
record(13, "Verify Donor Availability from DB", "GET /api/donor/availability", st,
       f"API is_available: {avail_resp.get('availability', {}).get('is_available')}, dnd_enabled: {avail_resp.get('availability', {}).get('dnd_enabled')}",
       f"MySQL Row: is_available={db_avail[0]['is_available'] if db_avail else 'None'}, dnd={db_avail[0]['dnd_enabled'] if db_avail else 'None'}",
       st == 200 and len(db_avail) > 0 and avail_resp.get('availability', {}).get('is_available') == bool(db_avail[0]['is_available']))

# --- STEP 14 & 15: ACCEPT MATCH & VERIFY PERSISTENCE ---
target_match_id = target_donor_match["match_id"]
st, resp_accept = api_call("POST", f"/donor/matches/{target_match_id}/respond", {
    "response": "ACCEPTED",
    "reason": "En route to hospital blood bank"
}, token=donor_token)

# Check MySQL for donor_responses and updated donor_matches and blood_requests
db_resp_record = query_db("SELECT id, match_id, donor_id, response, reason, responded_at FROM donor_responses WHERE match_id = :mid", {"mid": target_match_id})
db_match_updated = query_db("SELECT status, assigned_at FROM donor_matches WHERE id = :mid", {"mid": target_match_id})
db_req_assigned = query_db("SELECT status FROM blood_requests WHERE id = :rid", {"rid": req_id})

accepted_persisted = (
    len(db_resp_record) > 0 and 
    db_resp_record[0]["response"] == "ACCEPTED" and
    db_match_updated[0]["status"] == "ACCEPTED" and
    db_req_assigned[0]["status"] == "DONOR_ASSIGNED"
)
record(14, "Donor Accepts Match", f"POST /api/donor/matches/{target_match_id}/respond", st,
       f"API Message: {resp_accept.get('message')}, Match Status: {resp_accept.get('match_status')}, Request Status: {resp_accept.get('request_status')}",
       f"MySQL donor_responses: response={db_resp_record[0]['response']}, reason='{db_resp_record[0]['reason']}' | donor_matches.status={db_match_updated[0]['status']} | blood_requests.status={db_req_assigned[0]['status']}",
       st == 200 and accepted_persisted)

# --- STEP 16 & 17: RELOAD RECIPIENT DASHBOARD & VERIFY DONOR_ASSIGNED ---
st, rec_check_resp = api_call("GET", f"/requests/{req_id}", token=rec_token)
rec_req_data = rec_check_resp.get("request", {})
assigned_donor = rec_req_data.get("assigned_donor")
record(16, "Recipient Dashboard Reloads Assigned Status", f"GET /api/requests/{req_id}", st,
       f"Request Status: {rec_req_data.get('status')}, Assigned Donor: {assigned_donor.get('name') if assigned_donor else 'None'}",
       f"Assigned Donor Contact: {assigned_donor.get('phone') if assigned_donor else 'None'}, Distance: {assigned_donor.get('distance_km') if assigned_donor else 'None'} km",
       st == 200 and rec_req_data.get("status") == "DONOR_ASSIGNED" and assigned_donor is not None)

# --- STEP 18: DIRECT MYSQL INTEGRITY VERIFICATION ---
db_final = query_db("""
    SELECT 
        r.id AS request_id,
        r.request_code,
        r.status AS request_status,
        h.name AS hospital_name,
        u_rec.full_name AS recipient_name,
        m.status AS match_status,
        m.match_score,
        u_don.full_name AS donor_name,
        resp.response AS donor_response
    FROM blood_requests r
    JOIN hospitals h ON r.hospital_id = h.id
    JOIN users u_rec ON r.recipient_id = u_rec.id
    JOIN donor_matches m ON m.request_id = r.id AND m.status = 'ACCEPTED'
    JOIN donor_profiles dp ON m.donor_id = dp.id
    JOIN users u_don ON dp.user_id = u_don.id
    LEFT JOIN donor_responses resp ON resp.match_id = m.id
    WHERE r.id = :rid
""", {"rid": req_id})

db_consistent = (
    len(db_final) == 1 and 
    db_final[0]["request_status"] == "DONOR_ASSIGNED" and
    db_final[0]["match_status"] == "ACCEPTED" and
    db_final[0]["donor_response"] == "ACCEPTED"
)
record(18, "Direct MySQL Relationship & Status Check", "MySQL: Relational Join Query", "N/A",
       "Validated foreign keys and multi-table status consistency",
       f"Joined Record: Request {db_final[0]['request_code']} ({db_final[0]['request_status']}) -> Hospital: {db_final[0]['hospital_name']} | Recipient: {db_final[0]['recipient_name']} | Donor: {db_final[0]['donor_name']} ({db_final[0]['donor_response']})" if db_final else "No row",
       db_consistent)

print(json.dumps(results, indent=2))
