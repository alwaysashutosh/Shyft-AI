import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Loader2,
  Sparkles,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { PageContainer } from "@/components/layout/PageContainer";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAppContext } from "@/hooks/useAppContext";
import { businessService } from "@/services/businessService";
import { profileService } from "@/services/profileService";
import { websiteService } from "@/services/websiteService";
import { cn } from "@/utils/cn";

const THEME_PRESET_OPTIONS = [
  { id: "", label: "Automatic (Recommended)", note: "Matched to your business style" },
  { id: "modern_minimal", label: "Modern Minimal", note: "Crisp ivory & forest slate" },
  { id: "warm_welcoming", label: "Warm & Welcoming", note: "Soft cream & terracotta" },
  { id: "elegant_premium", label: "Elegant Premium", note: "Editorial serif & bronze" },
  { id: "professional_corporate", label: "Professional Corporate", note: "Clean navy & slate" },
  { id: "bold_contemporary", label: "Bold Contemporary", note: "High-contrast teal & white" },
  { id: "natural_organic", label: "Natural & Organic", note: "Sage & botanical tones" },
];

const GENERATION_STAGES = [
  "Checking your approved business profile...",
  "Planning pages and sections tailored to your goals...",
  "Writing factual copy and selecting visual theme tokens...",
];

export function WebsiteGenerationPage() {
  const { businessId } = useParams();
  const navigate = useNavigate();
  const { currentBusiness, setActiveBusiness } = useAppContext();

  const [profileDoc, setProfileDoc] = useState(null);
  const [existingWebsites, setExistingWebsites] = useState(null);
  const [selectedPreset, setSelectedPreset] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [stageIndex, setStageIndex] = useState(0);
  const [loadError, setLoadError] = useState(null);
  const [generateError, setGenerateError] = useState(null);

  const generateLockRef = useRef(false);
  const currentBusinessRef = useRef(currentBusiness);
  currentBusinessRef.current = currentBusiness;

  const loadReadinessAndDrafts = useCallback(async () => {
    if (!businessId) return;
    setIsLoading(true);
    setLoadError(null);

    try {
      const existingBiz = currentBusinessRef.current;
      if (!existingBiz || existingBiz.business_id !== businessId) {
        const biz = await businessService.getBusinessById(businessId);
        setActiveBusiness(biz);
      }

      const [profile, websites] = await Promise.all([
        profileService.getProfile(businessId),
        websiteService.listBusinessWebsites(businessId),
      ]);
      setProfileDoc(profile);
      setExistingWebsites(websites);
    } catch (err) {
      setLoadError(
        err?.message || "Unable to load business profile readiness right now."
      );
    } finally {
      setIsLoading(false);
    }
  }, [businessId, setActiveBusiness]);

  useEffect(() => {
    loadReadinessAndDrafts();
  }, [loadReadinessAndDrafts]);

  useEffect(() => {
    if (!isGenerating) return undefined;
    const timer = window.setInterval(() => {
      setStageIndex((prev) => (prev + 1) % GENERATION_STAGES.length);
    }, 1800);
    return () => window.clearInterval(timer);
  }, [isGenerating]);

  const handleGenerate = async () => {
    if (!businessId || generateLockRef.current || isGenerating) return;

    generateLockRef.current = true;
    setIsGenerating(true);
    setStageIndex(0);
    setGenerateError(null);

    try {
      const preferences = selectedPreset
        ? { preferred_theme_preset: selectedPreset, include_additional_pages: true }
        : { include_additional_pages: true };

      const generated = await websiteService.generateWebsite(businessId, preferences);
      navigate(`/website-draft/${encodeURIComponent(generated.website_id)}`);
    } catch (err) {
      setGenerateError(
        err?.message || "We couldn't generate your website draft right now. Please try again."
      );
    } finally {
      generateLockRef.current = false;
      setIsGenerating(false);
    }
  };

  const isReady = Boolean(profileDoc?.is_ready_for_generation);
  const isConfirmed = Boolean(profileDoc?.is_confirmed);
  const canGenerate = isReady && isConfirmed;
  const latestDraft = existingWebsites?.latest_website;

  return (
    <PageContainer
      title="Generate Your Website"
      description="Shyft Studio uses your confirmed business profile to plan pages, write clear copy, and build a cohesive theme."
      isLoading={isLoading}
      loadingMessage="Checking your business profile readiness..."
      error={loadError}
      onRetry={loadReadinessAndDrafts}
    >
      {profileDoc && (
        <div className="mx-auto max-w-3xl space-y-6">
          {/* Readiness Status Card */}
          <Card className="border-border/90 shadow-2xs">
            <CardHeader className="border-b bg-secondary/25">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="font-serif text-xl font-medium">
                  {profileDoc.profile.identity.business_name.value}
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Badge variant={canGenerate ? "success" : "warning"}>
                    {canGenerate
                      ? "Confirmed & Ready"
                      : isReady
                        ? "Confirmation Required"
                        : "Profile Incomplete"}
                  </Badge>
                  <Badge variant="outline">Profile v{profileDoc.version}</Badge>
                </div>
              </div>
              <CardDescription className="text-sm">
                Completeness: {profileDoc.completeness.overall_percentage}% · All website facts come directly from your reviewed profile.
              </CardDescription>
            </CardHeader>

            <CardContent className="space-y-4 pt-5">
              {!canGenerate ? (
                <div className="space-y-3 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-sm">
                  <div className="flex items-start gap-2.5 text-amber-950">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                    <div className="space-y-1">
                      <p className="font-semibold">
                        {!isReady
                          ? "Complete your profile before generating"
                          : "Please confirm your profile before generating"}
                      </p>
                      <p className="text-xs text-amber-900/80">
                        {!isReady
                          ? "Resolve any flagged conflicts or missing required details on your profile review screen."
                          : "Review your details and click 'Confirm & mark ready' so we generate from your approved version."}
                      </p>
                    </div>
                  </div>
                  <Button asChild size="sm" variant="outline">
                    <Link to={`/business-profile/${encodeURIComponent(businessId)}`}>
                      Return to Profile Review
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  </Button>
                </div>
              ) : (
                <div className="flex items-center gap-2.5 rounded-xl border bg-background p-3.5 text-sm text-foreground">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-primary" />
                  <span>
                    Your verified profile (v{profileDoc.version}) is approved and ready to generate your website specification.
                  </span>
                </div>
              )}

              {latestDraft && (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-secondary/40 p-3.5 text-xs">
                  <div>
                    <p className="font-semibold text-foreground">
                      Existing website draft v{latestDraft.version}
                    </p>
                    <p className="text-muted-foreground">
                      {latestDraft.pages.length} pages · {latestDraft.theme.preset_label}
                    </p>
                  </div>
                  <Button asChild variant="outline" size="sm">
                    <Link to={`/website-draft/${encodeURIComponent(latestDraft.website_id)}`}>
                      View Latest Draft
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {generateError && (
            <ErrorAlert title="Generation issue" message={generateError} />
          )}

          {/* Theme Preference & Generate CTA */}
          <Card className="border-border/90 shadow-2xs">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base font-semibold">
                <Sparkles className="h-4 w-4 text-primary" />
                Choose Visual Direction (Optional)
              </CardTitle>
              <CardDescription className="text-xs">
                Pick a visual style preset or let Shyft Studio match one automatically to your business.
              </CardDescription>
            </CardHeader>

            <CardContent className="space-y-5">
              <div className="grid gap-2.5 sm:grid-cols-2">
                {THEME_PRESET_OPTIONS.map((opt) => {
                  const selected = selectedPreset === opt.id;
                  return (
                    <button
                      key={opt.id || "auto"}
                      type="button"
                      disabled={!canGenerate || isGenerating}
                      onClick={() => setSelectedPreset(opt.id)}
                      className={cn(
                        "rounded-xl border p-3.5 text-left transition-colors disabled:opacity-50",
                        selected
                          ? "border-primary bg-primary/[0.05]"
                          : "border-border bg-background hover:border-primary/40"
                      )}
                    >
                      <p className="text-sm font-semibold text-foreground">{opt.label}</p>
                      <p className="mt-0.5 text-xs text-muted-foreground">{opt.note}</p>
                    </button>
                  );
                })}
              </div>

              {isGenerating && (
                <div
                  role="status"
                  aria-live="polite"
                  className="flex items-center gap-3 rounded-xl border bg-secondary/40 p-4 text-sm text-foreground"
                >
                  <Loader2 className="h-4 w-4 shrink-0 animate-spin text-primary" />
                  <span>{GENERATION_STAGES[stageIndex]}</span>
                </div>
              )}

              <p className="rounded-lg border border-border/70 bg-secondary/25 px-3.5 py-2.5 text-xs text-muted-foreground">
                Next step: after creating your website structure and copy, you can optionally review
                and approve up to two custom illustrative images on your draft summary (never charged
                unless you approve).
              </p>

              <div className="flex items-center justify-between gap-3 border-t pt-4">
                <Button asChild variant="ghost" size="sm" disabled={isGenerating}>
                  <Link to={`/business-profile/${encodeURIComponent(businessId)}`}>
                    Back to profile
                  </Link>
                </Button>

                <Button
                  type="button"
                  onClick={handleGenerate}
                  disabled={!canGenerate || isGenerating}
                >
                  {isGenerating ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Generating website...
                    </>
                  ) : (
                    <>
                      Generate my website
                      <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </PageContainer>
  );
}
