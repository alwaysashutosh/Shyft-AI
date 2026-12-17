import { Slot } from "@radix-ui/react-slot";

import { buttonVariants } from "@/components/ui/buttonVariants";
import { cn } from "@/utils/cn";

export function Button({ className, variant, size, asChild = false, ...props }) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      data-slot="button"
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  );
}
