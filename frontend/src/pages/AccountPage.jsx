import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  CheckCircle2,
  Gauge,
  Image as ImageIcon,
  Loader2,
  LogOut,
  Save,
  Sparkles,
  User,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { FormField } from "@/components/common/FormField";
import { LoadingState } from "@/components/common/LoadingState";
import { PageContainer } from "@/components/layout/PageContainer";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useAppContext } from "@/hooks/useAppContext";
import { assetService } from "@/services/assetService";
import { authService } from "@/services/authService";
import { businessService } from "@/services/businessService";

export function AccountPage() {
  const { authUser, updateAuthUser, logout } = useAppContext();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(authUser?.full_name || "");
  const [companyRole, setCompanyRole] = useState(authUser?.company_role || "");
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [profileSuccess, setProfileSuccess] = useState(null);
  const [profileError, setProfileError] = useState(null);

  const [usage, setUsage] = useState(null);
  const [businesses, setBusinesses] = useState([]);
  const [selectedBizId, setSelectedBizId] = useState("");
  const [assets, setAssets] = useState([]);
  const [isLoadingData, setIsLoadingData] = useState(true);
  const [isLoadingAssets, setIsLoadingAssets] = useState(false);
  const [loadError, setLoadError] = useState(null);

  const loadAccountOverview = useCallback(async () => {
    setIsLoadingData(true);
    setLoadError(null);
    try {
      const [usageRes, bizList] = await Promise.all([
        authService.getUsage(),
        businessService.listMyBusinesses(),
      ]);
      setUsage(usageRes);
      setBusinesses(bizList || []);
      if (bizList && bizList.length > 0) {
        setSelectedBizId((prev) =>
          prev && bizList.some((b) => b.business_id === prev) ? prev : bizList[0].business_id
        );
      }
    } catch (err) {
      setLoadError(err?.message || "Unable to load account and usage summary.");
    } finally {
      setIsLoadingData(false);
    }
  }, []);

  useEffect(() => {
    loadAccountOverview();
  }, [loadAccountOverview]);

  const loadAssetsForBusiness = useCallback(async (businessId) => {
    if (!businessId) {
      setAssets([]);
      return;
    }
    setIsLoadingAssets(true);
    try {
      const res = await assetService.listBusinessAssets(businessId);
      setAssets(res?.assets || []);
    } catch {
      setAssets([]);
    } finally {
      setIsLoadingAssets(false);
    }
  }, []);

  useEffect(() => {
    loadAssetsForBusiness(selectedBizId);
  }, [selectedBizId, loadAssetsForBusiness]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setProfileError(null);
    setProfileSuccess(null);
    if (fullName.trim().length < 2) {
      setProfileError("Name must be at least 2 characters.");
      return;
    }
    setIsSavingProfile(true);
    try {
      const updated = await authService.updateAccount({
        fullName: fullName.trim(),
        companyRole: companyRole.trim() || null,
      });
      updateAuthUser(updated);
      setProfileSuccess("Account details saved cleanly.");
    } catch (err) {
      setProfileError(err?.message || "Could not update account details.");
    } finally {
      setIsSavingProfile(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/", { replace: true });
  };

  return (
    <PageContainer
      title="Account, Plan & Media Library"
      description="Manage your profile details, review starter plan usage, and browse your business images."
      actions={
        <Button type="button" variant="outline" size="sm" onClick={handleLogout}>
          <LogOut className="h-4 w-4" />
          Sign out
        </Button>
      }
    >
      {isLoadingData ? (
        <LoadingState message="Loading account overview..." />
      ) : (
        <div className="space-y-6">
          {loadError && <ErrorAlert title="Loading error" message={loadError} onRetry={loadAccountOverview} />}

          <div className="grid gap-6 lg:grid-cols-12">
            {/* Profile Form */}
            <Card className="border-border/90 shadow-2xs lg:col-span-5">
              <CardHeader className="border-b bg-secondary/20 pb-4">
                <CardTitle className="flex items-center gap-2 text-base font-semibold">
                  <User className="h-4 w-4 text-primary" />
                  Account Details
                </CardTitle>
                <CardDescription className="text-xs">{authUser?.email}</CardDescription>
              </CardHeader>
              <CardContent className="pt-5">
                <form onSubmit={handleSaveProfile} className="space-y-4">
                  {profileError && <ErrorAlert title="Update error" message={profileError} />}
                  {profileSuccess && (
                    <div className="flex items-center gap-2 rounded-lg border border-primary/25 bg-primary/[0.05] px-3 py-2 text-xs font-medium text-foreground">
                      <CheckCircle2 className="h-4 w-4 text-primary" />
                      <span>{profileSuccess}</span>
                    </div>
                  )}

                  <FormField id="acc-name" label="Full name" required>
                    <Input
                      id="acc-name"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      disabled={isSavingProfile}
                    />
                  </FormField>

                  <FormField id="acc-role" label="Role">
                    <Input
                      id="acc-role"
                      placeholder="Business Owner"
                      value={companyRole}
                      onChange={(e) => setCompanyRole(e.target.value)}
                      disabled={isSavingProfile}
                    />
                  </FormField>

                  <Button type="submit" size="sm" disabled={isSavingProfile}>
                    {isSavingProfile ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Save className="h-4 w-4" />
                        Save details
                      </>
                    )}
                  </Button>
                </form>
              </CardContent>
            </Card>

            {/* Starter Demo Plan & Usage Counters */}
            <Card className="border-border/90 shadow-2xs lg:col-span-7">
              <CardHeader className="border-b bg-secondary/20 pb-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="flex items-center gap-2 text-base font-semibold">
                      <Gauge className="h-4 w-4 text-primary" />
                      {usage?.plan_name || "Starter Demo Plan"}
                    </CardTitle>
                    <CardDescription className="text-xs">
                      Assessment usage tracking with server-enforced workspace quotas.
                    </CardDescription>
                  </div>
                  <Badge variant="secondary">Demo Assessment Plan</Badge>
                </div>
              </CardHeader>

              <CardContent className="space-y-4 pt-5">
                {usage && (
                  <>
                    <div className="grid gap-3 sm:grid-cols-3">
                      <div className="rounded-xl border bg-background p-3.5">
                        <p className="text-xs text-muted-foreground">Businesses</p>
                        <p className="mt-1 text-xl font-semibold text-foreground">
                          {usage.businesses_count}
                          <span className="text-xs font-normal text-muted-foreground">
                            {" "}
                            / {usage.max_businesses}
                          </span>
                        </p>
                      </div>
                      <div className="rounded-xl border bg-background p-3.5">
                        <p className="text-xs text-muted-foreground">Websites</p>
                        <p className="mt-1 text-xl font-semibold text-foreground">
                          {usage.websites_count}
                          <span className="text-xs font-normal text-muted-foreground">
                            {" "}
                            / {usage.max_websites}
                          </span>
                        </p>
                      </div>
                      <div className="rounded-xl border bg-background p-3.5">
                        <p className="text-xs text-muted-foreground">Published live</p>
                        <p className="mt-1 text-xl font-semibold text-foreground">
                          {usage.published_websites_count}
                        </p>
                      </div>
                    </div>

                    <div className="grid gap-3 sm:grid-cols-3">
                      <div className="rounded-xl border bg-background p-3.5">
                        <p className="text-xs text-muted-foreground">Uploaded images</p>
                        <p className="mt-1 text-xl font-semibold text-foreground">
                          {usage.uploaded_assets_count}
                        </p>
                      </div>
                      <div className="rounded-xl border bg-background p-3.5">
                        <p className="text-xs text-muted-foreground">AI images created</p>
                        <p className="mt-1 text-xl font-semibold text-foreground">
                          {usage.ai_images_generated_count}
                          <span className="text-xs font-normal text-muted-foreground">
                            {" "}
                            (max {usage.max_ai_images_per_website}/site)
                          </span>
                        </p>
                      </div>
                      <div className="rounded-xl border bg-background p-3.5">
                        <p className="text-xs text-muted-foreground">Est. AI credits used</p>
                        <p className="mt-1 text-xl font-semibold text-foreground">
                          {usage.estimated_ai_credits_used}
                          <span className="text-xs font-normal text-muted-foreground">
                            {" "}
                            / {usage.ai_credits_budget}
                          </span>
                        </p>
                      </div>
                    </div>

                    <p className="rounded-lg border bg-secondary/25 px-3.5 py-2 text-xs text-muted-foreground">
                      {usage.usage_notice}
                    </p>
                  </>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Media Library */}
          <Card className="border-border/90 shadow-2xs">
            <CardHeader className="border-b bg-secondary/20 pb-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base font-semibold">
                    <ImageIcon className="h-4 w-4 text-primary" />
                    Business Media Library
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Browse uploaded business photos and AI-generated website images cleanly separated by source.
                  </CardDescription>
                </div>

                {businesses.length > 0 && (
                  <select
                    aria-label="Filter media library by business"
                    value={selectedBizId}
                    onChange={(e) => setSelectedBizId(e.target.value)}
                    className="h-9 rounded-lg border border-input bg-card px-3 text-xs font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
                  >
                    {businesses.map((biz) => (
                      <option key={biz.business_id} value={biz.business_id}>
                        {biz.business_name}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            </CardHeader>

            <CardContent className="pt-5">
              {businesses.length === 0 ? (
                <p className="py-6 text-center text-sm text-muted-foreground">
                  Create your first business during onboarding to manage photos and generated visuals here.
                </p>
              ) : isLoadingAssets ? (
                <LoadingState message="Loading images..." />
              ) : assets.length === 0 ? (
                <p className="py-6 text-center text-sm text-muted-foreground">
                  No images uploaded or generated for this business yet. Add photos anytime in the visual editor.
                </p>
              ) : (
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {assets.map((asset) => {
                    const imgUrl = sanitizeSiteUrl(asset.url, null);
                    const isAi = asset.source === "kie_ai";
                    return (
                      <div
                        key={asset.asset_id}
                        className="overflow-hidden rounded-xl border bg-background"
                      >
                        {imgUrl && (
                          <div className="aspect-[16/10] bg-secondary/30">
                            <img
                              src={imgUrl}
                              alt={asset.filename}
                              className="h-full w-full object-cover object-center"
                            />
                          </div>
                        )}
                        <div className="flex items-center justify-between gap-2 p-3">
                          <span className="truncate text-xs font-medium text-foreground">
                            {asset.filename}
                          </span>
                          <Badge variant={isAi ? "secondary" : "outline"} className="shrink-0 text-[11px]">
                            {isAi ? (
                              <span className="inline-flex items-center gap-1">
                                <Sparkles className="h-3 w-3" />
                                AI Generated
                              </span>
                            ) : (
                              "Uploaded"
                            )}
                          </Badge>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </PageContainer>
  );
}
