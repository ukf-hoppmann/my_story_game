import { useEffect, useState } from "react";
import { fetchSceneImageBlob } from "../../api/client";

/** Loads one image's bytes (needs the auth header) into an object URL and
 *  releases it when the image changes or the component unmounts. */
export function useImageObjectUrl(runId: string, imageId: string | undefined): string | undefined {
  const [loaded, setLoaded] = useState<{ imageId: string; url: string } | undefined>(undefined);
  useEffect(() => {
    if (!imageId) {
      return;
    }
    let cancelled = false;
    let objectUrl: string | undefined;
    fetchSceneImageBlob(runId, imageId)
      .then((blob) => {
        if (cancelled) {
          return;
        }
        objectUrl = URL.createObjectURL(blob);
        setLoaded({ imageId, url: objectUrl });
      })
      .catch(() => {
        // A missing picture just leaves the placeholder; the failure is not
        // worth a banner on top of a story that is otherwise playable.
      });
    return () => {
      cancelled = true;
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [runId, imageId]);
  return loaded !== undefined && loaded.imageId === imageId ? loaded.url : undefined;
}
