import { WebsiteFooter } from "@/components/website/layout/WebsiteFooter";

/**
 * Renders the footer section cleanly using the shared WebsiteFooter layout.
 */
export function FooterSection({ section, navigation, onNavigate }) {
  return (
    <WebsiteFooter
      footerContent={section?.content}
      navigation={navigation}
      onNavigate={onNavigate}
    />
  );
}
