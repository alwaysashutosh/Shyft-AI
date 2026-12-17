import apiClient from "@/services/apiClient";

/**
 * Business onboarding API service.
 */
export const businessService = {
  async createBusiness(payload) {
    const response = await apiClient.post("/businesses", payload);
    return response.data;
  },

  async listMyBusinesses() {
    const response = await apiClient.get("/businesses");
    return response.data;
  },

  async getBusinessById(businessId) {
    const response = await apiClient.get(`/businesses/${encodeURIComponent(businessId)}`);
    return response.data;
  },
};
