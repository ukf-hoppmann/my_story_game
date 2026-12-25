import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  useImageCatalogQuery,
  useImageSettingHistoryQuery,
  useImageSettingQuery,
  useImportImageCatalogMutation,
  useSaveImageSettingMutation,
} from "../../api/apiSlice";
import type {
  ImageCatalog,
  ImageCatalogLora,
  ImageCatalogModel,
  ImageSettingFields,
  ImageSettingVersion,
  SceneImageLora,
} from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { formatDateTime } from "../../utils/formatDateTime";
import { ImageAutomationSettings } from "./ImageAutomationSettings";

const DEFAULT_MAX_LORAS = 6;
const MAX_LORAS_LIMIT = 10;
const MIN_REFINE_STRENGTH = 0.1;
const MAX_REFINE_STRENGTH = 0.8;
const DEFAULT_REFINE_STRENGTH = 0.35;
const DEFAULT_MIN_WEIGHT = 0;
const DEFAULT_MAX_WEIGHT = 2;
const SDXL_REFINE = "sdxl_refine";

/** Same rule as the backend: a LoRA fits when the model is on its list and, if the
 *  model names a LoRA kind, the kinds match. */
function isCompatible(lora: ImageCatalogLora, model: ImageCatalogModel | undefined): boolean {
  return (
    model !== undefined &&
    lora.model_keys.includes(model.key) &&
    (model.lora_kind === null || lora.kind === model.lora_kind)
  );
}

function takesNegativePrompt(model: ImageCatalogModel | undefined): boolean {
  return model !== undefined && (model.guidance ?? 0) > 0;
}

function readText(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(file);
  });
}

function emptyToNull(text: string): string | null {
  return text.trim() === "" ? null : text;
}

function initialFields(catalog: ImageCatalog, active: ImageSettingVersion | null): ImageSettingFields {
  if (active) {
    return {
      model_key: active.model_key,
      loras: active.loras,
      max_loras: active.max_loras,
      refine_enabled: active.refine_enabled,
      refine_model_key: active.refine_model_key,
      refine_strength: active.refine_strength,
      negative_prompt: active.negative_prompt,
      refine_negative_prompt: active.refine_negative_prompt,
    };
  }
  return {
    model_key: catalog.models[0]?.key ?? "",
    loras: [],
    max_loras: DEFAULT_MAX_LORAS,
    refine_enabled: false,
    refine_model_key: null,
    refine_strength: DEFAULT_REFINE_STRENGTH,
    negative_prompt: null,
    refine_negative_prompt: null,
  };
}

function CatalogImport({ catalog }: { catalog: ImageCatalog }) {
  const { t } = useTranslation();
  const [importCatalog, importState] = useImportImageCatalogMutation();
  const result = importState.data;

  const handleFile = async (file: File | undefined) => {
    if (file) {
      await importCatalog(await readText(file));
    }
  };

  return (
    <div className="settings-group">
      <div className="settings-group-head">
        <h3>{t("settings.images.catalog.title")}</h3>
      </div>
      <p className="settings-muted">
        {t("settings.images.catalog.summary", {
          models: catalog.models.length,
          loras: catalog.loras.length,
        })}
      </p>
      <label className="settings-field">
        <span>{t("settings.images.catalog.file")}</span>
        <input
          type="file"
          accept=".toml,text/plain"
          disabled={importState.isLoading}
          onChange={(event) => void handleFile(event.target.files?.[0])}
        />
      </label>
      <ErrorBanner
        error={importState.error}
        fallbackKey="settings.images.catalog.importError"
        className="settings-error"
      />
      {result && (
        <div role="status">
          <p>
            {t("settings.images.catalog.result", {
              modelsAdded: result.models_added,
              modelsUpdated: result.models_updated,
              lorasAdded: result.loras_added,
              lorasUpdated: result.loras_updated,
            })}
          </p>
          {result.skipped.length > 0 && (
            <ul className="settings-muted">
              {result.skipped.map((entry) => (
                <li key={`${entry.kind}:${entry.key}`}>
                  {t("settings.images.catalog.skipped", {
                    kind: t(`settings.images.catalog.kind.${entry.kind}`),
                    key: entry.key,
                    reason: entry.reason,
                  })}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

function LoraRow({
  lora,
  selected,
  disabled,
  open,
  onToggle,
  onOpen,
  onWeight,
  onTriggerWord,
}: {
  lora: ImageCatalogLora;
  selected: SceneImageLora | undefined;
  disabled: boolean;
  open: boolean;
  onToggle: (on: boolean) => void;
  onOpen: (open: boolean) => void;
  onWeight: (weight: number) => void;
  onTriggerWord: (word: string) => void;
}) {
  const { t } = useTranslation();
  const checked = selected !== undefined;
  const chosen = selected?.trigger_words ?? [];
  const min = lora.min_strength ?? DEFAULT_MIN_WEIGHT;
  const max = lora.max_strength ?? DEFAULT_MAX_WEIGHT;
  return (
    <div className={`settings-lora${checked ? " settings-lora--selected" : ""}`}>
      <div className="settings-lora-head">
        <label>
          <input type="checkbox" checked={checked} disabled={disabled} onChange={(event) => onToggle(event.target.checked)} />
          <span className="settings-lora-name">{lora.label}</span>
          {lora.sensitive && (
            <span className="settings-badge settings-badge--modified">{t("settings.images.loras.sensitive")}</span>
          )}
        </label>
        {lora.description && (
          <button
            type="button"
            className="settings-lora-expand"
            aria-expanded={open}
            aria-label={t("settings.images.loras.details", { label: lora.label })}
            onClick={() => onOpen(!open)}
          >
            {open ? "▾" : "▸"}
          </button>
        )}
      </div>
      {checked && (
        <div className="settings-lora-weight">
          <input
            type="range"
            aria-label={t("settings.images.loras.weightSlider", { label: lora.label })}
            min={min}
            max={max}
            step={0.05}
            value={selected.weight}
            onChange={(event) => onWeight(Number(event.target.value))}
          />
          <input
            type="number"
            aria-label={t("settings.images.loras.weight", { label: lora.label })}
            min={min}
            max={max}
            step={0.05}
            value={selected.weight}
            onChange={(event) => onWeight(Number(event.target.value))}
          />
          <Button
            variant="ghost"
            aria-label={t("settings.images.loras.reset", { label: lora.label })}
            disabled={selected.weight === lora.strength}
            onClick={() => onWeight(lora.strength)}
          >
            {t("settings.images.loras.resetShort")}
          </Button>
        </div>
      )}
      {lora.trigger_words.length > 0 && (
        <div className="settings-lora-triggers">
          {checked ? (
            <>
              <ul aria-label={t("settings.images.loras.triggerList", { label: lora.label })}>
                {lora.trigger_words.map((word) => (
                  <li key={word}>
                    <button
                      type="button"
                      className="settings-chip"
                      aria-pressed={chosen.includes(word)}
                      onClick={() => onTriggerWord(word)}
                    >
                      {word}
                    </button>
                  </li>
                ))}
              </ul>
              <span className="settings-muted">
                {chosen.length === 0 ? t("settings.images.loras.triggersAll") : t("settings.images.loras.triggersChosen")}
              </span>
            </>
          ) : (
            <ul aria-label={t("settings.images.loras.triggerList", { label: lora.label })}>
              {lora.trigger_words.map((word) => (
                <li key={word} className="settings-chip settings-chip--static">
                  {word}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {open && lora.description && <p className="settings-muted settings-lora-description">{lora.description}</p>}
    </div>
  );
}

function groupLoras(loras: ImageCatalogLora[]): [string, ImageCatalogLora[]][] {
  const groups = new Map<string, ImageCatalogLora[]>();
  for (const lora of loras) {
    groups.set(lora.group, [...(groups.get(lora.group) ?? []), lora]);
  }
  return [...groups.entries()];
}

function SettingHistory() {
  const { t } = useTranslation();
  const { data, isLoading, error } = useImageSettingHistoryQuery();
  return (
    <div className="settings-history">
      {isLoading && <p className="settings-muted">{t("settings.historyLoading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.historyError" className="settings-error" />
      {data && (
        <ul>
          {data.versions.map((version) => (
            <li key={version.version_id} className="settings-history-item">
              <div className="settings-history-meta">
                <span>{formatDateTime(version.created_at)}</span>
                <span>{version.created_by ?? t("settings.system")}</span>
                {version.is_active && (
                  <span className="settings-badge settings-badge--active">{t("settings.active")}</span>
                )}
              </div>
              <p className="settings-history-text">
                {t("settings.images.historyLine", {
                  model: version.model_key,
                  count: version.loras.length,
                })}
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Keyed by the active version by its parent, so a save replaces the draft. */
function SettingForm({
  catalog,
  active,
}: {
  catalog: ImageCatalog;
  active: ImageSettingVersion | null;
}) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<ImageSettingFields>(() => initialFields(catalog, active));
  const [historyOpen, setHistoryOpen] = useState(false);
  const [save, saveState] = useSaveImageSettingMutation();

  const model = catalog.models.find((entry) => entry.key === draft.model_key);
  const refineModels = catalog.models.filter((entry) => entry.capabilities.includes(SDXL_REFINE));
  const refineModel = catalog.models.find((entry) => entry.key === draft.refine_model_key);
  const compatible = catalog.loras.filter((lora) => isCompatible(lora, model));
  const loraByFile = new Map(catalog.loras.map((lora) => [lora.file, lora]));
  const selectedFiles = new Set(draft.loras.map((lora) => lora.file));
  const limitReached = draft.loras.length >= draft.max_loras;
  const [query, setQuery] = useState("");
  const [onlySelected, setOnlySelected] = useState(false);
  const [openFiles, setOpenFiles] = useState<Set<string>>(() => new Set());
  const needle = query.trim().toLowerCase();
  const visible = compatible.filter(
    (lora) =>
      (!onlySelected || selectedFiles.has(lora.file)) &&
      (needle === "" || `${lora.label} ${lora.group} ${lora.trigger_words.join(" ")}`.toLowerCase().includes(needle)),
  );
  const negativeActive = takesNegativePrompt(model);
  const refineNegativeActive = draft.refine_enabled && takesNegativePrompt(refineModel);

  const patch = (changes: Partial<ImageSettingFields>) => setDraft((current) => ({ ...current, ...changes }));

  const changeModel = (key: string) => {
    const next = catalog.models.find((entry) => entry.key === key);
    const kept = draft.loras.filter((selected) => {
      const lora = loraByFile.get(selected.file);
      return lora !== undefined && isCompatible(lora, next);
    });
    if (kept.length < draft.loras.length && !window.confirm(t("settings.images.model.dropLoras"))) {
      return;
    }
    patch({ model_key: key, loras: kept });
  };

  const toggleLora = (lora: ImageCatalogLora, on: boolean) => {
    patch({
      loras: on
        ? [...draft.loras, { file: lora.file, weight: lora.strength, trigger_words: [] }]
        : draft.loras.filter((selected) => selected.file !== lora.file),
    });
  };

  const removeLora = (file: string) => patch({ loras: draft.loras.filter((l) => l.file !== file) });

  const setOpen = (file: string, open: boolean) =>
    setOpenFiles((current) => {
      const next = new Set(current);
      if (open) {
        next.add(file);
      } else {
        next.delete(file);
      }
      return next;
    });

  /** Marks or unmarks one trigger word; an empty list means "all words of the LoRA". */
  const toggleTriggerWord = (file: string, word: string) =>
    patch({
      loras: draft.loras.map((l) => {
        if (l.file !== file) {
          return l;
        }
        const chosen = l.trigger_words ?? [];
        return {
          ...l,
          trigger_words: chosen.includes(word) ? chosen.filter((w) => w !== word) : [...chosen, word],
        };
      }),
    });

  const setWeight = (file: string, weight: number) =>
    patch({ loras: draft.loras.map((l) => (l.file === file ? { ...l, weight } : l)) });

  const move = (index: number, offset: -1 | 1) => {
    const target = index + offset;
    if (target < 0 || target >= draft.loras.length) {
      return;
    }
    const next: SceneImageLora[] = [...draft.loras];
    [next[index], next[target]] = [next[target], next[index]];
    patch({ loras: next });
  };

  const setMaxLoras = (value: number) => patch({ max_loras: value });

  const submit = () =>
    void save({
      ...draft,
      refine_model_key: draft.refine_enabled ? draft.refine_model_key : null,
      negative_prompt: emptyToNull(draft.negative_prompt ?? ""),
      refine_negative_prompt: emptyToNull(draft.refine_negative_prompt ?? ""),
    });

  const canSave =
    !saveState.isLoading &&
    draft.model_key !== "" &&
    (!draft.refine_enabled || draft.refine_model_key !== null);

  return (
    <div className="settings-group">
      <div className="settings-group-head">
        <h3>{t("settings.images.setting.title")}</h3>
      </div>
      <p className="settings-muted">
        {active
          ? t("settings.images.setting.active", {
              time: formatDateTime(active.created_at),
              author: active.created_by ?? t("settings.system"),
            })
          : t("settings.images.setting.fallback")}
      </p>

      <label className="settings-field">
        <span>{t("settings.images.model.label")}</span>
        <select value={draft.model_key} onChange={(event) => changeModel(event.target.value)}>
          {catalog.models.map((entry) => (
            <option key={entry.key} value={entry.key}>
              {entry.name} · {t(`settings.images.promptStyle.${entry.prompt_style}`)}
            </option>
          ))}
        </select>
      </label>

      <fieldset className="settings-field">
        <legend>
          {t("settings.images.loras.title")} ({t("settings.images.loras.count", { count: draft.loras.length, max: draft.max_loras })})
        </legend>
        <label className="settings-field">
          <span>{t("settings.images.loras.max")}</span>
          <input
            type="number"
            min={1}
            max={MAX_LORAS_LIMIT}
            step={1}
            value={draft.max_loras}
            onChange={(event) => setMaxLoras(Number(event.target.value))}
          />
        </label>
        {compatible.length === 0 && <p className="settings-muted">{t("settings.images.loras.none")}</p>}
        {draft.loras.length > 0 && (
          <ol className="settings-lora-chips" aria-label={t("settings.images.loras.selected")}>
            {draft.loras.map((selected, index) => {
              const label = loraByFile.get(selected.file)?.label ?? selected.file;
              return (
                <li key={selected.file} className="settings-lora-chip">
                  <span>{label}</span>
                  <button
                    type="button"
                    aria-label={t("settings.images.loras.up", { label })}
                    disabled={index === 0}
                    onClick={() => move(index, -1)}
                  >
                    ←
                  </button>
                  <button
                    type="button"
                    aria-label={t("settings.images.loras.down", { label })}
                    disabled={index === draft.loras.length - 1}
                    onClick={() => move(index, 1)}
                  >
                    →
                  </button>
                  <button
                    type="button"
                    aria-label={t("settings.images.loras.remove", { label })}
                    onClick={() => removeLora(selected.file)}
                  >
                    ×
                  </button>
                </li>
              );
            })}
          </ol>
        )}
        {compatible.length > 0 && (
          <div className="settings-lora-tools">
            <input
              type="search"
              aria-label={t("settings.images.loras.search")}
              placeholder={t("settings.images.loras.search")}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            <label>
              <input type="checkbox" checked={onlySelected} onChange={(event) => setOnlySelected(event.target.checked)} />{" "}
              {t("settings.images.loras.onlySelected")}
            </label>
            <Button variant="ghost" onClick={() => setOpenFiles(new Set(compatible.map((lora) => lora.file)))}>
              {t("settings.images.loras.expandAll")}
            </Button>
            <Button variant="ghost" onClick={() => setOpenFiles(new Set())}>
              {t("settings.images.loras.collapseAll")}
            </Button>
          </div>
        )}
        {groupLoras(visible).map(([group, entries]) => {
          const count = entries.filter((lora) => selectedFiles.has(lora.file)).length;
          return (
            <div key={group}>
              <h4>
                {group || t("settings.images.loras.noGroup")}
                {count > 0 && <span className="settings-lora-count"> {t("settings.images.loras.groupSelected", { count })}</span>}
              </h4>
              {entries.map((lora) => {
                const selected = draft.loras.find((item) => item.file === lora.file);
                return (
                  <LoraRow
                    key={lora.file}
                    lora={lora}
                    selected={selected}
                    disabled={selected === undefined && limitReached}
                    open={openFiles.has(lora.file)}
                    onToggle={(on) => toggleLora(lora, on)}
                    onOpen={(open) => setOpen(lora.file, open)}
                    onWeight={(weight) => setWeight(lora.file, weight)}
                    onTriggerWord={(word) => toggleTriggerWord(lora.file, word)}
                  />
                );
              })}
            </div>
          );
        })}
      </fieldset>

      <fieldset className="settings-field">
        <legend>{t("settings.images.refine.title")}</legend>
        <label>
          <input
            type="checkbox"
            checked={draft.refine_enabled}
            onChange={(event) =>
              patch({
                refine_enabled: event.target.checked,
                refine_model_key: event.target.checked
                  ? (draft.refine_model_key ?? refineModels[0]?.key ?? null)
                  : draft.refine_model_key,
              })
            }
          />{" "}
          {t("settings.images.refine.enabled")}
        </label>
        {draft.refine_enabled && (
          <>
            <label className="settings-field">
              <span>{t("settings.images.refine.model")}</span>
              <select
                value={draft.refine_model_key ?? ""}
                onChange={(event) => patch({ refine_model_key: event.target.value || null })}
              >
                {refineModels.map((entry) => (
                  <option key={entry.key} value={entry.key}>
                    {entry.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="settings-field">
              <span>{t("settings.images.refine.strength")}</span>
              <input
                type="number"
                min={MIN_REFINE_STRENGTH}
                max={MAX_REFINE_STRENGTH}
                step={0.05}
                value={draft.refine_strength}
                onChange={(event) => patch({ refine_strength: Number(event.target.value) })}
              />
            </label>
          </>
        )}
      </fieldset>

      <label className="settings-field">
        <span>{t("settings.images.negative.main")}</span>
        <textarea
          className="settings-textarea"
          rows={2}
          aria-label={t("settings.images.negative.main")}
          disabled={!negativeActive}
          value={draft.negative_prompt ?? ""}
          onChange={(event) => patch({ negative_prompt: event.target.value })}
        />
        {!negativeActive && <span className="settings-muted">{t("settings.images.negative.unsupported")}</span>}
      </label>
      <label className="settings-field">
        <span>{t("settings.images.negative.refine")}</span>
        <textarea
          className="settings-textarea"
          rows={2}
          aria-label={t("settings.images.negative.refine")}
          disabled={!refineNegativeActive}
          value={draft.refine_negative_prompt ?? ""}
          onChange={(event) => patch({ refine_negative_prompt: event.target.value })}
        />
        {!refineNegativeActive && (
          <span className="settings-muted">{t("settings.images.negative.unsupported")}</span>
        )}
      </label>

      <ErrorBanner error={saveState.error} fallbackKey="settings.saveError" className="settings-error" />
      <div className="settings-entry-actions">
        <Button disabled={!canSave} onClick={submit}>
          {t("settings.save")}
        </Button>
        <Button variant="ghost" onClick={() => setHistoryOpen((open) => !open)}>
          {historyOpen ? t("settings.hideHistory") : t("settings.history")}
        </Button>
      </div>
      {historyOpen && <SettingHistory />}
    </div>
  );
}

/**
 * Admin page "Bilder": when images are created automatically, and below that
 * how they are made: import the image catalog and choose model, LoRAs,
 * refinement and negative prompts used for every scene image. Every save is a
 * new version; without one the defaults from the backend configuration apply.
 */
export function ImageSettings() {
  const { t } = useTranslation();
  const catalog = useImageCatalogQuery();
  const setting = useImageSettingQuery();

  return (
    <section className="settings-section">
      <div className="settings-section-head">
        <h2>{t("settings.images.heading")}</h2>
      </div>
      <p className="settings-muted">{t("settings.images.intro")}</p>
      <ImageAutomationSettings />
      {(catalog.isLoading || setting.isLoading) && (
        <p className="settings-muted">{t("settings.images.loading")}</p>
      )}
      <ErrorBanner
        error={catalog.error ?? setting.error}
        fallbackKey="settings.images.loadError"
        className="settings-error"
      />
      {catalog.data && setting.data && (
        <>
          <CatalogImport catalog={catalog.data} />
          {catalog.data.models.length === 0 ? (
            <p className="settings-muted">{t("settings.images.emptyCatalog")}</p>
          ) : (
            <SettingForm
              key={setting.data.setting?.version_id ?? "none"}
              catalog={catalog.data}
              active={setting.data.setting}
            />
          )}
        </>
      )}
    </section>
  );
}
