import apiClient from "@/services/apiClient";

/**
 * Client-side helper to normalize a website slug identically to backend rules.
 */
export function normalizeClientSlug(rawValue = "") {
  return String(rawValue)
    .trim()
    .toLowerCase()
    .replace(/[\s_.]+/g, "-")
    .replace(/[^a-z0-9-]/g, "")
    .replace(/-{2,}/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60)
    .replace(/-+$/g, "");
}

/**
 * Build full shareable public URL for a published slug.
 */
export function buildPublicSiteUrl(slug) {
  if (!slug) return "";
  const origin =
    typeof window !== "undefined" && window.location?.origin
      ? window.location.origin
      : "";
  return `${origin}/site/${encodeURIComponent(slug)}`;
}

/**
 * Publishing, slug management, dashboard, and public site API client.
 */
export const publishingService = {
  async getDashboardWebsites(businessId = null, includeArchived = true) {
    const params = new URLSearchParams();
    if (businessId) params.set("business_id", businessId);
    params.set("include_archived", includeArchived ? "true" : "false");
    const response = await apiClient.get(`/websites/dashboard?${params.toString()}`);
    return response.data;
  },

  async getBusinessWebsites(businessId) {
    const response = await apiClient.get(
      `/businesses/${encodeURIComponent(businessId)}/websites`
    );
    return response.data;
  },

  async getPublishStatus(websiteId) {
    const response = await apiClient.get(
      `/websites/${encodeURIComponent(websiteId)}/publish-status`
    );
    return response.data;
  },

  async publishWebsite(websiteId, payload = {}) {
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/publish`,
      {
        confirm_publish: true,
        ...payload,
      }
    );
    return response.data;
  },

  async unpublishWebsite(websiteId, businessId = null) {
    const payload = businessId ? { business_id: businessId } : {};
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/unpublish`,
      payload
    );
    return response.data;
  },

  async archiveWebsite(websiteId, businessId = null) {
    const payload = businessId ? { business_id: businessId } : {};
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/archive`,
      payload
    );
    return response.data;
  },

  async unarchiveWebsite(websiteId, businessId = null) {
    const payload = businessId ? { business_id: businessId } : {};
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/unarchive`,
      payload
    );
    return response.data;
  },

  async updateSlug(websiteId, { slug, checkOnly = false, businessId = null }) {
    const payload = {
      slug,
      check_only: checkOnly,
    };
    if (businessId) {
      payload.business_id = businessId;
    }
    const response = await apiClient.post(
      `/websites/${encodeURIComponent(websiteId)}/slug`,
      payload
    );
    return response.data;
  },

  async getPublicSiteBySlug(slug) {
    const response = await apiClient.get(
      `/public/sites/${encodeURIComponent(slug)}`
    );
    return response.data;
  },
};
