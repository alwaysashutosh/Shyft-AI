import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Globe, Loader2 } from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { Button } from "@/components/ui/button";
import { WebsiteRenderer } from "@/components/website/renderer/WebsiteRenderer";
import { publishingService } from "@/services/publishingService";

const DEFAULT_DOCUMENT_TITLE = "Shyft Studio — Websites Built Around Your Business";

function upsertMetaTag(attrName, attrValue, content) {
  if (typeof document === "undefined") return;
  let el = document.head.querySelector(`meta[${attrName}="${attrValue}"]`);
  if (!content) {
    if (el) el.remove();
    return;
  }
  if (!el) {
    el = document.createElement("meta");
    el.setAttribute(attrName, attrValue);
    document.head.appendChild(el);
  }
  el.setAttribute("content", content);
}

/**
 * Public published website route (/site/:slug).
 * Renders only immutable actively published snapshots via WebsiteRenderer.
 */
export function PublicSitePage() {
  const { slug } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedPageSlug = searchParams.get("page") || "/";

  const [site, setSite] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [loadError, setLoadError] = useState(null);

  const loadPublishedSite = useCallback(async () => {
    if (!slug) {
      setNotFound(true);
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setNotFound(false);
    setLoadError(null);

    try {
      const data = await publishingService.getPublicSiteBySlug(slug);
      setSite(data);
    } catch (err) {
      if (err?.status === 404 || err?.code === "PUBLIC_SITE_NOT_FOUND") {
        setNotFound(true);
      } else {
        setLoadError("We are temporarily unable to load this website. Please try again shortly.");
      }
    } finally {
      setIsLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    loadPublishedSite();
  }, [loadPublishedSite]);

  const activePage = useMemo(() => {
    if (!site?.pages?.length) return null;
    return site.pages.find((p) => p.slug === requestedPageSlug) || site.pages[0];
  }, [site, requestedPageSlug]);

  // Apply dynamic per-page SEO & Open Graph tags for visitors and crawlers
  useEffect(() => {
    if (!site) return undefined;
    const seoTitle = activePage?.seo_title || site.seo?.seo_title || site.website_name;
    const seoDescription =
      activePage?.seo_description || site.seo?.seo_description || site.website_description;

    document.title = seoTitle;
    upsertMetaTag("name", "description", seoDescription);
    upsertMetaTag("property", "og:title", seoTitle);
    upsertMetaTag("property", "og:description", seoDescription);
    upsertMetaTag("property", "og:type", "website");
    upsertMetaTag(
      "property",
      "og:url",
      typeof window !== "undefined" ? window.location.href : ""
    );

    return () => {
      document.title = DEFAULT_DOCUMENT_TITLE;
    };
  }, [site, activePage]);

  const handleNavigate = (targetSlug) => {
    const homeSlug = site?.pages?.[0]?.slug || "/";
    if (!targetSlug || targetSlug === homeSlug) {
      setSearchParams({});
    } else {
      setSearchParams({ page: targetSlug });
    }
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-background px-4 text-center">
        <Loader2 className="h-7 w-7 animate-spin text-primary" />
        <p className="mt-3 text-sm text-muted-foreground">Loading website...</p>
      </div>
    );
  }

  if (notFound) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#FBF9F5] px-6 py-16 text-center">
        <div className="max-w-md space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border bg-white text-muted-foreground shadow-2xs">
            <Globe className="h-6 w-6" />
          </div>
          <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
            404 · Website Not Found
          </p>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">
            This website is not available
          </h1>
          <p className="text-sm leading-relaxed text-muted-foreground">
            The address <span className="font-mono text-foreground">/site/{slug}</span> does not
            match any currently published website. It may have moved or been taken offline by its
            owner.
          </p>
          <div className="pt-2">
            <Button asChild variant="outline" size="sm">
              <Link to="/">Go to Shyft Studio</Link>
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (loadError || !site) {
    return (
      <div className="mx-auto max-w-xl px-6 py-16">
        <ErrorAlert
          title="Website temporarily unavailable"
          message={loadError || "Unable to load website."}
          onRetry={loadPublishedSite}
        />
      </div>
    );
  }

  return (
    <div className="min-h-screen w-full">
      <WebsiteRenderer
        website={site}
        activeSlug={activePage?.slug || "/"}
        onNavigate={handleNavigate}
      />
    </div>
  );
}
