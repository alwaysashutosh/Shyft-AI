import { Compass, LayoutDashboard, MessageSquareText, UserCheck } from "lucide-react";

/**
 * Primary workflow navigation items for the authenticated application shell.
 */
export const WORKFLOW_NAV_ITEMS = [
  {
    label: "Onboarding",
    path: "/onboarding",
    icon: Compass,
  },
  {
    label: "Discovery",
    path: "/discovery",
    icon: MessageSquareText,
  },
  {
    label: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
  },
  {
    label: "Account",
    path: "/account",
    icon: UserCheck,
  },
];
