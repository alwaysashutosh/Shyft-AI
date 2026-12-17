import apiClient from "@/services/apiClient";

/**
 * Website specification generation, retrieval, and regeneration API client.
 */
export const websiteService = {
  async generateWebsite(businessId, preferences = null) {
    const payload = { business_id: businessId };
    if (preferences) {
      payload.preferences = preferences;
    }
    const response = await apiClient.post("/websites/generate", payload);
    return response.data;
  },

  async getWebsite(websiteId, version = null) {
    const query = version ? `?version=${encodeURIComponent(version)}` : "";
    const response = await apiClient.get(
      `/websites/${encodeURIComponent(websiteId)}${query}`
    );
    return response.data;
  },

  async listBusinessWebsites(businessId) {
    const response = await apiClient.get(
      `/websites/business/${encodeURIComponent(businessId)}`
    );
    return response.data;
  },

  async regenerateWebsite(websiteId, preferences = null) {
    const payload = preferences ? { preferences } : {};
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/regenerate`,
      payload
    );
    return response.data;
  },

  async getEditorBundle(websiteId) {
    const response = await apiClient.get(
      `/websites/${encodeURIComponent(websiteId)}/editor`
    );
    return response.data;
  },

  async updateWebsite(websiteId, payload) {
    const response = await apiClient.patch(
      `/websites/${encodeURIComponent(websiteId)}`,
      payload
    );
    return response.data;
  },

  async listVersions(websiteId) {
    const response = await apiClient.get(
      `/websites/${encodeURIComponent(websiteId)}/versions`
    );
    return response.data;
  },

  async restoreVersion(websiteId, versionId) {
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/versions/${encodeURIComponent(versionId)}/restore`
    );
    return response.data;
  },
};
