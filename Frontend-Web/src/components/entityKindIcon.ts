import type { EntityKind } from "../api/types";
import { BannerIcon, KeyIcon, MapPinIcon, PawIcon, PersonIcon } from "../icons";

/** The sign of each kind of world entry. */
export const ENTITY_KIND_ICON: Record<EntityKind, typeof PersonIcon> = {
  character: PersonIcon,
  location: MapPinIcon,
  item: KeyIcon,
  creature: PawIcon,
  faction: BannerIcon,
};
