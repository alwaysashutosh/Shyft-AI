import { Paintbrush } from "lucide-react";
import { useParams } from "react-router-dom";

import { PlaceholderPageCard } from "@/components/common/PlaceholderPageCard";

export function EditorPage() {
  const { websiteId } = useParams();

  return (
    <PlaceholderPageCard
      routePath={`/editor/${websiteId}`}
      title="Website Editor & Preview"
      icon={Paintbrush}
      description={`Placeholder route for editing and previewing website configuration (websiteId: "${websiteId}").`}
      plannedScope={[
        "Section-by-section content and theme editing",
        "Responsive desktop and mobile live preview",
        "One-click publish to a shareable public URL",
      ]}
      nextRoute="/site/demo-business"
      nextLabel="Preview Public Site Route"
    />
  );
}
