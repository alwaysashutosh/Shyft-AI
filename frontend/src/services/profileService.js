import apiClient from "@/services/apiClient";

/**
 * Business profile extraction, review, update, and completeness API client.
 */
export const profileService = {
  async extractProfile(businessId) {
    const response = await apiClient.post(
      `/profiles/extract/${encodeURIComponent(businessId)}`
    );
    return response.data;
  },

  async getProfile(businessId) {
    const response = await apiClient.get(
      `/profiles/${encodeURIComponent(businessId)}`
    );
    return response.data;
  },

  async updateProfile(businessId, payload) {
    const response = await apiClient.patch(
      `/profiles/${encodeURIComponent(businessId)}`,
      payload
    );
    return response.data;
  },

  async getCompleteness(businessId) {
    const response = await apiClient.get(
      `/profiles/${encodeURIComponent(businessId)}/completeness`
    );
    return response.data;
  },
};
