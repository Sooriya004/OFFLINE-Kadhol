import { MessageSquarePlus } from "lucide-react";
import { resolveMediaUrl } from "../../lib/api";
import type { ProfilePhotoOut } from "../../types/api";

interface EditorialGalleryProps {
  photos: ProfilePhotoOut[];
  personName: string;
  onCommentPhoto?: (photo: ProfilePhotoOut) => void;
  layout?: "split" | "stacked";
}

export function EditorialGallery({
  photos,
  personName,
  onCommentPhoto,
  layout = "stacked",
}: EditorialGalleryProps) {
  if (photos.length === 0) {
    return (
      <div className="aspect-[4/5] w-full rounded-card bg-peach/30 border border-border flex items-center justify-center">
        <span className="font-serif text-5xl text-muted">{personName[0]}</span>
      </div>
    );
  }

  const [hero, ...supporting] = photos;

  return (
    <div className="space-y-3">
      {/* Larger Editorial Hero Frame */}
      <figure className="relative rounded-card overflow-hidden border border-border bg-canvas group">
        <img
          src={resolveMediaUrl(hero.url)}
          alt={hero.caption || `${personName} portrait`}
          className={`w-full object-cover object-center transition-transform duration-200 ease-editorial ${
            layout === "split" ? "aspect-[4/5]" : "aspect-[4/3] sm:aspect-[16/10]"
          }`}
        />
        {(hero.caption || onCommentPhoto) && (
          <figcaption className="px-4 py-3 bg-surface/95 border-t border-border flex items-center justify-between gap-3">
            <span className="text-[13px] text-muted-strong truncate">
              {hero.caption || `${personName}`}
            </span>
            {onCommentPhoto && (
              <button
                type="button"
                onClick={() => onCommentPhoto(hero)}
                className="shrink-0 inline-flex items-center gap-1.5 text-[13px] font-medium text-terracotta hover:text-terracotta-hover transition-colors"
              >
                <MessageSquarePlus className="w-4 h-4" />
                Comment
              </button>
            )}
          </figcaption>
        )}
      </figure>

      {/* Smaller Supporting Frames */}
      {supporting.length > 0 && (
        <div
          className={`grid gap-3 ${
            supporting.length === 1 ? "grid-cols-1" : "grid-cols-2"
          }`}
        >
          {supporting.map((photo) => (
            <figure
              key={photo.id}
              className="rounded-card overflow-hidden border border-border bg-surface flex flex-col"
            >
              <img
                src={resolveMediaUrl(photo.url)}
                alt={photo.caption || `${personName} moment`}
                className="w-full aspect-[4/3] object-cover object-center"
              />
              {(photo.caption || onCommentPhoto) && (
                <figcaption className="px-3.5 py-2.5 border-t border-border flex items-center justify-between gap-2">
                  <span className="text-xs text-muted-strong truncate">
                    {photo.caption || "Moment"}
                  </span>
                  {onCommentPhoto && (
                    <button
                      type="button"
                      onClick={() => onCommentPhoto(photo)}
                      className="shrink-0 inline-flex items-center gap-1 text-xs font-medium text-terracotta hover:text-terracotta-hover"
                    >
                      <MessageSquarePlus className="w-3.5 h-3.5" />
                      Note
                    </button>
                  )}
                </figcaption>
              )}
            </figure>
          ))}
        </div>
      )}
    </div>
  );
}
