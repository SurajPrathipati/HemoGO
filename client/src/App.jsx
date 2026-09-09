import { useState } from "react";
import "./App.css";

const donors = [
  {
    id: 1,
    name: "Rahul Kumar",
    blood: "O+",
    distance: "2.4 km",
    score: 96,
    status: "Available Now",
    lastDonation: "4 months ago",
  },
  {
    id: 2,
    name: "Arjun Reddy",
    blood: "O+",
    distance: "4.1 km",
    score: 91,
    status: "Available Now",
    lastDonation: "5 months ago",
  },
  {
    id: 3,
    name: "Priya Sharma",
    blood: "O+",
    distance: "5.7 km",
    score: 87,
    status: "Available Now",
    lastDonation: "6 months ago",
  },
];

function App() {
  const [screen, setScreen] = useState("dashboard");
  const [request, setRequest] = useState({
    bloodGroup: "O+",
    units: "2",
    hospital: "Apollo Hospital",
    location: "Hyderabad",
    urgency: "CRITICAL",
  });

  const [selectedDonor, setSelectedDonor] = useState(null);

  const startRequest = () => {
    setScreen("request");
  };

  const findDonors = () => {
    setScreen("matches");
  };

  const selectDonor = (donor) => {
    setSelectedDonor(donor);
    setScreen("confirmation");
  };

  const confirmRequest = () => {
    setScreen("success");
  };

  const resetDemo = () => {
    setSelectedDonor(null);
    setScreen("dashboard");
  };

  return (
    <div className="app">
      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🩸</div>
          <div>
            <h1>HemoGO</h1>
            <span>Emergency Response</span>
          </div>
        </div>

        <nav>
          <button
            className={screen === "dashboard" ? "nav-item active" : "nav-item"}
            onClick={() => setScreen("dashboard")}
          >
            <span>⌂</span>
            Dashboard
          </button>

          <button
            className={
              screen === "request" || screen === "matches"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => setScreen("request")}
          >
            <span>🚨</span>
            Emergency Request
          </button>

          <button className="nav-item">
            <span>👥</span>
            Donors
          </button>

          <button className="nav-item">
            <span>🏥</span>
            Hospitals
          </button>

          <button className="nav-item">
            <span>🔔</span>
            Notifications
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot"></span>
            System Online
          </div>

          <div className="profile">
            <div className="avatar">A</div>
            <div>
              <strong>Admin</strong>
              <small>HemoGO Network</small>
            </div>
          </div>
        </div>
      </aside>

      {/* MAIN */}
      <main className="main">
        <header className="topbar">
          <div>
            <p className="breadcrumb">HemoGO / Emergency Response</p>
            <h2>
              {screen === "dashboard" && "Emergency Response Dashboard"}
              {screen === "request" && "Create Emergency Request"}
              {screen === "matches" && "Intelligent Donor Matching"}
              {screen === "confirmation" && "Confirm Donor Request"}
              {screen === "success" && "Request Fulfilled"}
            </h2>
          </div>

          <div className="topbar-right">
            <div className="live-indicator">
              <span></span>
              LIVE
            </div>
            <div className="notification">🔔</div>
          </div>
        </header>

        {/* DASHBOARD */}
        {screen === "dashboard" && (
          <section className="content">
            <div className="hero">
              <div>
                <span className="eyebrow">INTELLIGENT BLOOD RESPONSE</span>
                <h3>Every second matters.</h3>
                <p>
                  Connect emergency patients with compatible, available blood
                  donors faster.
                </p>

                <button className="primary-btn" onClick={startRequest}>
                  🚨 Create Emergency Request
                </button>
              </div>

              <div className="hero-blood">
                <div className="blood-drop">🩸</div>
                <strong>128</strong>
                <span>Donors Available</span>
              </div>
            </div>

            <div className="stats">
              <div className="stat-card">
                <div className="stat-icon red">🚨</div>
                <div>
                  <span>Active Requests</span>
                  <strong>02</strong>
                  <small>1 critical</small>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon green">✓</div>
                <div>
                  <span>Available Donors</span>
                  <strong>128</strong>
                  <small>+12 today</small>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon blue">♥</div>
                <div>
                  <span>Lives Supported</span>
                  <strong>1,284</strong>
                  <small>This year</small>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon purple">⚡</div>
                <div>
                  <span>Avg. Response</span>
                  <strong>8 min</strong>
                  <small>18% faster</small>
                </div>
              </div>
            </div>

            <div className="dashboard-grid">
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">ACTIVE EMERGENCIES</span>
                    <h3>Blood Requests</h3>
                  </div>
                  <span className="count-badge">2 Active</span>
                </div>

                <div className="request-row critical-row">
                  <div className="blood-circle">O+</div>
                  <div className="request-info">
                    <strong>Emergency Blood Request</strong>
                    <span>Apollo Hospital • Hyderabad</span>
                  </div>
                  <div className="urgency critical">CRITICAL</div>
                  <span className="request-time">2 min ago</span>
                </div>

                <div className="request-row">
                  <div className="blood-circle">B+</div>
                  <div className="request-info">
                    <strong>Blood Requirement</strong>
                    <span>Care Hospital • Hyderabad</span>
                  </div>
                  <div className="urgency high">HIGH</div>
                  <span className="request-time">18 min ago</span>
                </div>
              </div>

              <div className="panel intelligence">
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">MATCHING ENGINE</span>
                    <h3>System Intelligence</h3>
                  </div>
                  <span className="ai-badge">AI</span>
                </div>

                <div className="engine-item">
                  <span>✓</span>
                  Blood group compatibility
                </div>
                <div className="engine-item">
                  <span>✓</span>
                  Donor availability
                </div>
                <div className="engine-item">
                  <span>✓</span>
                  Eligibility verification
                </div>
                <div className="engine-item">
                  <span>✓</span>
                  Location-based matching
                </div>

                <div className="engine-score">
                  <span>Current network efficiency</span>
                  <strong>94%</strong>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* REQUEST */}
        {screen === "request" && (
          <section className="content narrow">
            <div className="form-card">
              <div className="form-title">
                <span className="eyebrow">STEP 1 OF 3</span>
                <h3>Emergency Blood Requirement</h3>
                <p>
                  Enter the patient's blood requirement. HemoGO will identify
                  compatible donors.
                </p>
              </div>

              <div className="form-grid">
                <label>
                  Blood Group
                  <select
                    value={request.bloodGroup}
                    onChange={(e) =>
                      setRequest({
                        ...request,
                        bloodGroup: e.target.value,
                      })
                    }
                  >
                    <option>O+</option>
                    <option>O-</option>
                    <option>A+</option>
                    <option>A-</option>
                    <option>B+</option>
                    <option>B-</option>
                    <option>AB+</option>
                    <option>AB-</option>
                  </select>
                </label>

                <label>
                  Units Required
                  <input
                    type="number"
                    min="1"
                    value={request.units}
                    onChange={(e) =>
                      setRequest({
                        ...request,
                        units: e.target.value,
                      })
                    }
                  />
                </label>

                <label className="full">
                  Hospital
                  <input
                    value={request.hospital}
                    onChange={(e) =>
                      setRequest({
                        ...request,
                        hospital: e.target.value,
                      })
                    }
                  />
                </label>

                <label className="full">
                  Location
                  <input
                    value={request.location}
                    onChange={(e) =>
                      setRequest({
                        ...request,
                        location: e.target.value,
                      })
                    }
                  />
                </label>

                <div className="full">
                  <span className="label">Urgency Level</span>

                  <div className="urgency-options">
                    <button
                      className={
                        request.urgency === "CRITICAL"
                          ? "urgency-option selected-critical"
                          : "urgency-option"
                      }
                      onClick={() =>
                        setRequest({ ...request, urgency: "CRITICAL" })
                      }
                    >
                      <strong>🔴 Critical</strong>
                      <small>Immediate requirement</small>
                    </button>

                    <button
                      className={
                        request.urgency === "HIGH"
                          ? "urgency-option selected-high"
                          : "urgency-option"
                      }
                      onClick={() =>
                        setRequest({ ...request, urgency: "HIGH" })
                      }
                    >
                      <strong>🟠 High</strong>
                      <small>Required urgently</small>
                    </button>
                  </div>
                </div>
              </div>

              <div className="form-footer">
                <button className="secondary-btn" onClick={() => setScreen("dashboard")}>
                  Cancel
                </button>

                <button className="primary-btn" onClick={findDonors}>
                  Find Compatible Donors →
                </button>
              </div>
            </div>
          </section>
        )}

        {/* MATCHES */}
        {screen === "matches" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">STEP 2 OF 3 • MATCHING COMPLETE</span>
                <h3>3 Compatible Donors Found</h3>
                <p>
                  HemoGO ranked available donors based on compatibility,
                  availability, eligibility and distance.
                </p>
              </div>

              <div className="match-blood">
                <span>Required</span>
                <strong>
                  {request.units} × {request.bloodGroup}
                </strong>
              </div>
            </div>

            <div className="matching-banner">
              <div className="matching-pulse">✦</div>
              <div>
                <strong>Intelligent Matching Active</strong>
                <span>
                  Compatibility + eligibility + location + availability
                </span>
              </div>
              <div className="match-time">&lt; 1 sec</div>
            </div>

            <div className="donor-grid">
              {donors.map((donor, index) => (
                <div className="donor-card" key={donor.id}>
                  <div className="donor-top">
                    <div className="donor-avatar">
                      {donor.name.charAt(0)}
                    </div>

                    <div className="donor-name">
                      <strong>{donor.name}</strong>
                      <span>Verified Donor</span>
                    </div>

                    <div className="score">
                      <strong>{donor.score}%</strong>
                      <span>Match</span>
                    </div>
                  </div>

                  <div className="donor-blood">
                    <div>
                      <span>Blood Group</span>
                      <strong>{donor.blood}</strong>
                    </div>

                    <div>
                      <span>Distance</span>
                      <strong>📍 {donor.distance}</strong>
                    </div>
                  </div>

                  <div className="donor-checks">
                    <span>✓ Eligible</span>
                    <span>✓ Available</span>
                    <span>✓ Verified</span>
                  </div>

                  <div className="donor-footer">
                    <span>Last donation: {donor.lastDonation}</span>

                    <button
                      className="select-btn"
                      onClick={() => selectDonor(donor)}
                    >
                      Select Donor
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <button className="back-btn" onClick={() => setScreen("request")}>
              ← Modify Request
            </button>
          </section>
        )}

        {/* CONFIRMATION */}
        {screen === "confirmation" && selectedDonor && (
          <section className="content narrow">
            <div className="confirmation-card">
              <div className="confirm-icon">📲</div>

              <span className="eyebrow">STEP 3 OF 3</span>
              <h3>Send Emergency Request?</h3>
              <p>
                HemoGO will send an emergency notification to the selected
                donor.
              </p>

              <div className="selected-donor">
                <div className="donor-avatar large">
                  {selectedDonor.name.charAt(0)}
                </div>

                <div>
                  <strong>{selectedDonor.name}</strong>
                  <span>
                    {selectedDonor.blood} • {selectedDonor.distance}
                  </span>
                </div>

                <div className="score big-score">
                  {selectedDonor.score}%
                </div>
              </div>

              <div className="request-details">
                <div>
                  <span>Hospital</span>
                  <strong>{request.hospital}</strong>
                </div>

                <div>
                  <span>Blood Required</span>
                  <strong>
                    {request.units} × {request.bloodGroup}
                  </strong>
                </div>

                <div>
                  <span>Urgency</span>
                  <strong className="red-text">{request.urgency}</strong>
                </div>
              </div>

              <div className="form-footer center">
                <button
                  className="secondary-btn"
                  onClick={() => setScreen("matches")}
                >
                  Back
                </button>

                <button className="primary-btn" onClick={confirmRequest}>
                  📲 Send Emergency Request
                </button>
              </div>
            </div>
          </section>
        )}

        {/* SUCCESS */}
        {screen === "success" && selectedDonor && (
          <section className="content narrow">
            <div className="success-card">
              <div className="success-check">✓</div>

              <span className="eyebrow">EMERGENCY RESPONSE COMPLETE</span>

              <h3>Request Accepted!</h3>

              <p>
                The donor has accepted the emergency blood request. The
                hospital has been notified.
              </p>

              <div className="success-donor">
                <div className="donor-avatar large">
                  {selectedDonor.name.charAt(0)}
                </div>

                <div>
                  <strong>{selectedDonor.name}</strong>
                  <span>
                    {selectedDonor.blood} • {selectedDonor.distance} away
                  </span>
                </div>

                <span className="accepted">ACCEPTED</span>
              </div>

              <div className="timeline">
                <div className="timeline-item complete">
                  <span>✓</span>
                  <div>
                    <strong>Emergency request created</strong>
                    <small>Just now</small>
                  </div>
                </div>

                <div className="timeline-item complete">
                  <span>✓</span>
                  <div>
                    <strong>Compatible donor identified</strong>
                    <small>HemoGO Matching Engine</small>
                  </div>
                </div>

                <div className="timeline-item complete">
                  <span>✓</span>
                  <div>
                    <strong>Donor accepted request</strong>
                    <small>Response received</small>
                  </div>
                </div>

                <div className="timeline-item current">
                  <span>●</span>
                  <div>
                    <strong>Hospital coordination</strong>
                    <small>Ready for donation</small>
                  </div>
                </div>
              </div>

              <button className="primary-btn full-btn" onClick={resetDemo}>
                Return to Dashboard
              </button>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;