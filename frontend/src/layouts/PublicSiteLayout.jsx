import { Outlet } from "react-router-dom";

/**
 * Clean distraction-free layout for publicly published business websites (/site/:slug).
 * Contains no Shyft Studio editing or navigation controls.
 */
export function PublicSiteLayout() {
  return (
    <div className="min-h-screen w-full bg-background">
      <Outlet />
    </div>
  );
}
