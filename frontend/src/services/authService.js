import apiClient, {
  clearStoredAuthSession,
  getStoredAuthToken,
  setStoredAuthSession,
} from "@/services/apiClient";

/**
 * Authentication, account profile, and demo usage API client.
 */
export const authService = {
  getToken: getStoredAuthToken,
  setSession: setStoredAuthSession,
  clearSession: clearStoredAuthSession,

  async register({ fullName, email, password, companyRole = null }) {
    const response = await apiClient.post("/auth/register", {
      full_name: fullName,
      email,
      password,
      ...(companyRole ? { company_role: companyRole } : {}),
    });
    const session = response.data;
    setStoredAuthSession(session.access_token, session.user);
    return session;
  },

  async login({ email, password }) {
    const response = await apiClient.post("/auth/login", { email, password });
    const session = response.data;
    setStoredAuthSession(session.access_token, session.user);
    return session;
  },

  async logout() {
    try {
      if (getStoredAuthToken()) {
        await apiClient.post("/auth/logout");
      }
    } finally {
      clearStoredAuthSession();
    }
  },

  async getMe() {
    const response = await apiClient.get("/auth/me");
    return response.data;
  },

  async updateAccount({ fullName, companyRole = null }) {
    const response = await apiClient.patch("/auth/me", {
      full_name: fullName,
      company_role: companyRole || null,
    });
    setStoredAuthSession(getStoredAuthToken(), response.data);
    return response.data;
  },

  async getUsage() {
    const response = await apiClient.get("/auth/usage");
    return response.data;
  },
};
