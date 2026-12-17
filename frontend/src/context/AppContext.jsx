import { useCallback, useEffect, useState } from "react";

import { AppContext } from "@/context/appContextInstance";
import {
  AUTH_USER_STORAGE_KEY,
  getStoredAuthToken,
} from "@/services/apiClient";
import { authService } from "@/services/authService";

function readCachedUser() {
  try {
    const raw = window.localStorage.getItem(AUTH_USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

/**
 * Provides shared application shell UI state, active business state, and JWT auth session.
 */
export function AppProvider({ children }) {
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false);
  const [currentBusinessId, setCurrentBusinessId] = useState(null);
  const [currentBusiness, setCurrentBusiness] = useState(null);

  const [authToken, setAuthToken] = useState(() => getStoredAuthToken());
  const [authUser, setAuthUser] = useState(() =>
    getStoredAuthToken() ? readCachedUser() : null
  );
  const [isAuthLoading, setIsAuthLoading] = useState(() => Boolean(getStoredAuthToken()));

  const clearActiveBusiness = useCallback(() => {
    setCurrentBusiness(null);
    setCurrentBusinessId(null);
  }, []);

  const setActiveBusiness = useCallback((business) => {
    setCurrentBusiness(business || null);
    setCurrentBusinessId(business?.business_id || null);
  }, []);

  const setAuthSession = useCallback((session) => {
    authService.setSession(session.access_token, session.user);
    setAuthToken(session.access_token);
    setAuthUser(session.user);
    setIsAuthLoading(false);
  }, []);

  const updateAuthUser = useCallback((user) => {
    setAuthUser(user);
    authService.setSession(getStoredAuthToken(), user);
  }, []);

  const logout = useCallback(async () => {
    await authService.logout();
    setAuthToken(null);
    setAuthUser(null);
    clearActiveBusiness();
  }, [clearActiveBusiness]);

  useEffect(() => {
    const token = getStoredAuthToken();
    if (!token) {
      return undefined;
    }
    let active = true;
    authService
      .getMe()
      .then((user) => {
        if (!active) return;
        setAuthToken(getStoredAuthToken());
        setAuthUser(user);
      })
      .catch(() => {
        if (!active) return;
        authService.clearSession();
        setAuthToken(null);
        setAuthUser(null);
        clearActiveBusiness();
      })
      .finally(() => {
        if (active) setIsAuthLoading(false);
      });

    return () => {
      active = false;
    };
  }, [clearActiveBusiness]);

  useEffect(() => {
    const handleUnauthorized = () => {
      setAuthToken(null);
      setAuthUser(null);
      clearActiveBusiness();
      setIsAuthLoading(false);
    };
    window.addEventListener("shyft:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("shyft:unauthorized", handleUnauthorized);
  }, [clearActiveBusiness]);

  return (
    <AppContext.Provider
      value={{
        isMobileNavOpen,
        setIsMobileNavOpen,
        toggleMobileNav: () => setIsMobileNavOpen((prev) => !prev),
        closeMobileNav: () => setIsMobileNavOpen(false),
        currentBusinessId,
        currentBusiness,
        setActiveBusiness,
        clearActiveBusiness,
        authToken,
        authUser,
        isAuthenticated: Boolean(authToken && authUser),
        isAuthLoading,
        setAuthSession,
        updateAuthUser,
        logout,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}
