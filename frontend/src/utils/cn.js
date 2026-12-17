import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Merge Tailwind CSS class names cleanly, resolving conflicting utilities.
 */
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}
