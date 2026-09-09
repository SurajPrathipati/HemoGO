import { useState, useEffect } from "react";
import "./App.css";
import {
  getToken,
  setToken,
  authApi,
  hospitalApi,
  requestApi,
  donorApi,
  statsApi,
  notificationApi,
  userApi,
  BLOOD_GROUP_TO_BACKEND,
  BLOOD_GROUP_TO_DISPLAY,
} from "./api";

function App() {
  // Authentication state
  const [currentUser, setCurrentUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authMode, setAuthMode] = useState("login"); // 'login' or 'register'
  const [loginEmail, setLoginEmail] = useState("demo.recipient@hemogo.com");
  const [loginPassword, setLoginPassword] = useState("HemoGO_Recipient_2026!");
  const [regData, setRegData] = useState({
    full_name: "",
    email: "",
    phone: "",
    password: "",
    role: "RECIPIENT",
    blood_group: "O_POSITIVE",
    gender: "MALE",
    date_of_birth: "1998-01-01",
    emergency_contact_name: "",
    emergency_contact_phone: "",
  });

  // App UI state
  const [screen, setScreen] = useState("dashboard"); // dashboard, request, created, detail, matches, donor-alerts, profile, donor-profile, notifications, settings
  const [loading, setLoading] = useState(false);
  const [alert, setAlert] = useState(null); // { type: 'error' | 'success', message: '' }

  // Product Completeness State
  const [notifications, setNotifications] = useState([]);
  const [unreadNotificationsCount, setUnreadNotificationsCount] = useState(0);
  const [notificationMenuOpen, setNotificationMenuOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const [userProfile, setUserProfile] = useState(null);
  const [editProfileOpen, setEditProfileOpen] = useState(false);
  const [editProfileData, setEditProfileData] = useState({});
  const [settingsData, setSettingsData] = useState({
    notify_sms: true,
    notify_email: true,
    notify_push: true,
    max_travel_radius_km: 15,
    auto_dnd_night: false,
  });
  const [adminRejectModal, setAdminRejectModal] = useState({
    open: false,
    reqId: null,
    reqCode: "",
    remarks: "",
  });
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  // Ecosystem Data
  const [hospitals, setHospitals] = useState([]);
  const [requests, setRequests] = useState([]);
  const [activeRequest, setActiveRequest] = useState(null);
  const [donorMatches, setDonorMatches] = useState([]);
  const [donorProfile, setDonorProfile] = useState(null);
  const [donorAvailable, setDonorAvailable] = useState(true);
  const [adminFilter, setAdminFilter] = useState("ALL");

  // Form State
  const [formData, setFormData] = useState({
    bloodGroup: "O+",
    units: "2",
    hospitalId: "",
    urgency: "CRITICAL", // CRITICAL, EMERGENCY, GENERAL
    medicalReason: "Acute trauma requirement",
    location: "Hyderabad",
    patientLat: 17.4156,
    patientLng: 78.4124,
  });

  const showAlert = (type, message) => {
    setAlert({ type, message });
    setTimeout(() => setAlert(null), 6000);
  };

  // 1. Initial Load: Check Auth
  useEffect(() => {
    async function checkAuth() {
      const token = getToken();
      if (!token) {
        setAuthLoading(false);
        return;
      }
      try {
        const user = await authApi.getMe();
        setCurrentUser(user);
      } catch (err) {
        console.error("Auth check failed:", err);
        setToken(null);
        setCurrentUser(null);
      } finally {
        setAuthLoading(false);
      }
    }
    checkAuth();
  }, []);

  async function loadHospitals() {
    try {
      const res = await hospitalApi.getHospitals();
      setHospitals(res.hospitals || []);
      if (res.hospitals && res.hospitals.length > 0 && !formData.hospitalId) {
        const first = res.hospitals[0];
        setFormData((prev) => ({
          ...prev,
          hospitalId: first.id,
          location: `${first.address_line}, ${first.city}`,
          patientLat: first.latitude || 17.4156,
          patientLng: first.longitude || 78.4124,
        }));
      }
    } catch (err) {
      console.error("Failed to load hospitals:", err);
    }
  }

  async function loadRequests() {
    try {
      const res = await requestApi.getRequests();
      setRequests(res.requests || []);
    } catch (err) {
      console.error("Failed to load requests:", err);
    }
  }

  async function loadDonorData() {
    try {
      const [profRes, availRes, matchesRes] = await Promise.all([
        donorApi.getProfile().catch(() => ({})),
        donorApi.getAvailability().catch(() => ({})),
        donorApi.getMatches().catch(() => ({ matches: [] })),
      ]);

      if (profRes.profile) setDonorProfile(profRes.profile);
      if (availRes.availability) {
        setDonorAvailable(availRes.availability.is_available && !availRes.availability.dnd_enabled);
      }
      setDonorMatches(matchesRes.matches || []);
    } catch (err) {
      console.error("Failed to load donor data:", err);
    }
  }

  const [systemStats, setSystemStats] = useState(null);

  async function loadStats() {
    try {
      const res = await statsApi.getStats();
      setSystemStats(res);
    } catch (err) {
      console.error("Failed to load stats:", err);
    }
  }

  async function loadNotifications() {
    if (!currentUser) return;
    try {
      const res = await notificationApi.getNotifications();
      if (res && res.success) {
        setNotifications(res.notifications || []);
        setUnreadNotificationsCount(res.unread_count || 0);
      }
    } catch (err) {
      console.error("Failed to load notifications:", err);
    }
  }

  async function loadUserProfile() {
    if (!currentUser) return;
    try {
      const res = await userApi.getProfile();
      if (res && res.success) {
        setUserProfile(res.profile);
        if (currentUser.role === "DONOR" && res.profile.donor_details) {
          setDonorProfile(res.profile.donor_details);
          setDonorAvailable(res.profile.donor_details.is_available && !res.profile.donor_details.dnd_enabled);
        }
      }
    } catch (err) {
      console.error("Failed to load user profile:", err);
    }
  }

  // 2. Load Core Data whenever User Changes
  useEffect(() => {
    if (!currentUser) return;

    loadHospitals();
    if (currentUser.role === "RECIPIENT" || currentUser.role === "ADMIN") {
      loadRequests();
    }
    loadStats();
    loadUserProfile();
    loadNotifications();

    if (currentUser.role === "DONOR") {
      loadDonorData();
    }

    // Polling notifications every 15s (prototype automated polling)
    const intervalId = setInterval(() => {
      loadNotifications();
    }, 15000);

    return () => clearInterval(intervalId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentUser]);

  // Authentication Handlers
  const handleLogin = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);
    setAlert(null);
    try {
      const res = await authApi.login(loginEmail, loginPassword);
      setToken(res.access_token);
      setCurrentUser(res.user);
      showAlert("success", `Welcome back, ${res.user.full_name}!`);
      setScreen("dashboard");
    } catch (err) {
      showAlert("error", err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    setAlert(null);

    // Form validations
    if (regData.role === "DONOR") {
      if (!regData.blood_group) {
        showAlert("error", "Blood group is required for donors");
        setLoading(false);
        return;
      }
      if (!regData.date_of_birth) {
        showAlert("error", "Date of birth is required for donors");
        setLoading(false);
        return;
      }
      if (!regData.gender) {
        showAlert("error", "Gender is required for donors");
        setLoading(false);
        return;
      }
    }

    const cleanPhone = regData.phone.replace(/\D/g, "");
    if (cleanPhone.length < 7) {
      showAlert("error", "Please provide a valid phone number with at least 7 digits");
      setLoading(false);
      return;
    }

    try {
      await authApi.register(regData);
      showAlert("success", "Registration successful! Please login with your credentials.");
      setLoginEmail(regData.email);
      setLoginPassword(regData.password);
      setAuthMode("login");
    } catch (err) {
      showAlert("error", err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  // Notification Actions
  const handleMarkNotifRead = async (notifId, e) => {
    if (e) e.stopPropagation();
    try {
      await notificationApi.markAsRead(notifId);
      await loadNotifications();
    } catch (err) {
      console.error("Failed to mark notification read:", err);
    }
  };

  const handleMarkAllNotifsRead = async () => {
    try {
      await notificationApi.markAllRead();
      await loadNotifications();
      showAlert("success", "All notifications marked as read");
    } catch (err) {
      showAlert("error", "Failed to mark all notifications read");
    }
  };

  // Profile Editing Handlers
  const handleOpenEditProfile = () => {
    if (currentUser.role === "DONOR") {
      const dp = donorProfile || userProfile?.donor_details || {};
      setEditProfileData({
        full_name: currentUser.full_name,
        phone: currentUser.phone,
        blood_group: dp.blood_group || "O_POSITIVE",
        date_of_birth: dp.date_of_birth || "2000-01-01",
        gender: dp.gender || "MALE",
        latitude: dp.latitude || 17.4120,
        longitude: dp.longitude || 78.4080,
      });
    } else {
      const rec = userProfile?.recipient_details || {};
      setEditProfileData({
        full_name: currentUser.full_name,
        phone: currentUser.phone,
        blood_group: rec.blood_group || "O_POSITIVE",
        date_of_birth: rec.date_of_birth || "1998-01-01",
        gender: rec.gender || "MALE",
        emergency_contact_name: rec.emergency_contact_name || "",
        emergency_contact_phone: rec.emergency_contact_phone || "",
      });
    }
    setEditProfileOpen(true);
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (currentUser.role === "DONOR") {
        await donorApi.updateProfile(editProfileData);
        await loadDonorData();
      } else {
        await userApi.updateProfile(editProfileData);
      }
      showAlert("success", "Profile updated successfully!");
      setEditProfileOpen(false);
      await loadUserProfile();
      const me = await authApi.getMe();
      setCurrentUser(me);
    } catch (err) {
      showAlert("error", err.message || "Failed to update profile");
    } finally {
      setLoading(false);
    }
  };

  // Donor Specific Controls
  const handleToggleDND = async () => {
    setLoading(true);
    try {
      const currentDnd = donorProfile?.dnd_enabled || false;
      const targetDnd = !currentDnd;
      const res = await donorApi.updateAvailability({
        is_available: donorAvailable,
        dnd_enabled: targetDnd,
      });
      showAlert("success", `Do Not Disturb (DND) is now ${targetDnd ? "ENABLED" : "DISABLED"}`);
      await loadDonorData();
      await loadUserProfile();
    } catch (err) {
      showAlert("error", err.message || "Failed to toggle DND");
    } finally {
      setLoading(false);
    }
  };

  // Settings Handlers
  const handleSaveSettings = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await userApi.updateSettings(settingsData);
      showAlert("success", "Preferences saved successfully!");
    } catch (err) {
      showAlert("error", err.message || "Failed to save settings");
    } finally {
      setLoading(false);
    }
  };

  // Admin Reject Handlers
  const handleOpenRejectModal = (req, e) => {
    if (e) e.stopPropagation();
    setAdminRejectModal({
      open: true,
      reqId: req.id,
      reqCode: req.request_code,
      remarks: "",
    });
  };

  const handleAdminRejectSubmit = async (e) => {
    e.preventDefault();
    if (!adminRejectModal.remarks.trim()) {
      showAlert("error", "Rejection remarks are required");
      return;
    }
    setLoading(true);
    try {
      await requestApi.reject(adminRejectModal.reqId, adminRejectModal.remarks.trim());
      showAlert("info", `Request ${adminRejectModal.reqCode} rejected with remarks.`);
      setAdminRejectModal({ open: false, reqId: null, reqCode: "", remarks: "" });
      await loadRequests();
    } catch (err) {
      showAlert("error", err.message || "Failed to reject request");
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    authApi.logout();
    setCurrentUser(null);
    setUserProfile(null);
    setActiveRequest(null);
    setRequests([]);
    setDonorMatches([]);
    setNotifications([]);
    setUnreadNotificationsCount(0);
    setNotificationMenuOpen(false);
    setProfileMenuOpen(false);
    setScreen("dashboard");
  };

  const setDemoCredentials = (role) => {
    if (role === "RECIPIENT") {
      setLoginEmail("demo.recipient@hemogo.com");
      setLoginPassword("HemoGO_Recipient_2026!");
    } else if (role === "DONOR") {
      setLoginEmail("demo.donor@hemogo.com");
      setLoginPassword("HemoGO_Donor_2026!");
    } else if (role === "ADMIN") {
      setLoginEmail("demo.admin@hemogo.com");
      setLoginPassword("HemoGO_Admin_2026!");
    }
  };

  // Hospital Selection Handler
  const handleHospitalChange = (hospitalIdStr) => {
    const hid = parseInt(hospitalIdStr, 10);
    const selected = hospitals.find((h) => h.id === hid);
    if (selected) {
      setFormData((prev) => ({
        ...prev,
        hospitalId: selected.id,
        location: `${selected.address_line}, ${selected.city}`,
        patientLat: selected.latitude || 17.4156,
        patientLng: selected.longitude || 78.4124,
      }));
    } else {
      setFormData((prev) => ({ ...prev, hospitalId: hid }));
    }
  };

  // Create Blood Request Handler
  const handleCreateRequest = async (e) => {
    if (e) e.preventDefault();
    if (!formData.hospitalId) {
      showAlert("error", "Please select a registered hospital");
      return;
    }

    setLoading(true);
    setAlert(null);
    try {
      const backendBloodGroup = BLOOD_GROUP_TO_BACKEND[formData.bloodGroup] || "O_POSITIVE";
      const payload = {
        hospital_id: parseInt(formData.hospitalId, 10),
        blood_group: backendBloodGroup,
        component_type: "WHOLE_BLOOD",
        units_required: parseInt(formData.units, 10),
        urgency: formData.urgency,
        medical_reason: formData.medicalReason,
        patient_latitude: parseFloat(formData.patientLat),
        patient_longitude: parseFloat(formData.patientLng),
      };

      const res = await requestApi.create(payload);
      setActiveRequest(res.request);
      await loadRequests();
      showAlert("success", "Emergency blood request registered with status PENDING ADMIN APPROVAL.");
      setScreen("created");
    } catch (err) {
      showAlert("error", err.message || "Failed to submit emergency blood request");
    } finally {
      setLoading(false);
    }
  };

  // Admin Actions
  const handleApproveRequest = async (reqId) => {
    setLoading(true);
    try {
      const res = await requestApi.approve(reqId, "Approved and verified by Emergency Response Admin");
      showAlert("success", `Request ${res.request.request_code} approved! Matching engine found ${res.matches_count} compatible donors.`);
      setActiveRequest(res.request);
      await loadRequests();
      if (res.matches && res.matches.length > 0) {
        setScreen("detail");
      }
    } catch (err) {
      showAlert("error", err.message || "Failed to approve request");
    } finally {
      setLoading(false);
    }
  };

  const handleRejectRequest = async (reqId) => {
    const reason = window.prompt("Reason for rejecting request:", "Duplicate request or patient stabilized");
    if (!reason) return;

    setLoading(true);
    try {
      await requestApi.reject(reqId, reason);
      showAlert("info", "Blood request rejected.");
      await loadRequests();
    } catch (err) {
      showAlert("error", err.message || "Failed to reject request");
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteRequest = async (reqId) => {
    setLoading(true);
    try {
      const res = await requestApi.complete(reqId);
      showAlert("success", "Hospital coordination finalized. Request marked as COMPLETED.");
      setActiveRequest(res.request);
      await loadRequests();
    } catch (err) {
      showAlert("error", err.message || "Failed to complete request");
    } finally {
      setLoading(false);
    }
  };

  // Donor Actions
  const handleToggleAvailability = async () => {
    setLoading(true);
    const newStatus = !donorAvailable;
    try {
      await donorApi.updateAvailability(newStatus, !newStatus);
      setDonorAvailable(newStatus);
      showAlert("success", newStatus ? "Status updated: Available Now for emergency matches." : "Status updated: Inactive / Do Not Disturb.");
    } catch (err) {
      showAlert("error", err.message || "Failed to update availability");
    } finally {
      setLoading(false);
    }
  };

  const handleDonorRespond = async (matchId, responseType) => {
    setLoading(true);
    try {
      const res = await donorApi.respondMatch(matchId, responseType);
      showAlert("success", res.message);
      await loadDonorData();
    } catch (err) {
      showAlert("error", err.message || "Failed to submit response");
    } finally {
      setLoading(false);
    }
  };

  // View Details of any Request
  const viewRequestDetail = async (req) => {
    setLoading(true);
    try {
      const res = await requestApi.getById(req.id);
      setActiveRequest(res.request);
      setScreen("detail");
    } catch (err) {
      showAlert("error", err.message || "Failed to load request details");
    } finally {
      setLoading(false);
    }
  };

  // RENDER: Unauthenticated State (Login / Register View)
  if (authLoading) {
    return (
      <div className="auth-overlay">
        <div className="auth-card" style={{ textAlign: "center" }}>
          <div className="brand-icon">🩸</div>
          <h3>Connecting to HemoGO Ecosystem...</h3>
        </div>
      </div>
    );
  }

  if (!currentUser) {
    return (
      <div className="auth-overlay">
        <div className="auth-card">
          <div className="auth-header">
            <div className="brand-icon">🩸</div>
            <h2>HemoGO</h2>
            <p>Intelligent Emergency Blood Response Ecosystem</p>
          </div>

          <div className="auth-tabs">
            <button
              className={authMode === "login" ? "auth-tab active" : "auth-tab"}
              onClick={() => setAuthMode("login")}
            >
              Sign In
            </button>
            <button
              className={authMode === "register" ? "auth-tab active" : "auth-tab"}
              onClick={() => setAuthMode("register")}
            >
              Register
            </button>
          </div>

          {alert && (
            <div className={`alert-banner ${alert.type}`}>
              <span>{alert.message}</span>
            </div>
          )}

          {authMode === "login" ? (
            <div>
              <div className="demo-presets">
                <span>Quick Demo Login Profiles:</span>
                <div className="demo-buttons">
                  <button
                    type="button"
                    className="demo-btn"
                    onClick={() => setDemoCredentials("RECIPIENT")}
                  >
                    Recipient
                  </button>
                  <button
                    type="button"
                    className="demo-btn"
                    onClick={() => setDemoCredentials("DONOR")}
                  >
                    Donor
                  </button>
                  <button
                    type="button"
                    className="demo-btn"
                    onClick={() => setDemoCredentials("ADMIN")}
                  >
                    Admin
                  </button>
                </div>
              </div>

              <form className="auth-form" onSubmit={handleLogin}>
                <label>
                  Email Address
                  <input
                    type="email"
                    required
                    value={loginEmail}
                    onChange={(e) => setLoginEmail(e.target.value)}
                    placeholder="name@hemogo.com"
                  />
                </label>

                <label>
                  Password
                  <input
                    type="password"
                    required
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    placeholder="Enter password"
                  />
                </label>

                <button
                  type="submit"
                  className="auth-submit-btn"
                  disabled={loading}
                >
                  {loading ? "Authenticating..." : "Sign In to HemoGO"}
                </button>
              </form>
            </div>
          ) : (
            <form className="auth-form" onSubmit={handleRegister}>
              <label>
                Full Name
                <input
                  type="text"
                  required
                  value={regData.full_name}
                  onChange={(e) => setRegData({ ...regData, full_name: e.target.value })}
                  placeholder="e.g. Suraj Sharma"
                />
              </label>

              <label>
                Email Address
                <input
                  type="email"
                  required
                  value={regData.email}
                  onChange={(e) => setRegData({ ...regData, email: e.target.value })}
                  placeholder="user@example.com"
                />
              </label>

              <label>
                Phone Number
                <input
                  type="tel"
                  required
                  value={regData.phone}
                  onChange={(e) => setRegData({ ...regData, phone: e.target.value })}
                  placeholder="e.g. 9876543210"
                />
              </label>

              <label>
                Account Role
                <select
                  value={regData.role}
                  onChange={(e) => setRegData({ ...regData, role: e.target.value })}
                >
                  <option value="RECIPIENT">Recipient / Patient Representative</option>
                  <option value="DONOR">Blood Donor</option>
                </select>
              </label>

              <label>
                Blood Group {regData.role === "DONOR" && "*"}
                <select
                  value={regData.blood_group}
                  onChange={(e) => setRegData({ ...regData, blood_group: e.target.value })}
                >
                  <option value="O_POSITIVE">O+ (O Positive)</option>
                  <option value="O_NEGATIVE">O- (O Negative)</option>
                  <option value="A_POSITIVE">A+ (A Positive)</option>
                  <option value="A_NEGATIVE">A- (A Negative)</option>
                  <option value="B_POSITIVE">B+ (B Positive)</option>
                  <option value="B_NEGATIVE">B- (B Negative)</option>
                  <option value="AB_POSITIVE">AB+ (AB Positive)</option>
                  <option value="AB_NEGATIVE">AB- (AB Negative)</option>
                </select>
              </label>

              <label>
                Date of Birth {regData.role === "DONOR" && "*"}
                <input
                  type="date"
                  required={regData.role === "DONOR"}
                  value={regData.date_of_birth}
                  onChange={(e) => setRegData({ ...regData, date_of_birth: e.target.value })}
                />
              </label>

              <label>
                Gender {regData.role === "DONOR" && "*"}
                <select
                  value={regData.gender}
                  onChange={(e) => setRegData({ ...regData, gender: e.target.value })}
                >
                  <option value="MALE">Male</option>
                  <option value="FEMALE">Female</option>
                  <option value="OTHER">Other</option>
                  <option value="PREFER_NOT_TO_SAY">Prefer not to say</option>
                </select>
              </label>

              {regData.role === "RECIPIENT" && (
                <>
                  <label>
                    Emergency Contact Name (Optional)
                    <input
                      type="text"
                      value={regData.emergency_contact_name}
                      onChange={(e) => setRegData({ ...regData, emergency_contact_name: e.target.value })}
                      placeholder="e.g. Next of Kin or Hospital Coordinator"
                    />
                  </label>

                  <label>
                    Emergency Contact Phone (Optional)
                    <input
                      type="tel"
                      value={regData.emergency_contact_phone}
                      onChange={(e) => setRegData({ ...regData, emergency_contact_phone: e.target.value })}
                      placeholder="e.g. 9876543211"
                    />
                  </label>
                </>
              )}

              <label>
                Password (min. 8 characters)
                <input
                  type="password"
                  required
                  minLength={8}
                  value={regData.password}
                  onChange={(e) => setRegData({ ...regData, password: e.target.value })}
                  placeholder="Create secure password"
                />
              </label>

              <button
                type="submit"
                className="auth-submit-btn"
                disabled={loading}
              >
                {loading ? "Creating Account..." : "Create HemoGO Account"}
              </button>
            </form>
          )}

          <div className="disclaimer-note">
            🛡️ <strong>Prototype Simulation Environment</strong>: System connects to live MySQL database. Demonstrates intelligent emergency blood matching and coordination.
          </div>
        </div>
      </div>
    );
  }

  // Calculate Dashboard Counts
  const activeRequestsCount = requests.filter((r) => !["COMPLETED", "REJECTED", "CANCELLED"].includes(r.status)).length;
  const criticalCount = requests.filter((r) => r.urgency === "CRITICAL" && r.status !== "COMPLETED").length;

  return (
    <div className="app">
      {/* SIDEBAR */}
      <aside className={mobileNavOpen ? "sidebar mobile-open" : "sidebar"}>
        <div className="brand" style={{ justifyContent: "space-between" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 11 }}>
            <div className="brand-icon">🩸</div>
            <div>
              <h1>HemoGO</h1>
              <span>Emergency Response</span>
            </div>
          </div>
          {mobileNavOpen && (
            <button
              onClick={() => setMobileNavOpen(false)}
              style={{ background: "transparent", border: 0, color: "white", fontSize: "20px" }}
            >
              ✕
            </button>
          )}
        </div>

        <nav>
          <button
            className={screen === "dashboard" ? "nav-item active" : "nav-item"}
            onClick={() => { setScreen("dashboard"); setMobileNavOpen(false); }}
          >
            <span>⌂</span>
            Dashboard
          </button>

          {currentUser.role === "RECIPIENT" && (
            <button
              className={screen === "request" ? "nav-item active" : "nav-item"}
              onClick={() => { setScreen("request"); setMobileNavOpen(false); }}
            >
              <span>🚨</span>
              Emergency Request
            </button>
          )}

          {currentUser.role === "DONOR" && (
            <button
              className={screen === "donor-alerts" ? "nav-item active" : "nav-item"}
              onClick={() => { setScreen("donor-alerts"); setMobileNavOpen(false); }}
            >
              <span>🔔</span>
              Emergency Alerts
              {donorMatches.filter((m) => m.match_status === "NOTIFIED").length > 0 && (
                <span className="count-badge" style={{ marginLeft: "auto", background: "#e52b38", color: "white" }}>
                  {donorMatches.filter((m) => m.match_status === "NOTIFIED").length}
                </span>
              )}
            </button>
          )}

          {currentUser.role === "ADMIN" && (
            <button
              className={screen === "admin-queue" ? "nav-item active" : "nav-item"}
              onClick={() => { setScreen("admin-queue"); setMobileNavOpen(false); }}
            >
              <span>📋</span>
              Request Queue
            </button>
          )}

          <button
            className={screen === "hospitals" ? "nav-item active" : "nav-item"}
            onClick={() => { setScreen("hospitals"); setMobileNavOpen(false); }}
          >
            <span>🏥</span>
            Hospitals ({hospitals.length})
          </button>

          <button
            className={screen === "profile" ? "nav-item active" : "nav-item"}
            onClick={() => { setScreen("profile"); setMobileNavOpen(false); }}
          >
            <span>👤</span>
            My Profile
          </button>

          {currentUser.role === "DONOR" && (
            <button
              className={screen === "donor-profile" ? "nav-item active" : "nav-item"}
              onClick={() => { setScreen("donor-profile"); setMobileNavOpen(false); }}
            >
              <span>🩸</span>
              Donor Profile
            </button>
          )}

          <button
            className={screen === "notifications" ? "nav-item active" : "nav-item"}
            onClick={() => { setScreen("notifications"); setMobileNavOpen(false); }}
          >
            <span>💬</span>
            Notifications
            {unreadNotificationsCount > 0 && (
              <span className="count-badge" style={{ marginLeft: "auto", background: "#e52b38", color: "white" }}>
                {unreadNotificationsCount}
              </span>
            )}
          </button>

          <button
            className={screen === "settings" ? "nav-item active" : "nav-item"}
            onClick={() => { setScreen("settings"); setMobileNavOpen(false); }}
          >
            <span>⚙️</span>
            Settings
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot"></span>
            System Online • MySQL Connected
          </div>

          <div className="profile" onClick={() => { setScreen("profile"); setMobileNavOpen(false); }} style={{ cursor: "pointer" }}>
            <div className="avatar">
              {currentUser.full_name ? currentUser.full_name.charAt(0) : "U"}
            </div>
            <div>
              <strong>{currentUser.full_name}</strong>
              <small>{currentUser.role}</small>
            </div>
            <button
              className="logout-btn"
              onClick={(e) => { e.stopPropagation(); handleLogout(); }}
              title="Sign Out"
            >
              Logout
            </button>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <main className="main">
        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center" }}>
            <button
              className="mobile-header-toggle"
              onClick={() => setMobileNavOpen(!mobileNavOpen)}
              title="Toggle Menu"
            >
              ☰
            </button>
            <div>
              <p className="breadcrumb">HemoGO / {currentUser.role} Portal</p>
              <h2>
                {screen === "dashboard" && "Emergency Response Dashboard"}
                {screen === "request" && "Create Emergency Blood Request"}
                {screen === "created" && "Emergency Request Registered"}
                {screen === "detail" && `Request Tracking: ${activeRequest?.request_code || ""}`}
                {screen === "donor-alerts" && "Donor Emergency Alerts"}
                {screen === "admin-queue" && "Emergency Verification Queue"}
                {screen === "hospitals" && "Network Hospitals & Blood Banks"}
                {screen === "profile" && "User Profile & Account"}
                {screen === "donor-profile" && "Donor Clinical Profile"}
                {screen === "notifications" && "System Notification Center"}
                {screen === "settings" && "Platform & Alert Settings"}
              </h2>
            </div>
          </div>

          <div className="topbar-right">
            <div className="live-indicator">
              <span></span>
              LIVE
            </div>

            {/* NOTIFICATION BELL */}
            <div className="notification-bell-container">
              <button
                className="icon-btn"
                onClick={() => {
                  setNotificationMenuOpen(!notificationMenuOpen);
                  setProfileMenuOpen(false);
                }}
                title="System Notifications"
              >
                🔔
                {unreadNotificationsCount > 0 && (
                  <span className="notification-badge">{unreadNotificationsCount}</span>
                )}
              </button>

              {notificationMenuOpen && (
                <div className="dropdown-menu notification-dropdown">
                  <div className="notification-header">
                    <h4>Notifications ({notifications.length})</h4>
                    {unreadNotificationsCount > 0 && (
                      <button className="mark-read-all-btn" onClick={handleMarkAllNotifsRead}>
                        Mark All Read
                      </button>
                    )}
                  </div>
                  <div className="notification-list">
                    {notifications.length === 0 ? (
                      <div style={{ padding: "24px 16px", textAlign: "center", color: "#64748b", fontSize: "13px" }}>
                        No notifications registered
                      </div>
                    ) : (
                      notifications.slice(0, 8).map((n) => (
                        <div
                          key={n.id}
                          className={`notification-item ${!n.is_read ? "unread" : ""}`}
                          onClick={(e) => handleMarkNotifRead(n.id, e)}
                        >
                          <div className="notif-icon-circle">
                            {n.type === "BLOOD_REQUEST" ? "🚨" : n.type === "DONOR_MATCH" ? "🩸" : n.type === "REQUEST_APPROVAL" ? "🛡️" : n.type === "DONATION_UPDATE" ? "♥" : "ℹ️"}
                          </div>
                          <div className="notif-content">
                            <div className="notif-title-row">
                              <strong>{n.title}</strong>
                              {!n.is_read && <span className="notif-unread-dot"></span>}
                            </div>
                            <p className="notif-msg">{n.message}</p>
                            <span className="notif-time">{n.created_at ? new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ""}</span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                  <button
                    className="view-all-notif-btn"
                    onClick={() => {
                      setScreen("notifications");
                      setNotificationMenuOpen(false);
                    }}
                  >
                    View All Notifications →
                  </button>
                </div>
              )}
            </div>

            {/* USER PROFILE MENU */}
            <div className="profile-menu-container">
              <button
                className="profile-avatar-btn"
                onClick={() => {
                  setProfileMenuOpen(!profileMenuOpen);
                  setNotificationMenuOpen(false);
                }}
                title="Account Menu"
              >
                <span className="avatar-circle">{currentUser.full_name ? currentUser.full_name.charAt(0) : "U"}</span>
                <span className="avatar-name">{currentUser.full_name ? currentUser.full_name.split(" ")[0] : "User"}</span>
                <span className="avatar-caret">▾</span>
              </button>

              {profileMenuOpen && (
                <div className="dropdown-menu profile-dropdown">
                  <div className="menu-user-info">
                    <strong>{currentUser.full_name}</strong>
                    <span>{currentUser.email}</span>
                    <span className="role-tag">{currentUser.role}</span>
                  </div>
                  <hr />
                  <button onClick={() => { setScreen("profile"); setProfileMenuOpen(false); }}>
                    👤 My Profile
                  </button>
                  {currentUser.role === "DONOR" && (
                    <button onClick={() => { setScreen("donor-profile"); setProfileMenuOpen(false); }}>
                      🩸 Donor Profile
                    </button>
                  )}
                  <button onClick={() => { setScreen("notifications"); setProfileMenuOpen(false); }}>
                    🔔 Notifications {unreadNotificationsCount > 0 ? `(${unreadNotificationsCount})` : ""}
                  </button>
                  <button onClick={() => { setScreen("settings"); setProfileMenuOpen(false); }}>
                    ⚙️ Settings
                  </button>
                  <hr />
                  <button className="logout-item" onClick={() => { handleLogout(); setProfileMenuOpen(false); }}>
                    🚪 Logout
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {alert && (
          <div style={{ padding: "0 28px", marginTop: "16px" }}>
            <div className={`alert-banner ${alert.type}`}>
              <span>{alert.message}</span>
              <button
                style={{ background: "transparent", border: 0, cursor: "pointer", fontWeight: 700 }}
                onClick={() => setAlert(null)}
              >
                ✕
              </button>
            </div>
          </div>
        )}

        {/* ----------------------------------------------------
            SCREEN: DASHBOARD
            ---------------------------------------------------- */}
        {screen === "dashboard" && (
          <section className="content">
            {/* HERO BANNER */}
            <div className="hero">
              <div>
                <span className="eyebrow">INTELLIGENT BLOOD RESPONSE</span>
                <h3>Every second matters.</h3>
                <p>
                  Connecting emergency patients with compatible, available blood donors
                  through algorithm-driven clinical routing.
                </p>

                {currentUser.role === "RECIPIENT" && (
                  <button className="primary-btn" onClick={() => setScreen("request")}>
                    🚨 Create Emergency Request
                  </button>
                )}

                {currentUser.role === "DONOR" && (
                  <button className="primary-btn" onClick={() => setScreen("donor-alerts")}>
                    🔔 View Incoming Emergency Alerts
                  </button>
                )}

                {currentUser.role === "ADMIN" && (
                  <button className="primary-btn" onClick={() => setScreen("admin-queue")}>
                    📋 Review Pending Verification Queue
                  </button>
                )}
              </div>

              <div className="hero-blood">
                <div className="blood-drop">🩸</div>
                <strong>{hospitals.length}</strong>
                <span>Verified Hospitals</span>
              </div>
            </div>

            {/* DONOR AVAILABILITY CARD (FOR DONORS) */}
            {currentUser.role === "DONOR" && (
              <div className="availability-card">
                <div className="availability-info">
                  <strong>Emergency Availability Status</strong>
                  <span>
                    {donorAvailable
                      ? "You are marked AVAILABLE. You will receive real-time emergency match notifications."
                      : "You are currently UNAVAILABLE (Do Not Disturb enabled)."}
                  </span>
                </div>

                <div className="toggle-switch">
                  <button
                    className={`toggle-btn ${donorAvailable ? "on" : "off"}`}
                    onClick={handleToggleAvailability}
                    disabled={loading}
                  >
                    {donorAvailable ? "✓ Available Now" : "✕ Do Not Disturb"}
                  </button>
                </div>
              </div>
            )}

            {/* SYSTEM STATS */}
            <div className="stats">
              <div className="stat-card">
                <div className="stat-icon red">🚨</div>
                <div>
                  <span>Active Requests</span>
                  <strong>{systemStats ? (systemStats.active_requests < 10 ? `0${systemStats.active_requests}` : systemStats.active_requests) : (activeRequestsCount < 10 ? `0${activeRequestsCount}` : activeRequestsCount)}</strong>
                  <small>{criticalCount} critical</small>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon green">✓</div>
                <div>
                  <span>Available Donors</span>
                  <strong>{systemStats ? (systemStats.available_donors < 10 ? `0${systemStats.available_donors}` : systemStats.available_donors) : "04"}</strong>
                  <small>Active in Network</small>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon blue">♥</div>
                <div>
                  <span>Lives Supported</span>
                  <strong>{systemStats ? systemStats.completed_requests : 2}</strong>
                  <small>Completed Transfusions</small>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon purple">⚡</div>
                <div>
                  <span>Matching Latency</span>
                  <strong>&lt; 1 sec</strong>
                  <small>Algorithmic ABO/Rh ranking</small>
                </div>
              </div>
            </div>

            {/* DASHBOARD PANELS */}
            <div className="dashboard-grid">
              {/* PANEL 1: RECENT REQUESTS */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">
                      {currentUser.role === "ADMIN" ? "GLOBAL NETWORK REQUESTS" : "MY BLOOD REQUESTS"}
                    </span>
                    <h3>Emergency Blood Requests</h3>
                  </div>
                  <span className="count-badge">{requests.length} Requests</span>
                </div>

                {requests.length === 0 ? (
                  <div className="empty-state">
                    <span>🩸</span>
                    <p>No blood requests registered yet.</p>
                    {currentUser.role === "RECIPIENT" && (
                      <button className="primary-btn" onClick={() => setScreen("request")} style={{ marginTop: 10 }}>
                        Create First Request
                      </button>
                    )}
                  </div>
                ) : (
                  requests.slice(0, 6).map((req) => (
                    <div
                      key={req.id}
                      className={`request-row ${req.urgency === "CRITICAL" ? "critical-row" : ""}`}
                      onClick={() => viewRequestDetail(req)}
                      style={{ cursor: "pointer" }}
                    >
                      <div className="blood-circle">{BLOOD_GROUP_TO_DISPLAY[req.blood_group] || req.blood_group}</div>
                      <div className="request-info">
                        <strong>
                          {req.request_code} • {req.units_required} Units Required
                        </strong>
                        <span>
                          {req.hospital_name} • {req.hospital_city}
                        </span>
                      </div>

                      <div>
                        <span className={`status-badge ${req.status === "PENDING_ADMIN" ? "pending" : req.status === "MATCHING" ? "matching" : req.status === "DONOR_ASSIGNED" ? "assigned" : req.status === "COMPLETED" ? "completed" : "rejected"}`}>
                          {req.status.replace("_", " ")}
                        </span>
                      </div>

                      <span className="request-time">
                        {req.urgency}
                      </span>
                    </div>
                  ))
                )}
              </div>

              {/* PANEL 2: INTELLIGENT MATCHING ENGINE */}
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
                  ABO / Rh Clinical Compatibility Matrix
                </div>
                <div className="engine-item">
                  <span>✓</span>
                  Real-time Donor Availability &amp; DND Filter
                </div>
                <div className="engine-item">
                  <span>✓</span>
                  Medical Verification &amp; Eligibility
                </div>
                <div className="engine-item">
                  <span>✓</span>
                  Haversine Geolocation Distance Ranking
                </div>

                <div className="engine-score">
                  <span>Verified Network Donors</span>
                  <strong>Available</strong>
                </div>

                <div className="disclaimer-note">
                  Prototype Matching Engine: Ranks donors using clinical compatibility and location proximity. Final transfusion compatibility must be verified by hospital lab staff.
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: CREATE REQUEST (RECIPIENT)
            ---------------------------------------------------- */}
        {screen === "request" && (
          <section className="content narrow">
            <div className="form-card">
              <div className="form-title">
                <span className="eyebrow">STEP 1 OF 2</span>
                <h3>Emergency Blood Requirement</h3>
                <p>
                  Submit patient requirements. The request will be registered and queued for verification.
                </p>
              </div>

              <form onSubmit={handleCreateRequest}>
                <div className="form-grid">
                  <label>
                    Patient Blood Group
                    <select
                      value={formData.bloodGroup}
                      onChange={(e) => setFormData({ ...formData, bloodGroup: e.target.value })}
                    >
                      <option value="O+">O+ (O Positive)</option>
                      <option value="O-">O- (O Negative)</option>
                      <option value="A+">A+ (A Positive)</option>
                      <option value="A-">A- (A Negative)</option>
                      <option value="B+">B+ (B Positive)</option>
                      <option value="B-">B- (B Negative)</option>
                      <option value="AB+">AB+ (AB Positive)</option>
                      <option value="AB-">AB- (AB Negative)</option>
                    </select>
                  </label>

                  <label>
                    Units Required
                    <input
                      type="number"
                      min="1"
                      max="20"
                      value={formData.units}
                      onChange={(e) => setFormData({ ...formData, units: e.target.value })}
                      required
                    />
                  </label>

                  <label className="full">
                    Receiving Hospital (Selected by ID)
                    <select
                      value={formData.hospitalId}
                      onChange={(e) => handleHospitalChange(e.target.value)}
                      required
                    >
                      {hospitals.map((h) => (
                        <option key={h.id} value={h.id}>
                          {h.name} — {h.address_line}, {h.city} (ID: {h.id})
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="full">
                    Location &amp; Coordinates
                    <input
                      type="text"
                      value={`${formData.location} (Lat: ${formData.patientLat}, Lng: ${formData.patientLng})`}
                      readOnly
                      style={{ background: "#f8f9fa", color: "#555" }}
                    />
                  </label>

                  <label className="full">
                    Medical Diagnosis / Reason (Optional)
                    <input
                      type="text"
                      value={formData.medicalReason}
                      onChange={(e) => setFormData({ ...formData, medicalReason: e.target.value })}
                      placeholder="e.g. Scheduled C-section / Emergency surgical trauma"
                    />
                  </label>

                  <div className="full">
                    <span className="label">Urgency Level</span>
                    <div className="urgency-options">
                      <button
                        type="button"
                        className={formData.urgency === "CRITICAL" ? "urgency-option selected-critical" : "urgency-option"}
                        onClick={() => setFormData({ ...formData, urgency: "CRITICAL" })}
                      >
                        <strong>🔴 Critical</strong>
                        <small>Immediate clinical requirement</small>
                      </button>

                      <button
                        type="button"
                        className={formData.urgency === "EMERGENCY" ? "urgency-option selected-high" : "urgency-option"}
                        onClick={() => setFormData({ ...formData, urgency: "EMERGENCY" })}
                      >
                        <strong>⚡ Emergency</strong>
                        <small>Required within 1-2 hours</small>
                      </button>

                      <button
                        type="button"
                        className={formData.urgency === "GENERAL" ? "urgency-option selected-critical" : "urgency-option"}
                        onClick={() => setFormData({ ...formData, urgency: "GENERAL" })}
                      >
                        <strong>🔵 General</strong>
                        <small>Scheduled transfusion</small>
                      </button>
                    </div>
                  </div>
                </div>

                <div className="form-footer">
                  <button
                    type="button"
                    className="secondary-btn"
                    onClick={() => setScreen("dashboard")}
                  >
                    Cancel
                  </button>

                  <button
                    type="submit"
                    className="primary-btn"
                    disabled={loading}
                  >
                    {loading ? "Registering Request..." : "Register Emergency Request →"}
                  </button>
                </div>
              </form>
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: CREATED CONFIRMATION (CRITICAL REQUIREMENT)
            Never claim donor accepted immediately!
            ---------------------------------------------------- */}
        {screen === "created" && activeRequest && (
          <section className="content narrow">
            <div className="confirmation-card">
              <div className="confirm-icon">🚨</div>

              <span className="eyebrow">STEP 2 OF 2 • REGISTRATION COMPLETE</span>
              <h3>Emergency Request Created</h3>
              <p>
                Your blood request has been registered in the HemoGO response network.
              </p>

              <div style={{ margin: "20px 0" }}>
                <span className="status-badge pending" style={{ fontSize: "12px", padding: "8px 14px" }}>
                  Status: PENDING ADMIN APPROVAL
                </span>
              </div>

              {/* DETAILS GRID */}
              <div className="request-details">
                <div>
                  <span>Request Code</span>
                  <strong style={{ color: "#e52b38", fontFamily: "monospace", fontSize: "13px" }}>
                    {activeRequest.request_code}
                  </strong>
                </div>

                <div>
                  <span>Blood Required</span>
                  <strong>
                    {activeRequest.units_required} Units × {BLOOD_GROUP_TO_DISPLAY[activeRequest.blood_group] || activeRequest.blood_group}
                  </strong>
                </div>

                <div>
                  <span>Urgency</span>
                  <strong className="red-text">{activeRequest.urgency}</strong>
                </div>

                <div className="full">
                  <span>Hospital</span>
                  <strong>
                    {activeRequest.hospital_name} • {activeRequest.hospital_city}
                  </strong>
                </div>
              </div>

              {/* TIMELINE */}
              <div className="timeline" style={{ marginTop: "24px" }}>
                <div className="timeline-item complete">
                  <span>✓</span>
                  <div>
                    <strong>Emergency request created</strong>
                    <small>Code: {activeRequest.request_code} (Saved to MySQL)</small>
                  </div>
                </div>

                <div className="timeline-item current">
                  <span>●</span>
                  <div>
                    <strong>Pending Admin Approval</strong>
                    <small>Emergency coordinator verifies request and triggers donor matching</small>
                  </div>
                </div>

                <div className="timeline-item">
                  <span>○</span>
                  <div>
                    <strong>Intelligent Donor Matching</strong>
                    <small>Algorithmic ABO/Rh and GPS distance ranking</small>
                  </div>
                </div>

                <div className="timeline-item">
                  <span>○</span>
                  <div>
                    <strong>Donor Response &amp; Assignment</strong>
                    <small>Notification dispatch to verified donors</small>
                  </div>
                </div>

                <div className="timeline-item">
                  <span>○</span>
                  <div>
                    <strong>Hospital Coordination &amp; Completion</strong>
                    <small>Ready for safe clinical collection</small>
                  </div>
                </div>
              </div>

              <div className="form-footer center" style={{ marginTop: "25px" }}>
                <button
                  className="secondary-btn"
                  onClick={() => setScreen("dashboard")}
                >
                  Return to Dashboard
                </button>

                <button
                  className="primary-btn"
                  onClick={() => viewRequestDetail(activeRequest)}
                >
                  Track Live Status →
                </button>
              </div>
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: REQUEST DETAIL & LIVE TRACKING
            ---------------------------------------------------- */}
        {screen === "detail" && activeRequest && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">REQUEST DETAIL • CODE: {activeRequest.request_code}</span>
                <h3>{activeRequest.hospital_name}</h3>
                <p>
                  {activeRequest.hospital_address}, {activeRequest.hospital_city} • Registered by{" "}
                  {activeRequest.recipient_name}
                </p>
              </div>

              <div style={{ textAlign: "right" }}>
                <span
                  className={`status-badge ${activeRequest.status === "PENDING_ADMIN" ? "pending" : activeRequest.status === "MATCHING" ? "matching" : activeRequest.status === "DONOR_ASSIGNED" ? "assigned" : activeRequest.status === "COMPLETED" ? "completed" : "rejected"}`}
                  style={{ fontSize: "12px", padding: "8px 14px" }}
                >
                  {activeRequest.status.replace("_", " ")}
                </span>
                <div style={{ marginTop: 6, fontSize: "11px", color: "#888" }}>
                  Urgency: <strong>{activeRequest.urgency}</strong>
                </div>
              </div>
            </div>

            {/* REJECTION BANNER IF REJECTED */}
            {activeRequest.status === "REJECTED" && (
              <div className="panel" style={{ marginTop: "18px", border: "1px solid #fca5a5", background: "#fef2f2" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                  <span style={{ fontSize: "28px" }}>❌</span>
                  <div>
                    <h4 style={{ margin: "0 0 4px", color: "#991b1b" }}>Request Disapproved / Rejected</h4>
                    <p style={{ margin: 0, fontSize: "12px", color: "#b91c1c" }}>
                      Administrative Remarks: <strong>{activeRequest.admin_notes || "Clinical criteria not met or hospital reported stabilized condition."}</strong>
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* REQUEST CLINICAL LIFECYCLE TIMELINE */}
            <div className="panel" style={{ marginTop: "18px" }}>
              <div className="panel-header">
                <div>
                  <span className="eyebrow">CLINICAL AUDIT TRAIL</span>
                  <h3>Emergency Request Lifecycle</h3>
                </div>
                <span className="count-badge">{activeRequest.status.replace("_", " ")}</span>
              </div>

              <div className="timeline">
                <div className="timeline-item complete">
                  <span>✓</span>
                  <div>
                    <strong>1. Emergency Request Registered</strong>
                    <small>Request {activeRequest.request_code} logged to MySQL by {activeRequest.recipient_name}</small>
                  </div>
                </div>

                <div className={`timeline-item ${activeRequest.status === "REJECTED" ? "rejected" : ["MATCHING", "DONOR_ASSIGNED", "COMPLETED"].includes(activeRequest.status) ? "complete" : "current"}`}>
                  <span>{activeRequest.status === "REJECTED" ? "✕" : ["MATCHING", "DONOR_ASSIGNED", "COMPLETED"].includes(activeRequest.status) ? "✓" : "●"}</span>
                  <div>
                    <strong>2. Emergency Triage &amp; Clinical Verification</strong>
                    <small>
                      {activeRequest.status === "REJECTED"
                        ? "Request rejected during clinical triage"
                        : ["MATCHING", "DONOR_ASSIGNED", "COMPLETED"].includes(activeRequest.status)
                        ? "Verified & approved by medical coordinator"
                        : "Awaiting administrator clinical review"}
                    </small>
                  </div>
                </div>

                <div className={`timeline-item ${["DONOR_ASSIGNED", "COMPLETED"].includes(activeRequest.status) ? "complete" : activeRequest.status === "MATCHING" ? "current" : ""}`}>
                  <span>{["DONOR_ASSIGNED", "COMPLETED"].includes(activeRequest.status) ? "✓" : activeRequest.status === "MATCHING" ? "●" : "○"}</span>
                  <div>
                    <strong>3. Algorithmic Donor Matching</strong>
                    <small>
                      {["DONOR_ASSIGNED", "COMPLETED"].includes(activeRequest.status)
                        ? "Matching engine ranked compatible donors; broadcast alert sent"
                        : activeRequest.status === "MATCHING"
                        ? "Scanning active verified donors in proximity radius"
                        : "Pending administrative approval"}
                    </small>
                  </div>
                </div>

                <div className={`timeline-item ${activeRequest.status === "COMPLETED" ? "complete" : activeRequest.status === "DONOR_ASSIGNED" ? "current" : ""}`}>
                  <span>{activeRequest.status === "COMPLETED" ? "✓" : activeRequest.status === "DONOR_ASSIGNED" ? "●" : "○"}</span>
                  <div>
                    <strong>4. Donor Response &amp; Assignment</strong>
                    <small>
                      {activeRequest.status === "COMPLETED"
                        ? "Donor arrived at facility; sample collected"
                        : activeRequest.status === "DONOR_ASSIGNED"
                        ? `Assigned donor: ${activeRequest.assigned_donor?.name || "Active"} in transit`
                        : "Awaiting donor confirmation via emergency alerts"}
                    </small>
                  </div>
                </div>

                <div className={`timeline-item ${activeRequest.status === "COMPLETED" ? "complete" : ""}`}>
                  <span>{activeRequest.status === "COMPLETED" ? "✓" : "○"}</span>
                  <div>
                    <strong>5. Hospital Coordination &amp; Transfusion Completion</strong>
                    <small>
                      {activeRequest.status === "COMPLETED"
                        ? "Transfusion successfully finalized with attending clinical staff"
                        : "Final clinical completion stage"}
                    </small>
                  </div>
                </div>
              </div>
            </div>

            {/* ADMIN CONTROLS IF PENDING */}
            {currentUser.role === "ADMIN" && activeRequest.status === "PENDING_ADMIN" && (
              <div className="panel" style={{ marginTop: "18px", border: "1px solid #fed7aa", background: "#fffaf0" }}>
                <h4 style={{ margin: "0 0 8px", color: "#9a3412" }}>🛡️ Admin Action Required</h4>
                <p style={{ margin: "0 0 14px", fontSize: "12px", color: "#7c2d12" }}>
                  Verify the clinical authenticity of this request. Approving will run the intelligent donor matching engine.
                </p>
                <div className="action-buttons">
                  <button
                    className="approve-btn"
                    onClick={() => handleApproveRequest(activeRequest.id)}
                    disabled={loading}
                  >
                    ✓ Approve Request &amp; Run Matching Engine
                  </button>
                  <button
                    className="reject-btn"
                    onClick={(e) => handleOpenRejectModal(activeRequest, e)}
                    disabled={loading}
                  >
                    ✕ Reject with Remarks
                  </button>
                </div>
              </div>
            )}

            {/* ADMIN / RECIPIENT CONTROL IF DONOR ASSIGNED */}
            {(currentUser.role === "ADMIN" || currentUser.role === "RECIPIENT") && activeRequest.status === "DONOR_ASSIGNED" && (
              <div className="panel" style={{ marginTop: "18px", border: "1px solid #a7f3d0", background: "#f0fdf4" }}>
                <h4 style={{ margin: "0 0 8px", color: "#065f46" }}>✓ Donor Assigned &amp; In Transit</h4>
                <p style={{ margin: "0 0 14px", fontSize: "12px", color: "#047857" }}>
                  Donor has accepted and coordinated with the receiving hospital blood bank.
                </p>
                <button
                  className="complete-btn"
                  onClick={() => handleCompleteRequest(activeRequest.id)}
                  disabled={loading}
                >
                  ✓ Mark Request as Completed
                </button>
              </div>
            )}

            {/* ASSIGNED DONOR CARD (IF ASSIGNED) */}
            {activeRequest.assigned_donor && (
              <div className="panel" style={{ marginTop: "18px" }}>
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">ASSIGNED HERO DONOR</span>
                    <h3>{activeRequest.assigned_donor.name}</h3>
                  </div>
                  <span className="status-badge assigned">Accepted</span>
                </div>

                <div className="donor-card" style={{ border: 0, padding: 0 }}>
                  <div className="donor-blood">
                    <div>
                      <span>Blood Group</span>
                      <strong>{BLOOD_GROUP_TO_DISPLAY[activeRequest.assigned_donor.blood_group] || activeRequest.assigned_donor.blood_group}</strong>
                    </div>
                    <div>
                      <span>Distance to Patient</span>
                      <strong>📍 {activeRequest.assigned_donor.distance_km} km away</strong>
                    </div>
                    <div>
                      <span>Compatibility Score</span>
                      <strong style={{ color: "#16a34a" }}>{activeRequest.assigned_donor.match_score}% Match</strong>
                    </div>
                    <div>
                      <span>Contact Coordination</span>
                      <strong>{activeRequest.assigned_donor.phone || "Hospital Despatch Coordinator"}</strong>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* MATCHES LIST (IF AVAILABLE) */}
            {activeRequest.matches && activeRequest.matches.length > 0 && (
              <div className="panel" style={{ marginTop: "18px" }}>
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">MATCHING ENGINE RESULTS</span>
                    <h3>Ranked Compatible Donors ({activeRequest.matches.length})</h3>
                  </div>
                  <span className="ai-badge">Algorithmic</span>
                </div>

                <div className="donor-grid">
                  {activeRequest.matches.map((m) => (
                    <div className="donor-card" key={m.id}>
                      <div className="donor-top">
                        <div className="donor-avatar">{m.donor_name.charAt(0)}</div>
                        <div className="donor-name">
                          <strong>{m.donor_name}</strong>
                          <span>Rank #{m.priority_rank} Priority</span>
                        </div>
                        <div className="score">
                          <strong>{m.match_score}%</strong>
                          <span>Match</span>
                        </div>
                      </div>

                      <div className="donor-blood">
                        <div>
                          <span>Blood Group</span>
                          <strong>{BLOOD_GROUP_TO_DISPLAY[m.blood_group] || m.blood_group}</strong>
                        </div>
                        <div>
                          <span>Distance</span>
                          <strong>📍 {m.distance_km} km</strong>
                        </div>
                      </div>

                      <div className="donor-checks">
                        <span>✓ Compatible</span>
                        <span>✓ Available</span>
                        <span>✓ {m.status}</span>
                      </div>

                      {/* PRIVACY-AWARE CONTACT LINE */}
                      <div style={{ margin: "8px 0", fontSize: "10px", color: "#64748b" }}>
                        🔒 Contact: <em>Available upon dispatch &amp; clinical verification</em>
                      </div>

                      <div className="donor-footer">
                        <span>Est. travel: {m.estimated_travel_minutes} mins</span>
                        <span className={`status-badge ${m.status === "ACCEPTED" ? "assigned" : "pending"}`}>
                          {m.status}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <button className="back-btn" onClick={() => setScreen("dashboard")}>
              ← Back to Dashboard
            </button>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: DONOR EMERGENCY ALERTS (DONOR ROLE)
            ---------------------------------------------------- */}
        {screen === "donor-alerts" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">EMERGENCY DISPATCH</span>
                <h3>Incoming Emergency Blood Matches</h3>
                <p>
                  Emergency requests matching your blood group ({donorProfile?.blood_group ? BLOOD_GROUP_TO_DISPLAY[donorProfile.blood_group] : "O+"}).
                </p>
              </div>

              <div className="toggle-switch">
                <button
                  className={`toggle-btn ${donorAvailable ? "on" : "off"}`}
                  onClick={handleToggleAvailability}
                  disabled={loading}
                >
                  {donorAvailable ? "✓ Available Now" : "✕ Do Not Disturb"}
                </button>
              </div>
            </div>

            {donorMatches.length === 0 ? (
              <div className="panel" style={{ marginTop: "18px" }}>
                <div className="empty-state">
                  <span>🩸</span>
                  <h3>No Active Emergency Alerts</h3>
                  <p>You will be alerted instantly when a nearby patient requires your blood group.</p>
                </div>
              </div>
            ) : (
              <div className="donor-grid" style={{ marginTop: "18px" }}>
                {donorMatches.map((m) => (
                  <div className="donor-card" key={m.match_id} style={{ borderColor: m.urgency === "CRITICAL" ? "#fca5a5" : "#e5e6e9" }}>
                    <div className="donor-top">
                      <div className="donor-avatar" style={{ background: "#fee2e2", color: "#dc2626" }}>
                        {BLOOD_GROUP_TO_DISPLAY[m.blood_group] || m.blood_group}
                      </div>

                      <div className="donor-name">
                        <strong>{m.hospital_name}</strong>
                        <span>{m.hospital_city} • Urgency: {m.urgency}</span>
                      </div>

                      <div className="score">
                        <strong>{m.match_score}%</strong>
                        <span>Match</span>
                      </div>
                    </div>

                    <div className="donor-blood">
                      <div>
                        <span>Required</span>
                        <strong>{m.units_required} Units</strong>
                      </div>
                      <div>
                        <span>Distance</span>
                        <strong>📍 {m.distance_km} km away</strong>
                      </div>
                    </div>

                    {m.medical_reason && (
                      <div style={{ fontSize: "10px", color: "#555", margin: "8px 0" }}>
                        Diagnosis: <em>{m.medical_reason}</em>
                      </div>
                    )}

                    <div className="donor-footer">
                      <span>Status: {m.match_status}</span>

                      {m.match_status === "NOTIFIED" ? (
                        <div style={{ display: "flex", gap: "6px" }}>
                          <button
                            className="select-btn"
                            style={{ background: "#dc2626" }}
                            onClick={() => handleDonorRespond(m.match_id, "ACCEPTED")}
                            disabled={loading}
                          >
                            Accept Request 🩸
                          </button>
                          <button
                            className="select-btn"
                            style={{ background: "#6b7280" }}
                            onClick={() => handleDonorRespond(m.match_id, "DECLINED")}
                            disabled={loading}
                          >
                            Decline
                          </button>
                        </div>
                      ) : (
                        <span className={`status-badge ${m.match_status === "ACCEPTED" ? "assigned" : "rejected"}`}>
                          {m.match_status}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: ADMIN QUEUE (ADMIN ROLE)
            ---------------------------------------------------- */}
        {screen === "admin-queue" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">ADMINISTRATIVE AUDIT QUEUE</span>
                <h3>Emergency Blood Verification Queue</h3>
                <p>Verify medical requests before broadcasting dispatch to network donors.</p>
              </div>

              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {["ALL", "PENDING_ADMIN", "MATCHING", "DONOR_ASSIGNED", "COMPLETED", "REJECTED"].map((st) => (
                  <button
                    key={st}
                    className="demo-btn"
                    style={{ background: adminFilter === st ? "#e52b38" : "#1e2027", color: "white" }}
                    onClick={() => setAdminFilter(st)}
                  >
                    {st.replace("_", " ")}
                  </button>
                ))}
              </div>
            </div>

            <div className="panel" style={{ marginTop: "18px" }}>
              {requests
                .filter((r) => (adminFilter === "ALL" ? true : r.status === adminFilter))
                .map((req) => (
                  <div
                    key={req.id}
                    className="request-row"
                    style={{ alignItems: "center", gridTemplateColumns: "50px 1fr 140px 180px" }}
                  >
                    <div className="blood-circle">{BLOOD_GROUP_TO_DISPLAY[req.blood_group] || req.blood_group}</div>

                    <div className="request-info">
                      <strong>
                        {req.request_code} • {req.units_required} Units Required ({req.urgency})
                      </strong>
                      <span>
                        Hospital: {req.hospital_name} • Patient Location: {req.hospital_city}
                      </span>
                    </div>

                    <div>
                      <span className={`status-badge ${req.status === "PENDING_ADMIN" ? "pending" : req.status === "MATCHING" ? "matching" : req.status === "DONOR_ASSIGNED" ? "assigned" : req.status === "COMPLETED" ? "completed" : "rejected"}`}>
                        {req.status.replace("_", " ")}
                      </span>
                    </div>

                    <div style={{ display: "flex", gap: "6px", justifyContent: "flex-end" }}>
                      {req.status === "PENDING_ADMIN" ? (
                        <>
                          <button
                            className="approve-btn"
                            onClick={() => handleApproveRequest(req.id)}
                            disabled={loading}
                          >
                            ✓ Approve
                          </button>
                          <button
                            className="reject-btn"
                            onClick={(e) => handleOpenRejectModal(req, e)}
                            disabled={loading}
                            title="Reject Request with Remarks"
                          >
                            ✕ Reject
                          </button>
                        </>
                      ) : (
                        <button
                          className="secondary-btn"
                          onClick={() => viewRequestDetail(req)}
                        >
                          View Details →
                        </button>
                      )}
                    </div>
                  </div>
                ))}
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: HOSPITALS LIST
            ---------------------------------------------------- */}
        {screen === "hospitals" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">HEALTHCARE INFRASTRUCTURE</span>
                <h3>Verified Network Hospitals &amp; Blood Centers</h3>
                <p>Geo-coordinated healthcare facilities participating in HemoGO response.</p>
              </div>

              <div className="match-blood">
                <span>Total Active</span>
                <strong>{hospitals.length}</strong>
              </div>
            </div>

            <div className="donor-grid" style={{ marginTop: "18px" }}>
              {hospitals.map((h) => (
                <div className="donor-card" key={h.id}>
                  <div className="donor-top">
                    <div className="donor-avatar" style={{ background: "#e0f2fe", color: "#0369a1" }}>🏥</div>
                    <div className="donor-name">
                      <strong>{h.name}</strong>
                      <span>{h.city}, {h.state}</span>
                    </div>
                  </div>

                  <div style={{ margin: "14px 0", fontSize: "11px", color: "#555" }}>
                    <p style={{ margin: "4px 0" }}>📍 {h.address_line}</p>
                    <p style={{ margin: "4px 0" }}>📞 {h.phone || "Emergency Desk"}</p>
                    <p style={{ margin: "4px 0", fontFamily: "monospace", fontSize: "10px", color: "#888" }}>
                      GPS: {h.latitude}, {h.longitude}
                    </p>
                  </div>

                  <div className="donor-checks">
                    <span>✓ Verified Center</span>
                    <span>✓ 24/7 Blood Bank</span>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: USER PROFILE
            ---------------------------------------------------- */}
        {screen === "profile" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">USER PROFILE</span>
                <h3>{currentUser.full_name}</h3>
                <p>{currentUser.email} • Registered Role: {currentUser.role}</p>
              </div>
              <button className="primary-btn" onClick={handleOpenEditProfile}>
                ✏️ Edit Profile
              </button>
            </div>

            <div className="dashboard-grid" style={{ marginTop: "20px" }}>
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">ACCOUNT INFORMATION</span>
                    <h3>Identity &amp; Contact</h3>
                  </div>
                  <span className="status-badge assigned">Active</span>
                </div>
                <div className="profile-details-list">
                  <div className="detail-item">
                    <span>Full Legal Name</span>
                    <strong>{currentUser.full_name}</strong>
                  </div>
                  <div className="detail-item">
                    <span>Email Address</span>
                    <strong>{currentUser.email}</strong>
                  </div>
                  <div className="detail-item">
                    <span>Phone Number</span>
                    <strong>{currentUser.phone || "Not configured"}</strong>
                  </div>
                  <div className="detail-item">
                    <span>System Role</span>
                    <strong>{currentUser.role}</strong>
                  </div>
                  <div className="detail-item">
                    <span>Account Status</span>
                    <strong style={{ color: "#16a34a" }}>Verified</strong>
                  </div>
                </div>
              </div>

              {currentUser.role === "DONOR" ? (
                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <span className="eyebrow">CLINICAL DONOR PROFILE</span>
                      <h3>Blood &amp; Eligibility</h3>
                    </div>
                    <span className="ai-badge">{donorProfile?.donor_status || "ACTIVE"}</span>
                  </div>
                  <div className="profile-details-list">
                    <div className="detail-item">
                      <span>Blood Group</span>
                      <strong className="red-text">
                        {donorProfile?.blood_group ? (BLOOD_GROUP_TO_DISPLAY[donorProfile.blood_group] || donorProfile.blood_group) : "O+"}
                      </strong>
                    </div>
                    <div className="detail-item">
                      <span>Date of Birth</span>
                      <strong>{donorProfile?.date_of_birth || "Not recorded"}</strong>
                    </div>
                    <div className="detail-item">
                      <span>Gender</span>
                      <strong>{donorProfile?.gender || "Not specified"}</strong>
                    </div>
                    <div className="detail-item">
                      <span>Emergency Availability</span>
                      <strong style={{ color: donorAvailable ? "#16a34a" : "#dc2626" }}>
                        {donorAvailable ? "Available for Matches" : "Unavailable (DND)"}
                      </strong>
                    </div>
                    <div className="detail-item">
                      <span>Do Not Disturb (DND)</span>
                      <strong>{donorProfile?.dnd_enabled ? "Enabled (Silent Alerts)" : "Disabled (Receiving Alerts)"}</strong>
                    </div>
                    <div className="detail-item">
                      <span>Registered Location</span>
                      <strong>GPS: {donorProfile?.latitude || 17.4120}, {donorProfile?.longitude || 78.4080}</strong>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="panel">
                  <div className="panel-header">
                    <div>
                      <span className="eyebrow">PATIENT / RECIPIENT PROFILE</span>
                      <h3>Medical &amp; Emergency Info</h3>
                    </div>
                    <span className="count-badge">Recipient</span>
                  </div>
                  <div className="profile-details-list">
                    <div className="detail-item">
                      <span>Blood Group</span>
                      <strong className="red-text">
                        {userProfile?.recipient_details?.blood_group ? (BLOOD_GROUP_TO_DISPLAY[userProfile.recipient_details.blood_group] || userProfile.recipient_details.blood_group) : "O+"}
                      </strong>
                    </div>
                    <div className="detail-item">
                      <span>Date of Birth</span>
                      <strong>{userProfile?.recipient_details?.date_of_birth || "Not recorded"}</strong>
                    </div>
                    <div className="detail-item">
                      <span>Gender</span>
                      <strong>{userProfile?.recipient_details?.gender || "Not specified"}</strong>
                    </div>
                    <div className="detail-item">
                      <span>Emergency Contact Name</span>
                      <strong>{userProfile?.recipient_details?.emergency_contact_name || "None added"}</strong>
                    </div>
                    <div className="detail-item">
                      <span>Emergency Contact Phone</span>
                      <strong>{userProfile?.recipient_details?.emergency_contact_phone || "None added"}</strong>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: DEDICATED DONOR PROFILE
            ---------------------------------------------------- */}
        {screen === "donor-profile" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">CLINICAL PROFILE • DONOR ID #{donorProfile?.id || currentUser.id}</span>
                <h3>Donor Medical Profile &amp; Standby Controls</h3>
                <p>Managed directly via clinical database and emergency dispatch rules.</p>
              </div>

              <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                <button
                  className={`toggle-btn ${donorAvailable ? "on" : "off"}`}
                  onClick={handleToggleAvailability}
                  disabled={loading}
                >
                  {donorAvailable ? "✓ Standby: Available" : "✕ Standby: Inactive"}
                </button>
                <button className="primary-btn" onClick={handleOpenEditProfile}>
                  ✏️ Edit Profile
                </button>
              </div>
            </div>

            {/* AVAILABILITY & DND CONTROLS CARD */}
            <div className="availability-card" style={{ marginTop: "20px" }}>
              <div className="availability-info">
                <strong>Dispatch &amp; Alert Controls</strong>
                <span>
                  Toggle your emergency readiness or silent mode. When DND is enabled, our matching engine bypasses dispatch notifications to you.
                </span>
              </div>
              <div style={{ display: "flex", gap: "10px" }}>
                <button
                  className={`toggle-btn ${donorAvailable ? "on" : "off"}`}
                  onClick={handleToggleAvailability}
                  disabled={loading}
                >
                  {donorAvailable ? "Available Now" : "Unavailable"}
                </button>
                <button
                  className="demo-btn"
                  style={{ background: donorProfile?.dnd_enabled ? "#e52b38" : "#334155", color: "white" }}
                  onClick={handleToggleDND}
                  disabled={loading}
                >
                  {donorProfile?.dnd_enabled ? "🔕 DND Enabled" : "🔔 DND Disabled"}
                </button>
              </div>
            </div>

            <div className="dashboard-grid" style={{ marginTop: "20px" }}>
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">BIOLOGICAL DETAILS</span>
                    <h3>Clinical Compatibility</h3>
                  </div>
                  <span className="status-badge assigned">{donorProfile?.donor_status || "ACTIVE"}</span>
                </div>
                <div className="profile-details-list">
                  <div className="detail-item">
                    <span>Blood Group</span>
                    <strong className="red-text" style={{ fontSize: "18px" }}>
                      {donorProfile?.blood_group ? (BLOOD_GROUP_TO_DISPLAY[donorProfile.blood_group] || donorProfile.blood_group) : "O+"}
                    </strong>
                  </div>
                  <div className="detail-item">
                    <span>Date of Birth</span>
                    <strong>{donorProfile?.date_of_birth || "2000-01-01"}</strong>
                  </div>
                  <div className="detail-item">
                    <span>Gender</span>
                    <strong>{donorProfile?.gender || "MALE"}</strong>
                  </div>
                  <div className="detail-item">
                    <span>Eligible for Whole Blood</span>
                    <strong style={{ color: "#16a34a" }}>✓ Eligible</strong>
                  </div>
                  <div className="detail-item">
                    <span>Last Donation Date</span>
                    <strong>No prior donation on file</strong>
                  </div>
                </div>
              </div>

              <div className="panel">
                <div className="panel-header">
                  <div>
                    <span className="eyebrow">GEOLOCATION DISPATCH</span>
                    <h3>Response Radius &amp; Location</h3>
                  </div>
                  <span className="ai-badge">GPS Verified</span>
                </div>
                <div className="profile-details-list">
                  <div className="detail-item">
                    <span>Dispatch Coordinates</span>
                    <strong>{donorProfile?.latitude || 17.4120}° N, {donorProfile?.longitude || 78.4080}° E</strong>
                  </div>
                  <div className="detail-item">
                    <span>City Hub</span>
                    <strong>Hyderabad Metropolitan Region</strong>
                  </div>
                  <div className="detail-item">
                    <span>Response Readiness</span>
                    <strong style={{ color: donorAvailable ? "#16a34a" : "#64748b" }}>
                      {donorAvailable ? "Ready for High-Urgency Dispatch" : "Temporarily Offline"}
                    </strong>
                  </div>
                  <div className="detail-item">
                    <span>Active Matches in Queue</span>
                    <strong>{donorMatches.length} emergency alerts</strong>
                  </div>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: SYSTEM NOTIFICATIONS
            ---------------------------------------------------- */}
        {screen === "notifications" && (
          <section className="content">
            <div className="match-summary">
              <div>
                <span className="eyebrow">NOTIFICATIONS</span>
                <h3>System Notification Center</h3>
                <p>Live alerts regarding emergency requests, dispatch matches, and coordination.</p>
              </div>

              {unreadNotificationsCount > 0 && (
                <button className="primary-btn" onClick={handleMarkAllNotifsRead} disabled={loading}>
                  ✓ Mark All as Read ({unreadNotificationsCount})
                </button>
              )}
            </div>

            <div className="panel" style={{ marginTop: "20px" }}>
              <div className="panel-header">
                <div>
                  <span className="eyebrow">LOG OF ALERTS</span>
                  <h3>All Notifications ({notifications.length})</h3>
                </div>
              </div>

              {notifications.length === 0 ? (
                <div className="empty-state">
                  <span>🔔</span>
                  <h3>No notifications</h3>
                  <p>You have no notifications registered at this time.</p>
                </div>
              ) : (
                <div className="full-notif-list">
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      className={`notification-item full-row ${!n.is_read ? "unread" : ""}`}
                      onClick={(e) => handleMarkNotifRead(n.id, e)}
                      style={{ cursor: "pointer" }}
                    >
                      <div className="notif-icon-circle">
                        {n.type === "BLOOD_REQUEST" ? "🚨" : n.type === "DONOR_MATCH" ? "🩸" : n.type === "REQUEST_APPROVAL" ? "🛡️" : n.type === "DONATION_UPDATE" ? "♥" : "ℹ️"}
                      </div>
                      <div className="notif-content" style={{ flex: 1 }}>
                        <div className="notif-title-row">
                          <strong>{n.title}</strong>
                          {!n.is_read && <span className="status-badge pending">UNREAD</span>}
                        </div>
                        <p className="notif-msg" style={{ margin: "4px 0", color: "#334155" }}>{n.message}</p>
                        <span className="notif-time" style={{ color: "#94a3b8", fontSize: "11px" }}>
                          {n.created_at ? new Date(n.created_at).toLocaleString() : ""}
                        </span>
                      </div>
                      {!n.is_read && (
                        <button
                          className="secondary-btn"
                          style={{ padding: "6px 12px", fontSize: "11px" }}
                          onClick={(e) => handleMarkNotifRead(n.id, e)}
                        >
                          Mark read
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        )}

        {/* ----------------------------------------------------
            SCREEN: SETTINGS
            ---------------------------------------------------- */}
        {screen === "settings" && (
          <section className="content narrow">
            <div className="match-summary">
              <div>
                <span className="eyebrow">PREFERENCES</span>
                <h3>Platform &amp; Alert Settings</h3>
                <p>Configure notification delivery and algorithmic dispatch boundaries.</p>
              </div>
            </div>

            <form onSubmit={handleSaveSettings} style={{ marginTop: "20px" }}>
              <div className="settings-section">
                <h3>Notification Channels</h3>
                <p>Choose which channels you want to receive emergency blood alerts through.</p>

                <div className="settings-row">
                  <div className="settings-row-text">
                    <strong>SMS Emergency Broadcasts</strong>
                    <small>Receive critical SMS notifications when an urgent match occurs</small>
                  </div>
                  <input
                    type="checkbox"
                    checked={settingsData.notify_sms}
                    onChange={(e) => setSettingsData({ ...settingsData, notify_sms: e.target.checked })}
                  />
                </div>

                <div className="settings-row">
                  <div className="settings-row-text">
                    <strong>Email Summaries &amp; Receipts</strong>
                    <small>Receive detailed confirmation emails for approved requests and completions</small>
                  </div>
                  <input
                    type="checkbox"
                    checked={settingsData.notify_email}
                    onChange={(e) => setSettingsData({ ...settingsData, notify_email: e.target.checked })}
                  />
                </div>

                <div className="settings-row">
                  <div className="settings-row-text">
                    <strong>In-App Notifications</strong>
                    <small>Receive notifications within the HemoGO portal</small>
                  </div>
                  <input
                    type="checkbox"
                    checked={settingsData.notify_push}
                    onChange={(e) => setSettingsData({ ...settingsData, notify_push: e.target.checked })}
                  />
                </div>
              </div>

              <div className="settings-section">
                <h3>Dispatch Proximity &amp; Night Mode</h3>
                <p>Fine-tune algorithmic matching constraints for this account.</p>

                <div className="settings-row">
                  <div className="settings-row-text">
                    <strong>Maximum Travel Distance: {settingsData.max_travel_radius_km} km</strong>
                    <small>Only match with requests within this radius</small>
                  </div>
                  <input
                    type="range"
                    min="5"
                    max="50"
                    step="5"
                    value={settingsData.max_travel_radius_km}
                    onChange={(e) => setSettingsData({ ...settingsData, max_travel_radius_km: parseInt(e.target.value, 10) })}
                  />
                </div>

                <div className="settings-row">
                  <div className="settings-row-text">
                    <strong>Automated Night Standby (11:00 PM – 6:00 AM)</strong>
                    <small>Automatically mute non-critical alerts during late night hours</small>
                  </div>
                  <input
                    type="checkbox"
                    checked={settingsData.auto_dnd_night}
                    onChange={(e) => setSettingsData({ ...settingsData, auto_dnd_night: e.target.checked })}
                  />
                </div>
              </div>

              <div className="settings-section">
                <h3>Account &amp; Security</h3>
                <p>Your authentication is secured with standard Argon2 hashing &amp; JWT sessions.</p>

                <div className="settings-row">
                  <div className="settings-row-text">
                    <strong>Signed in as</strong>
                    <small>{currentUser.email} ({currentUser.role})</small>
                  </div>
                  <button type="button" className="logout-btn" onClick={handleLogout}>
                    Sign Out
                  </button>
                </div>
              </div>

              <div className="form-footer" style={{ marginTop: "20px" }}>
                <button type="submit" className="primary-btn" disabled={loading}>
                  {loading ? "Saving..." : "Save Preferences"}
                </button>
              </div>
            </form>
          </section>
        )}
      </main>

      {/* EDIT PROFILE MODAL */}
      {editProfileOpen && (
        <div className="modal-backdrop" onClick={() => setEditProfileOpen(false)}>
          <div className="modal-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>Edit Profile Information</h3>
            <p>Update your personal and clinical details stored in MySQL.</p>

            <form onSubmit={handleSaveProfile}>
              <div className="form-grid">
                <label className="full">
                  Full Name
                  <input
                    type="text"
                    required
                    value={editProfileData.full_name || ""}
                    onChange={(e) => setEditProfileData({ ...editProfileData, full_name: e.target.value })}
                  />
                </label>

                <label className="full">
                  Phone Number
                  <input
                    type="tel"
                    required
                    value={editProfileData.phone || ""}
                    onChange={(e) => setEditProfileData({ ...editProfileData, phone: e.target.value })}
                  />
                </label>

                <label>
                  Blood Group
                  <select
                    value={editProfileData.blood_group || "O_POSITIVE"}
                    onChange={(e) => setEditProfileData({ ...editProfileData, blood_group: e.target.value })}
                  >
                    <option value="O_POSITIVE">O+ (O Positive)</option>
                    <option value="O_NEGATIVE">O- (O Negative)</option>
                    <option value="A_POSITIVE">A+ (A Positive)</option>
                    <option value="A_NEGATIVE">A- (A Negative)</option>
                    <option value="B_POSITIVE">B+ (B Positive)</option>
                    <option value="B_NEGATIVE">B- (B Negative)</option>
                    <option value="AB_POSITIVE">AB+ (AB Positive)</option>
                    <option value="AB_NEGATIVE">AB- (AB Negative)</option>
                  </select>
                </label>

                <label>
                  Gender
                  <select
                    value={editProfileData.gender || "MALE"}
                    onChange={(e) => setEditProfileData({ ...editProfileData, gender: e.target.value })}
                  >
                    <option value="MALE">Male</option>
                    <option value="FEMALE">Female</option>
                    <option value="OTHER">Other</option>
                    <option value="PREFER_NOT_TO_SAY">Prefer not to say</option>
                  </select>
                </label>

                <label className="full">
                  Date of Birth
                  <input
                    type="date"
                    required
                    value={editProfileData.date_of_birth || "1998-01-01"}
                    onChange={(e) => setEditProfileData({ ...editProfileData, date_of_birth: e.target.value })}
                  />
                </label>

                {currentUser.role === "RECIPIENT" && (
                  <>
                    <label>
                      Emergency Contact Name
                      <input
                        type="text"
                        value={editProfileData.emergency_contact_name || ""}
                        onChange={(e) => setEditProfileData({ ...editProfileData, emergency_contact_name: e.target.value })}
                      />
                    </label>
                    <label>
                      Emergency Contact Phone
                      <input
                        type="tel"
                        value={editProfileData.emergency_contact_phone || ""}
                        onChange={(e) => setEditProfileData({ ...editProfileData, emergency_contact_phone: e.target.value })}
                      />
                    </label>
                  </>
                )}

                {currentUser.role === "DONOR" && (
                  <>
                    <label>
                      Latitude (GPS)
                      <input
                        type="number"
                        step="0.0001"
                        value={editProfileData.latitude || 17.4120}
                        onChange={(e) => setEditProfileData({ ...editProfileData, latitude: parseFloat(e.target.value) })}
                      />
                    </label>
                    <label>
                      Longitude (GPS)
                      <input
                        type="number"
                        step="0.0001"
                        value={editProfileData.longitude || 78.4080}
                        onChange={(e) => setEditProfileData({ ...editProfileData, longitude: parseFloat(e.target.value) })}
                      />
                    </label>
                  </>
                )}
              </div>

              <div className="modal-footer">
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => setEditProfileOpen(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="primary-btn"
                  disabled={loading}
                >
                  {loading ? "Saving..." : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ADMIN REJECT MODAL */}
      {adminRejectModal.open && (
        <div className="modal-backdrop" onClick={() => setAdminRejectModal({ open: false, reqId: null, reqCode: "", remarks: "" })}>
          <div className="modal-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>Reject Blood Request</h3>
            <p>
              Provide mandatory clinical remarks for rejecting request <strong>{adminRejectModal.reqCode}</strong>. The recipient will be notified.
            </p>

            <form onSubmit={handleAdminRejectSubmit}>
              <label className="label">
                Rejection Remarks / Reason *
                <textarea
                  required
                  rows={4}
                  style={{ width: "100%", marginTop: "8px", padding: "10px", borderRadius: "8px", border: "1px solid #cbd5e1" }}
                  placeholder="e.g. Duplicate hospital entry, patient stabilized, or clinical verification failed."
                  value={adminRejectModal.remarks}
                  onChange={(e) => setAdminRejectModal({ ...adminRejectModal, remarks: e.target.value })}
                />
              </label>

              <div className="modal-footer">
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => setAdminRejectModal({ open: false, reqId: null, reqCode: "", remarks: "" })}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="reject-btn"
                  style={{ padding: "10px 18px", borderRadius: "8px" }}
                  disabled={loading}
                >
                  {loading ? "Rejecting..." : "Confirm Rejection"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;