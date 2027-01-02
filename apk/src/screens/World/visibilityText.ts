import type { TFunction } from "i18next";
import type { Fact, WorldState } from "@web/api/types";
import { visibilityActor } from "@web/features/world/worldModel";

/** A fact's audience in the words the user reads. */
export function visibilityText(t: TFunction, world: WorldState, fact: Pick<Fact, "visibility">): string {
  const actor = visibilityActor(world, fact.visibility);
  return actor
    ? t("play.world.visibility.actor_knownNamed", { name: actor.label })
    : t(`play.world.visibility.${fact.visibility.scope}`);
}
