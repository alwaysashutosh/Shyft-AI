import { useCallback, useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { LoadingState } from "@/components/common/LoadingState";
import { WebsiteRenderer } from "@/components/website/renderer/WebsiteRenderer";
import { websiteService } from "@/services/websiteService";

/**
 * Full-screen standalone website preview tab (/site-preview/:websiteId).
 */
export function StandaloneWebsitePreviewPage() {
  const { websiteId } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedPage = searchParams.get("page") || "/";

  const [website, setWebsite] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const loadWebsite = useCallback(async () => {
    if (!websiteId) return;
    setIsLoading(true);
    setLoadError(null);
    try {
      const fetched = await websiteService.getWebsite(websiteId);
      setWebsite(fetched);
    } catch (err) {
      setLoadError(err?.message || "Unable to load website.");
    } finally {
      setIsLoading(false);
    }
  }, [websiteId]);

  useEffect(() => {
    loadWebsite();
  }, [loadWebsite]);

  const handleNavigate = (nextSlug) => {
    setSearchParams({ page: nextSlug });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl p-8">
        <LoadingState message="Loading website..." />
      </div>
    );
  }

  if (loadError || !website) {
    return (
      <div className="mx-auto max-w-2xl p-8">
        <ErrorAlert
          title="Website unavailable"
          message={loadError || "Website specification not found."}
          onRetry={loadWebsite}
        />
      </div>
    );
  }

  return (
    <div className="min-h-screen w-full">
      <WebsiteRenderer
        website={website}
        activeSlug={requestedPage}
        onNavigate={handleNavigate}
      />
    </div>
  );
}
