import { useState } from "react";
import { Trash2 } from "lucide-react";

import { FormField } from "@/components/common/FormField";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

/**
 * Right-panel editor for page metadata, URL slug, SEO tags, and safe page deletion.
 */
export function PageInspectorPanel({
  page,
  allPages,
  navigation,
  onUpdatePage,
  onUpdateNavigation,
  onDeletePage,
}) {
  const [confirmDelete, setConfirmDelete] = useState(false);

  if (!page) {
    return (
      <div className="p-5 text-sm text-muted-foreground">
        Select a page to edit its title, link, and search settings.
      </div>
    );
  }

  const isHome = page.slug === "/";
  const canDelete = !isHome && allPages.length > 1;

  const duplicateSlug = allPages.some(
    (other) => other.page_id !== page.page_id && other.slug === page.slug
  );

  return (
    <div className="space-y-4 p-4">
      <div className="border-b pb-3">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-primary">
          Page Settings
        </p>
        <p className="text-xs text-muted-foreground">
          Update navigation labels, page URLs, and search descriptions.
        </p>
      </div>

      <FormField id="page-title" label="Page title" required>
        <Input
          id="page-title"
          value={page.title || ""}
          onChange={(e) =>
            onUpdatePage(page.page_id, { title: e.target.value }, `page:${page.page_id}:title`)
          }
        />
      </FormField>

      <FormField
        id="page-nav-label"
        label="Navigation menu label"
        hint="Shown in the top header and footer menu."
      >
        <Input
          id="page-nav-label"
          value={page.navigation_label || ""}
          onChange={(e) =>
            onUpdatePage(
              page.page_id,
              { navigation_label: e.target.value },
              `page:${page.page_id}:nav_label`
            )
          }
        />
      </FormField>

      <FormField
        id="page-slug"
        label="Page web link (slug)"
        error={duplicateSlug ? "Another page already uses this web link." : null}
        hint={isHome ? "The Home page always uses /." : "Lowercase letters, numbers, and hyphens only."}
      >
        <Input
          id="page-slug"
          disabled={isHome}
          value={page.slug || ""}
          onChange={(e) =>
            onUpdatePage(page.page_id, { slug: e.target.value }, `page:${page.page_id}:slug`)
          }
        />
      </FormField>

      <div className="space-y-3 border-t pt-4">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Search Engine Details
        </p>

        <FormField id="page-seo-title" label="Search title">
          <Input
            id="page-seo-title"
            value={page.seo_title || ""}
            onChange={(e) =>
              onUpdatePage(
                page.page_id,
                { seo_title: e.target.value },
                `page:${page.page_id}:seo_title`
              )
            }
          />
        </FormField>

        <FormField id="page-seo-desc" label="Search description">
          <Textarea
            id="page-seo-desc"
            className="min-h-[80px]"
            value={page.seo_description || ""}
            onChange={(e) =>
              onUpdatePage(
                page.page_id,
                { seo_description: e.target.value },
                `page:${page.page_id}:seo_desc`
              )
            }
          />
        </FormField>
      </div>

      <div className="space-y-3 border-t pt-4">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Header &amp; Footer Menu
        </p>
        <FormField id="nav-logo" label="Header brand name">
          <Input
            id="nav-logo"
            value={navigation?.logo_text || ""}
            onChange={(e) =>
              onUpdateNavigation?.({ logo_text: e.target.value }, "nav:logo_text")
            }
          />
        </FormField>
        <FormField id="nav-cta" label="Header button text">
          <Input
            id="nav-cta"
            value={navigation?.cta_label || ""}
            onChange={(e) =>
              onUpdateNavigation?.({ cta_label: e.target.value }, "nav:cta_label")
            }
          />
        </FormField>
        <FormField id="nav-cta-dest" label="Header button link">
          <select
            id="nav-cta-dest"
            value={navigation?.cta_destination || "/"}
            onChange={(e) =>
              onUpdateNavigation?.(
                { cta_destination: e.target.value },
                "nav:cta_destination"
              )
            }
            className="flex h-9 w-full rounded-lg border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
          >
            {allPages.map((p) => (
              <option key={p.page_id} value={p.slug}>
                {p.title} ({p.slug})
              </option>
            ))}
          </select>
        </FormField>
        <FormField id="nav-footer-tag" label="Footer tagline (optional)">
          <Input
            id="nav-footer-tag"
            value={navigation?.footer_tagline || ""}
            onChange={(e) =>
              onUpdateNavigation?.(
                { footer_tagline: e.target.value },
                "nav:footer_tagline"
              )
            }
          />
        </FormField>
      </div>

      {canDelete && (
        <div className="border-t pt-4">
          {!confirmDelete ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="w-full text-destructive hover:bg-destructive/5 hover:text-destructive"
              onClick={() => setConfirmDelete(true)}
            >
              <Trash2 className="h-4 w-4" />
              Delete this page
            </Button>
          ) : (
            <div className="space-y-2 rounded-xl border border-destructive/30 bg-destructive/5 p-3 text-xs">
              <p className="font-medium text-destructive">
                Delete &ldquo;{page.title}&rdquo;? Its navigation links will also be removed.
              </p>
              <div className="flex justify-end gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setConfirmDelete(false)}
                >
                  Cancel
                </Button>
                <Button
                  type="button"
                  variant="destructive"
                  size="sm"
                  onClick={() => {
                    onDeletePage(page.page_id);
                    setConfirmDelete(false);
                  }}
                >
                  Delete page
                </Button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
