import { Link, NavLink, useNavigate } from "react-router-dom";
import { LogOut, Menu, User, X } from "lucide-react";

import { BrandLogo } from "@/components/common/BrandLogo";
import { Button } from "@/components/ui/button";
import { useAppContext } from "@/hooks/useAppContext";
import { cn } from "@/utils/cn";
import { WORKFLOW_NAV_ITEMS } from "@/utils/navigation";

/**
 * Top navigation bar for Shyft Studio workflow & account pages.
 */
export function Navbar() {
  const {
    isMobileNavOpen,
    toggleMobileNav,
    closeMobileNav,
    currentBusiness,
    authUser,
    isAuthenticated,
    logout,
  } = useAppContext();
  const navigate = useNavigate();

  const handleSignOut = async () => {
    closeMobileNav();
    await logout();
    navigate("/", { replace: true });
  };

  return (
    <header className="sticky top-0 z-30 border-b border-border/80 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/85">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-6">
          <BrandLogo to="/" />

          {isAuthenticated && (
            <nav aria-label="Workflow navigation" className="hidden items-center gap-1 md:flex">
              {WORKFLOW_NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    className={({ isActive }) =>
                      cn(
                        "inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                        isActive
                          ? "bg-secondary text-foreground"
                          : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground"
                      )
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          )}
        </div>

        <div className="flex items-center gap-2.5">
          {currentBusiness?.business_name && isAuthenticated && (
            <span className="hidden rounded-full border bg-card px-3 py-1 text-xs font-medium text-foreground lg:inline-flex">
              {currentBusiness.business_name}
            </span>
          )}

          {isAuthenticated ? (
            <div className="hidden items-center gap-2 md:flex">
              <Link
                to="/account"
                className="inline-flex items-center gap-1.5 rounded-full border bg-card px-3 py-1 text-xs font-medium text-foreground hover:bg-secondary/50"
              >
                <User className="h-3.5 w-3.5 text-primary" />
                <span>{authUser?.full_name}</span>
              </Link>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleSignOut}
                title="Sign out"
              >
                <LogOut className="h-4 w-4" />
                Sign out
              </Button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Button asChild variant="ghost" size="sm">
                <Link to="/login">Sign in</Link>
              </Button>
              <Button asChild size="sm">
                <Link to="/register">Get started</Link>
              </Button>
            </div>
          )}

          {isAuthenticated && (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="md:hidden"
              onClick={toggleMobileNav}
              aria-label={isMobileNavOpen ? "Close navigation menu" : "Open navigation menu"}
            >
              {isMobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </Button>
          )}
        </div>
      </div>

      {isAuthenticated && isMobileNavOpen && (
        <div className="border-t bg-background px-4 py-3 md:hidden">
          <nav aria-label="Mobile workflow navigation" className="flex flex-col gap-1">
            {WORKFLOW_NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  onClick={closeMobileNav}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-secondary text-foreground"
                        : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground"
                    )
                  }
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
            <button
              type="button"
              onClick={handleSignOut}
              className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm font-medium text-muted-foreground hover:bg-secondary/60 hover:text-foreground"
            >
              <LogOut className="h-4 w-4" />
              <span>Sign out ({authUser?.full_name})</span>
            </button>
          </nav>
        </div>
      )}
    </header>
  );
}
