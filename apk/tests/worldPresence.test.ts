import type { EntityLink, WorldEntity, WorldState } from "@web/api/types";
import { isHere } from "../src/screens/World/presence";

const entity = (id: string, kind: WorldEntity["kind"]): WorldEntity => ({
  id, kind, label: id, description: "", actor: null, conditions: [], aliases: [],
});

const link = (source_id: string, target_id: string, kind: EntityLink["kind"]): EntityLink => ({
  id: `${source_id}-${target_id}`, source_id, target_id, kind,
  visibility: { scope: "public", actor_id: null }, quantity: null, description: null,
});

const world: WorldState = {
  entities: [
    entity("bridge", "location"), entity("deck", "location"), entity("mira", "character"),
    entity("tom", "character"), entity("key", "item"), entity("map", "item"), entity("lamp", "item"),
    entity("coin", "item"), entity("crew", "faction"),
  ],
  links: [
    link("mira", "bridge", "located_in"),
    link("tom", "deck", "located_in"),
    link("mira", "key", "possesses"),
    link("tom", "map", "possesses"),
    link("bridge", "lamp", "contains"),
    link("coin", "bridge", "located_in"),
  ],
  facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: ["bridge"],
};

const here = (id: string) => isHere(world, world.entities.find((item) => item.id === id)!);

test("the scene's place, and who and what is there, is here", () => {
  expect(["bridge", "mira", "key", "lamp", "coin"].filter(here)).toEqual(["bridge", "mira", "key", "lamp", "coin"]);
});

test("what is elsewhere or nowhere is not here", () => {
  expect(["deck", "tom", "map", "crew"].filter(here)).toEqual([]);
});
