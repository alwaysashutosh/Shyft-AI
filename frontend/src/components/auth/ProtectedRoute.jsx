import { Navigate, useLocation } from "react-router-dom";

import { LoadingState } from "@/components/common/LoadingState";
import { PageContainer } from "@/components/layout/PageContainer";
import { useAppContext } from "@/hooks/useAppContext";

/**
 * Route guard redirecting unauthenticated users smoothly to /login while restoring deep-link path.
 */
export function ProtectedRoute({ children }) {
  const { isAuthenticated, isAuthLoading } = useAppContext();
  const location = useLocation();

  if (isAuthLoading) {
    return (
      <PageContainer title="Checking your session" description="Signing you back into Shyft Studio.">
        <LoadingState message="Verifying your account session..." />
      </PageContainer>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
