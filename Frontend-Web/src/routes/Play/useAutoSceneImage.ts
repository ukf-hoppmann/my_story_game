import { useCallback } from "react";
import {
  useCreateSceneImageMutation,
  useLazyListSceneImagesQuery,
  useLazySceneImageAutomationQuery,
  useLazySceneImageCapabilitiesQuery,
} from "../../api/apiSlice";
import { isSceneImageDue } from "./sceneImages";

/** Creates a scene image after a finished turn when the admin's rule says one
 *  is due, with the same request as the button under a section. The turn does
 *  not wait for it. Rule and images are read anew every time, so a changed
 *  setting applies from the next turn and archived images do not count. If one
 *  of them cannot be read, nothing is created; the next turn checks again. */
export function useAutoSceneImage(runId: string) {
  const [loadCapabilities] = useLazySceneImageCapabilitiesQuery();
  const [loadAutomation] = useLazySceneImageAutomationQuery();
  const [loadImages] = useLazyListSceneImagesQuery();
  const [createSceneImage, { error, reset }] = useCreateSceneImageMutation();

  const createIfDue = useCallback(
    async (turn: number) => {
      reset();
      const { data: capabilities } = await loadCapabilities(undefined, true);
      if (!capabilities?.enabled) {
        return;
      }
      const { data: automation } = await loadAutomation();
      if (!automation?.enabled) {
        return;
      }
      const { data: images } = await loadImages(runId);
      if (images && isSceneImageDue(images, turn, automation.every_turns)) {
        await createSceneImage({ runId, turnSequence: turn });
      }
    },
    [runId, loadCapabilities, loadAutomation, loadImages, createSceneImage, reset],
  );

  return { createIfDue, error };
}
