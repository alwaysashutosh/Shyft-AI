import apiClient from "@/services/apiClient";

/**
 * Discovery conversation API service.
 */
export const discoveryService = {
  async startDiscovery(businessId) {
    const response = await apiClient.post("/discovery/start", {
      business_id: businessId,
    });
    return response.data;
  },

  async submitAnswer({ conversationId, questionId, answer }) {
    const response = await apiClient.post("/discovery/answer", {
      conversation_id: conversationId,
      question_id: questionId,
      answer,
    });
    return response.data;
  },

  async getConversation(conversationId) {
    const response = await apiClient.get(
      `/discovery/${encodeURIComponent(conversationId)}`
    );
    return response.data;
  },

  async getProgress(conversationId) {
    const response = await apiClient.get(
      `/discovery/${encodeURIComponent(conversationId)}/progress`
    );
    return response.data;
  },
};
