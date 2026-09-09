// HemoGO API Client Service

const API_BASE = "/api";

export function getToken() {
  return localStorage.getItem("hemogo_token");
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("hemogo_token", token);
  } else {
    localStorage.removeItem("hemogo_token");
  }
}

export async function apiRequest(endpoint, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // If token is invalid or expired, clear it
    if (token) {
      setToken(null);
    }
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const errorMsg = data.detail || data.message || `Request failed with status ${response.status}`;
    const err = new Error(errorMsg);
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}

// ==========================================
// VALUE MAPPING UTILITIES
// ==========================================

export const BLOOD_GROUP_TO_BACKEND = {
  "O+": "O_POSITIVE",
  "O-": "O_NEGATIVE",
  "A+": "A_POSITIVE",
  "A-": "A_NEGATIVE",
  "B+": "B_POSITIVE",
  "B-": "B_NEGATIVE",
  "AB+": "AB_POSITIVE",
  "AB-": "AB_NEGATIVE",
};

export const BLOOD_GROUP_TO_DISPLAY = {
  "O_POSITIVE": "O+",
  "O_NEGATIVE": "O-",
  "A_POSITIVE": "A+",
  "A_NEGATIVE": "A-",
  "B_POSITIVE": "B+",
  "B_NEGATIVE": "B-",
  "AB_POSITIVE": "AB+",
  "AB_NEGATIVE": "AB-",
};

export const URGENCY_TO_BACKEND = {
  "CRITICAL": "CRITICAL",
  "EMERGENCY": "EMERGENCY",
  "GENERAL": "GENERAL",
};

// ==========================================
// API MODULES
// ==========================================

export const authApi = {
  login: (email, password) =>
    apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  register: (payload) =>
    apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getMe: () => apiRequest("/auth/me"),

  logout: () => {
    setToken(null);
  },
};

export const hospitalApi = {
  getHospitals: () => apiRequest("/hospitals"),
};

export const statsApi = {
  getStats: () => apiRequest("/stats"),
};

export const requestApi = {
  create: (payload) =>
    apiRequest("/requests", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getRequests: (statusFilter) => {
    const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
    return apiRequest(`/requests${query}`);
  },

  getById: (id) => apiRequest(`/requests/${id}`),

  approve: (id, remarks) =>
    apiRequest(`/requests/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ remarks: remarks || "Approved by emergency response admin" }),
    }),

  reject: (id, remarks) =>
    apiRequest(`/requests/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ remarks: remarks || "Declined by emergency response admin" }),
    }),

  complete: (id) =>
    apiRequest(`/requests/${id}/complete`, {
      method: "POST",
    }),
};

export const notificationApi = {
  getNotifications: () => apiRequest("/notifications"),
  markAsRead: (id) =>
    apiRequest(`/notifications/${id}/read`, {
      method: "PUT",
    }),
  markAllRead: () =>
    apiRequest("/notifications/read-all", {
      method: "PUT",
    }),
};

export const userApi = {
  getProfile: () => apiRequest("/users/profile"),
  updateProfile: (data) =>
    apiRequest("/users/profile", {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  updateSettings: (data) =>
    apiRequest("/users/settings", {
      method: "PUT",
      body: JSON.stringify(data),
    }),
};

export const donorApi = {
  getProfile: () => apiRequest("/donor/profile"),

  updateProfile: (data) =>
    apiRequest("/donor/profile", {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  getAvailability: () => apiRequest("/donor/availability"),

  updateAvailability: (arg1, arg2) => {
    // Supports updateAvailability({ is_available: true, dnd_enabled: false })
    // or updateAvailability(true, false)
    if (typeof arg1 === "object" && arg1 !== null) {
      return apiRequest("/donor/availability", {
        method: "PUT",
        body: JSON.stringify(arg1),
      });
    }
    const isAvail = Boolean(arg1);
    const dnd = Boolean(arg2);
    return apiRequest("/donor/availability", {
      method: "PUT",
      body: JSON.stringify({ is_available: isAvail, dnd_enabled: dnd }),
    });
  },

  getMatches: () => apiRequest("/donor/matches"),

  respondMatch: (matchId, response, reason = null) =>
    apiRequest(`/donor/matches/${matchId}/respond`, {
      method: "POST",
      body: JSON.stringify({ response, reason }),
    }),
};
