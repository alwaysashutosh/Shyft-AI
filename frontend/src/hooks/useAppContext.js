import { useContext } from "react";

import { AppContext } from "@/context/appContextInstance";

/**
 * Access shared application shell state from AppProvider.
 */
export function useAppContext() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error("useAppContext must be used within an AppProvider");
  }
  return context;
}
