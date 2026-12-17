import apiClient from "@/services/apiClient";

/**
 * Health check API calls for verifying API availability and MongoDB connectivity.
 */
export const healthService = {
  async getApiHealth() {
    const response = await apiClient.get("/health");
    return response.data;
  },

  async getDatabaseHealth() {
    const response = await apiClient.get("/health/database");
    return response.data;
  },
};
