import { BrowserRouter, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { AppProvider } from "@/context/AppContext";
import { AppLayout } from "@/layouts/AppLayout";
import { PublicSiteLayout } from "@/layouts/PublicSiteLayout";
import { AccountPage } from "@/pages/AccountPage";
import { BusinessProfilePage } from "@/pages/BusinessProfilePage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DiscoveryPage } from "@/pages/DiscoveryPage";
import { EditorPage } from "@/pages/EditorPage";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { OnboardingPage } from "@/pages/OnboardingPage";
import { PublicSitePage } from "@/pages/PublicSitePage";
import { RegisterPage } from "@/pages/RegisterPage";
import { StandaloneWebsitePreviewPage } from "@/pages/StandaloneWebsitePreviewPage";
import { WebsiteDraftSummaryPage } from "@/pages/WebsiteDraftSummaryPage";
import { WebsiteEditorPage } from "@/pages/WebsiteEditorPage";
import { WebsiteGenerationPage } from "@/pages/WebsiteGenerationPage";
import { WebsitePreviewPage } from "@/pages/WebsitePreviewPage";

export function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />

          <Route element={<AppLayout />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route
              path="/onboarding"
              element={
                <ProtectedRoute>
                  <OnboardingPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/discovery"
              element={
                <ProtectedRoute>
                  <DiscoveryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/business-profile/:businessId"
              element={
                <ProtectedRoute>
                  <BusinessProfilePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/website-generation/:businessId"
              element={
                <ProtectedRoute>
                  <WebsiteGenerationPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/website-draft/:websiteId"
              element={
                <ProtectedRoute>
                  <WebsiteDraftSummaryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/account"
              element={
                <ProtectedRoute>
                  <AccountPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/editor/:websiteId"
              element={
                <ProtectedRoute>
                  <EditorPage />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<NotFoundPage />} />
          </Route>

          <Route
            path="/website-editor/:websiteId"
            element={
              <ProtectedRoute>
                <WebsiteEditorPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/website-preview/:websiteId"
            element={
              <ProtectedRoute>
                <WebsitePreviewPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/site-preview/:websiteId"
            element={
              <ProtectedRoute>
                <StandaloneWebsitePreviewPage />
              </ProtectedRoute>
            }
          />

          <Route element={<PublicSiteLayout />}>
            <Route path="/site/:slug" element={<PublicSitePage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AppProvider>
  );
}

export default App;
