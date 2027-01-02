// What the list marks with „Hier": the place of the scene, and who and what is
// at it.
import type { WorldEntity, WorldState } from "@web/api/types";

export function isHere(world: WorldState, entity: WorldEntity): boolean {
  const scene = new Set(world.scene_location_ids);
  const atScene = (id: string) =>
    world.links.some(
      (link) =>
        (link.kind === "located_in" && link.source_id === id && scene.has(link.target_id)) ||
        (link.kind === "contains" && link.target_id === id && scene.has(link.source_id)),
    );
  if (entity.kind === "location") return scene.has(entity.id);
  // Carried along: with someone who is here.
  return (
    atScene(entity.id) ||
    world.links.some((link) => link.kind === "possesses" && link.target_id === entity.id && atScene(link.source_id))
  );
}
