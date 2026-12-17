import apiClient from "@/services/apiClient";

/**
 * Media asset upload and retrieval API client.
 */
export const assetService = {
  async uploadImage({ file, businessId, websiteId = null, onProgress = null }) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("business_id", businessId);
    if (websiteId) {
      formData.append("website_id", websiteId);
    }

    const response = await apiClient.post("/assets/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percent = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          onProgress(percent);
        }
      },
    });
    return response.data;
  },

  async listBusinessAssets(businessId) {
    const response = await apiClient.get(
      `/assets/business/${encodeURIComponent(businessId)}`
    );
    return response.data;
  },

  async prepareWebsiteImages(websiteId, { businessId, preferredModelId = null }) {
    const response = await apiClient.post(
      `/assets/generation/website/${encodeURIComponent(websiteId)}/prepare`,
      {
        business_id: businessId,
        ...(preferredModelId ? { preferred_model_id: preferredModelId } : {}),
      }
    );
    return response.data;
  },

  async submitWebsiteImages(
    websiteId,
    {
      businessId,
      preferredModelId = null,
      heroPrompt = null,
      supportingPrompt = null,
      explicitApproval = false,
    }
  ) {
    const response = await apiClient.post(
      `/assets/generation/website/${encodeURIComponent(websiteId)}/submit`,
      {
        business_id: businessId,
        ...(preferredModelId ? { preferred_model_id: preferredModelId } : {}),
        ...(heroPrompt ? { hero_prompt: heroPrompt } : {}),
        ...(supportingPrompt ? { supporting_prompt: supportingPrompt } : {}),
        explicit_approval: Boolean(explicitApproval),
      }
    );
    return response.data;
  },

  async getWebsiteImagesStatus(websiteId, { businessId }) {
    const response = await apiClient.get(
      `/assets/generation/website/${encodeURIComponent(websiteId)}/status`,
      {
        params: { business_id: businessId },
      }
    );
    return response.data;
  },

  async applyWebsiteImages(websiteId, { businessId, expectedVersion = null }) {
    const response = await apiClient.post(
      `/assets/generation/website/${encodeURIComponent(websiteId)}/apply`,
      {
        business_id: businessId,
        ...(expectedVersion ? { expected_version: expectedVersion } : {}),
      }
    );
    return response.data;
  },
};
