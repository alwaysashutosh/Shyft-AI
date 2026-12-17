import { useRef, useState } from "react";
import { ImagePlus, Loader2, Trash2, Upload } from "lucide-react";

import { Button } from "@/components/ui/button";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { assetService } from "@/services/assetService";

const ALLOWED_TYPES = ["image/png", "image/jpeg", "image/webp"];
const MAX_BYTES = 5 * 1024 * 1024;

/**
 * Validated image upload, preview, replacement, and removal control.
 */
export function ImageUploadControl({
  label = "Image",
  value,
  businessId,
  websiteId,
  onChange,
}) {
  const inputRef = useRef(null);
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState(null);

  const previewUrl = sanitizeSiteUrl(value, null);

  const handleFileChange = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    if (!ALLOWED_TYPES.includes(file.type)) {
      setError("Please select a PNG, JPG, or WEBP image.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setError("Image is larger than 5 MB. Please choose a smaller file.");
      return;
    }

    setIsUploading(true);
    setProgress(0);
    setError(null);

    try {
      const uploaded = await assetService.uploadImage({
        file,
        businessId,
        websiteId,
        onProgress: setProgress,
      });
      onChange?.(uploaded.url);
    } catch (err) {
      setError(err?.message || "Failed to upload image. Please try again.");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-foreground">{label}</span>
        {previewUrl && (
          <button
            type="button"
            onClick={() => onChange?.(null)}
            className="inline-flex cursor-pointer items-center gap-1 text-xs text-destructive hover:underline"
          >
            <Trash2 className="h-3 w-3" />
            Remove
          </button>
        )}
      </div>

      <input
        ref={inputRef}
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={handleFileChange}
        className="hidden"
      />

      {previewUrl ? (
        <div className="space-y-2 rounded-lg border bg-background p-2.5">
          <img
            src={previewUrl}
            alt={label}
            className="aspect-[16/9] w-full rounded object-cover"
          />
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="w-full"
            disabled={isUploading}
            onClick={() => inputRef.current?.click()}
          >
            {isUploading ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Uploading ({progress}%)...
              </>
            ) : (
              <>
                <Upload className="h-3.5 w-3.5" />
                Replace image
              </>
            )}
          </Button>
        </div>
      ) : (
        <button
          type="button"
          disabled={isUploading}
          onClick={() => inputRef.current?.click()}
          className="flex w-full cursor-pointer flex-col items-center justify-center gap-1.5 rounded-lg border border-dashed bg-background px-4 py-5 text-center transition-colors hover:border-primary/50 hover:bg-secondary/30 disabled:opacity-50"
        >
          {isUploading ? (
            <>
              <Loader2 className="h-5 w-5 animate-spin text-primary" />
              <span className="text-xs text-muted-foreground">
                Uploading image ({progress}%)...
              </span>
            </>
          ) : (
            <>
              <ImagePlus className="h-5 w-5 text-primary" />
              <span className="text-xs font-medium text-foreground">Upload image</span>
              <span className="text-[11px] text-muted-foreground">PNG, JPG, or WEBP up to 5 MB</span>
            </>
          )}
        </button>
      )}

      {error && (
        <p role="alert" className="text-xs font-medium text-destructive">
          {error}
        </p>
      )}
    </div>
  );
}
