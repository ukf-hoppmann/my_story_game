// One fact: what it concerns, and which figures know it.
import { useTranslation } from "react-i18next";
import type { Fact } from "@web/api/types";
import { factInactiveSince, historyFacts } from "@web/features/world/worldModel";
import { Knowers, Row, Section, Visibility, type WorldPages } from "./parts";

export function FactPage({ pages, fact }: { pages: WorldPages; fact: Fact }) {
  const { t } = useTranslation();
  const { world } = pages;
  const subject = world.entities.find((entity) => entity.id === fact.subject_id);
  const past = historyFacts(world).some((item) => item.id === fact.id);

  return (
    <>
      <h2>{t("app.world.fact")}</h2>
      <p className="world-description">{fact.statement}</p>
      <p className="world-pills">
        <Visibility world={world} fact={fact} />
        {past && <span>{t("app.world.inactive", { turn: factInactiveSince(world, fact) })}</span>}
      </p>
      <Section title={t("play.world.subject")}>
        {subject ? (
          <div className="world-rows">
            <Row onClick={() => pages.openEntry(subject)}>
              <strong>{subject.label}</strong>
            </Row>
          </div>
        ) : (
          <p className="world-empty">{t("play.world.noSubject")}</p>
        )}
      </Section>
      <Section title={t("play.world.knowers")}>
        {pages.turnControl}
        <Knowers pages={pages} factId={fact.id} />
      </Section>
    </>
  );
}
