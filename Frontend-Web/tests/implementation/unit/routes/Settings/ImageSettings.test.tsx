import { configureStore } from "@reduxjs/toolkit";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { ApiError } from "../../../../../src/api/client";
import type {
  ImageCatalog,
  ImageCatalogLora,
  ImageCatalogModel,
  ImageSettingVersion,
} from "../../../../../src/api/types";
import { formatDateTime } from "../../../../../src/utils/formatDateTime";
import { ImageSettings } from "../../../../../src/routes/Settings/ImageSettings";

function model(overrides: Partial<ImageCatalogModel>): ImageCatalogModel {
  return {
    key: "sdxl.modal",
    name: "SDXL Test",
    adapter_name: "sdxl",
    prompt_style: "tags",
    lora_kind: "sdxl",
    steps: 20,
    guidance: 5,
    capabilities: [],
    ...overrides,
  };
}

function lora(overrides: Partial<ImageCatalogLora>): ImageCatalogLora {
  return {
    file: "hat.safetensors",
    label: "Hat",
    group: "Style",
    kind: "sdxl",
    strength: 0.8,
    min_strength: 0.2,
    max_strength: 1.2,
    trigger_words: ["hat"],
    sensitive: false,
    model_keys: ["sdxl.modal"],
    description: "Ein Hut",
    assistant_notes: "",
    source_name: null,
    ...overrides,
  };
}

const CATALOG: ImageCatalog = {
  models: [
    model({}),
    model({ key: "flat.modal", name: "Flat Test", prompt_style: "sentences", lora_kind: null, guidance: 0 }),
    model({ key: "refiner.modal", name: "Refiner Test", capabilities: ["sdxl_refine"], guidance: 4 }),
  ],
  loras: [
    lora({}),
    lora({ file: "cat.safetensors", label: "Cat", group: "Tiere", model_keys: ["sdxl.modal"], sensitive: true }),
    lora({ file: "other.safetensors", label: "Other", kind: "qwen", model_keys: ["flat.modal"] }),
  ],
};

function active(overrides: Partial<ImageSettingVersion> = {}): ImageSettingVersion {
  return {
    version_id: "00000000-0000-0000-0000-000000000001",
    model_key: "sdxl.modal",
    loras: [],
    max_loras: 6,
    refine_enabled: false,
    refine_model_key: null,
    refine_strength: 0.35,
    negative_prompt: null,
    refine_negative_prompt: null,
    created_at: "2026-10-05T10:00:00Z",
    created_by: "admin-1",
    is_active: true,
    ...overrides,
  };
}

function renderPage() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  render(
    <Provider store={store}>
      <ImageSettings />
    </Provider>,
  );
}

function mockLoad(setting: ImageSettingVersion | null, catalog: ImageCatalog = CATALOG) {
  vi.spyOn(client, "fetchImageCatalog").mockResolvedValue(catalog);
  vi.spyOn(client, "fetchImageSetting").mockResolvedValue({ setting });
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: true, turn_window: 3 });
  vi.spyOn(client, "fetchSceneImageAutomationSetting").mockResolvedValue({
    enabled: false,
    every_turns: 5,
    updated_at: null,
    updated_by: null,
  });
  vi.spyOn(client, "fetchImageAccounts").mockResolvedValue({
    accounts: [{ account_id: "standard", label: "Standard", editable: false, readable: true }],
    can_edit: true,
    active_account_id: "standard",
    updated_at: null,
    updated_by: null,
  });
}

describe("ImageSettings", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("says that the configuration defaults apply while nothing is saved", async () => {
    mockLoad(null);
    renderPage();

    expect(await screen.findByText(/Es gelten die Werte aus der Konfiguration/)).toBeInTheDocument();
    expect(screen.getByText("3 Modelle und 3 LoRAs im Katalog.")).toBeInTheDocument();
  });

  it("offers the account for new images on the same page", async () => {
    mockLoad(null);
    renderPage();

    expect(await screen.findByRole("combobox", { name: "Konto für neue Bilder" })).toHaveValue("standard");
  });

  it("imports a catalog file and reports counts and skipped entries", async () => {
    mockLoad(active());
    const imported = vi.spyOn(client, "importImageCatalog").mockResolvedValue({
      models_added: 1,
      models_updated: 2,
      loras_added: 3,
      loras_updated: 4,
      skipped: [{ kind: "lora", key: "x.safetensors", reason: "Modell fehlt" }],
    });
    renderPage();
    const input = await screen.findByLabelText("Katalogdatei (.toml) hochladen");

    await userEvent.upload(input, new File(["[[models]]"], "catalog.toml", { type: "text/plain" }));

    await waitFor(() => expect(imported).toHaveBeenCalledWith("[[models]]"));
    expect(await screen.findByText(/Modelle 1 neu, 2 aktualisiert; LoRAs 3 neu, 4 aktualisiert/)).toBeInTheDocument();
    expect(screen.getByText(/Übersprungen \(LoRA x\.safetensors\): Modell fehlt/)).toBeInTheDocument();
  });

  it("shows the backend message when the import is refused", async () => {
    mockLoad(active());
    vi.spyOn(client, "importImageCatalog").mockRejectedValue(
      new ApiError(422, { error: "invalid_image_catalog", detail: "Zeile 3 ungültig." }),
    );
    renderPage();

    await userEvent.upload(
      await screen.findByLabelText("Katalogdatei (.toml) hochladen"),
      new File(["kaputt"], "c.toml"),
    );

    expect(await screen.findByText(/Zeile 3 ungültig/)).toBeInTheDocument();
  });

  it("offers only the LoRAs that fit the model, grouped, and respects the maximum", async () => {
    mockLoad(active({ max_loras: 1 }));
    renderPage();
    await screen.findByRole("combobox", { name: "Bildmodell" });

    expect(screen.getByText("Hat")).toBeInTheDocument();
    expect(screen.getByText("Cat")).toBeInTheDocument();
    expect(screen.queryByText("Other")).not.toBeInTheDocument();
    expect(screen.getByText("Sensibel")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Tiere" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("checkbox", { name: /Hat/ }));

    expect(screen.getByRole("checkbox", { name: /Cat/ })).toBeDisabled();
    expect(screen.getByText(/1 von 1/)).toBeInTheDocument();
  });

  it("starts the weight at the LoRA strength, limits it and reorders the selection", async () => {
    mockLoad(active());
    renderPage();
    await screen.findByRole("combobox", { name: "Bildmodell" });

    await userEvent.click(screen.getByRole("checkbox", { name: /Hat/ }));
    await userEvent.click(screen.getByRole("checkbox", { name: /Cat/ }));
    const weight = screen.getByRole("spinbutton", { name: "Gewicht Hat" });

    expect(weight).toHaveValue(0.8);
    expect(weight).toHaveAttribute("min", "0.2");
    expect(weight).toHaveAttribute("max", "1.2");
    await userEvent.click(screen.getByRole("button", { name: "Cat nach vorn" }));
    const items = within(screen.getByRole("list", { name: "Ausgewählte LoRAs" })).getAllByRole("listitem");
    expect(items[0]).toHaveTextContent("Cat");
  });

  it("sets the weight with the slider and resets it to the catalog strength", async () => {
    mockLoad(active());
    renderPage();
    await userEvent.click(await screen.findByRole("checkbox", { name: /Hat/ }));
    const number = screen.getByRole("spinbutton", { name: "Gewicht Hat" });

    fireEvent.change(screen.getByRole("slider", { name: "Gewichtsregler Hat" }), { target: { value: "1.1" } });
    expect(number).toHaveValue(1.1);
    await userEvent.click(screen.getByRole("button", { name: "Gewicht Hat zurücksetzen" }));

    expect(number).toHaveValue(0.8);
  });

  it("hides the description until the row is expanded", async () => {
    mockLoad(active());
    renderPage();
    await screen.findByRole("combobox", { name: "Bildmodell" });

    expect(screen.queryByText("Ein Hut")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Beschreibung Hat" }));
    expect(screen.getByText("Ein Hut")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Alle einklappen" }));
    expect(screen.queryByText("Ein Hut")).not.toBeInTheDocument();
  });

  it("filters by search and by selection, and removes a LoRA with its chip", async () => {
    mockLoad(active());
    renderPage();
    await userEvent.click(await screen.findByRole("checkbox", { name: /Hat/ }));

    await userEvent.click(screen.getByRole("checkbox", { name: "Nur gewählte" }));
    expect(screen.queryByRole("checkbox", { name: /Cat/ })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("checkbox", { name: "Nur gewählte" }));
    await userEvent.type(screen.getByRole("searchbox", { name: "LoRAs suchen" }), "cat");
    expect(screen.queryByRole("checkbox", { name: /Hat/ })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Hat entfernen" }));
    await userEvent.clear(screen.getByRole("searchbox", { name: "LoRAs suchen" }));
    expect(screen.getByRole("checkbox", { name: /Hat/ })).not.toBeChecked();
  });

  it("saves only the marked trigger words and all of them when none is marked", async () => {
    mockLoad(active());
    const save = vi.spyOn(client, "saveImageSetting").mockResolvedValue(active());
    renderPage();
    await userEvent.click(await screen.findByRole("checkbox", { name: /Hat/ }));
    expect(screen.getByText(/Keins markiert: alle/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "hat" }));
    expect(screen.getByRole("button", { name: "hat" })).toHaveAttribute("aria-pressed", "true");
    await userEvent.click(screen.getByRole("button", { name: "Speichern" }));

    expect(save).toHaveBeenCalledWith(
      expect.objectContaining({ loras: [{ file: "hat.safetensors", weight: 0.8, trigger_words: ["hat"] }] }),
    );
  });

  it("drops LoRAs that do not fit a new model, but only after confirming", async () => {
    mockLoad(active({ loras: [{ file: "hat.safetensors", weight: 0.8 }] }));
    const confirm = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
    renderPage();
    const select = await screen.findByRole("combobox", { name: "Bildmodell" });

    await userEvent.selectOptions(select, "flat.modal");
    expect(select).toHaveValue("sdxl.modal");
    expect(screen.getByRole("spinbutton", { name: "Gewicht Hat" })).toBeInTheDocument();

    await userEvent.selectOptions(select, "flat.modal");
    expect(confirm).toHaveBeenCalledTimes(2);
    expect(select).toHaveValue("flat.modal");
    expect(screen.queryByRole("spinbutton", { name: "Gewicht Hat" })).not.toBeInTheDocument();
  });

  it("lists only refine-capable models and limits the strength", async () => {
    mockLoad(active());
    renderPage();
    await userEvent.click(await screen.findByRole("checkbox", { name: "Bild verfeinern" }));

    const refine = screen.getByRole("combobox", { name: "Verfeinerungsmodell" });
    expect(within(refine).getAllByRole("option").map((o) => o.textContent)).toEqual(["Refiner Test"]);
    const strength = screen.getByRole("spinbutton", { name: /Stärke/ });
    expect(strength).toHaveAttribute("min", "0.1");
    expect(strength).toHaveAttribute("max", "0.8");
  });

  it("disables the negative prompt for a model without guidance", async () => {
    mockLoad(active({ model_key: "flat.modal", negative_prompt: "blurry" }));
    renderPage();

    const field = await screen.findByRole("textbox", { name: /^Negativ-Prompt$/ });

    expect(field).toBeDisabled();
    expect(field).toHaveValue("blurry");
    expect(screen.getAllByText("Dieses Modell wertet keinen Negativ-Prompt aus.").length).toBeGreaterThan(0);
  });

  it("saves the draft as a new version", async () => {
    mockLoad(active());
    const save = vi.spyOn(client, "saveImageSetting").mockResolvedValue(active());
    renderPage();
    await userEvent.click(await screen.findByRole("checkbox", { name: /Hat/ }));
    await userEvent.type(screen.getByRole("textbox", { name: /^Negativ-Prompt$/ }), "ugly");

    await userEvent.click(screen.getByRole("button", { name: "Speichern" }));

    expect(save).toHaveBeenCalledWith({
      model_key: "sdxl.modal",
      loras: [{ file: "hat.safetensors", weight: 0.8, trigger_words: [] }],
      max_loras: 6,
      refine_enabled: false,
      refine_model_key: null,
      refine_strength: 0.35,
      negative_prompt: "ugly",
      refine_negative_prompt: null,
    });
  });

  it("shows the backend message when saving is refused", async () => {
    mockLoad(active());
    vi.spyOn(client, "saveImageSetting").mockRejectedValue(
      new ApiError(422, { error: "image_setting_unknown_model", detail: "Das Modell ist unbekannt." }),
    );
    renderPage();

    await userEvent.click(await screen.findByRole("button", { name: "Speichern" }));

    expect(await screen.findByText(/Das Modell ist unbekannt/)).toBeInTheDocument();
  });

  it("lists the history of saved versions on demand", async () => {
    mockLoad(active());
    vi.spyOn(client, "fetchImageSettingHistory").mockResolvedValue({
      versions: [active({ loras: [{ file: "hat.safetensors", weight: 1 }] })],
    });
    renderPage();

    await userEvent.click(await screen.findByRole("button", { name: "Verlauf" }));

    expect(await screen.findByText("sdxl.modal, 1 LoRA(s)")).toBeInTheDocument();
  });

  it("asks for an import when the catalog is empty", async () => {
    mockLoad(null, { models: [], loras: [] });
    renderPage();

    expect(await screen.findByText(/Der Katalog ist leer/)).toBeInTheDocument();
    expect(screen.getByLabelText("Katalogdatei (.toml) hochladen")).toBeInTheDocument();
  });

  describe("image setting history", () => {
    function history() {
      return within(document.querySelector<HTMLElement>(".settings-history")!);
    }

    async function openHistory() {
      renderPage();
      await userEvent.click(await screen.findByRole("button", { name: "Verlauf" }));
    }

    it("shows a loading hint until the versions arrive", async () => {
      mockLoad(active());
      vi.spyOn(client, "fetchImageSettingHistory").mockReturnValue(new Promise(() => {}));

      await openHistory();

      expect(history().getByText("Lade den Verlauf …")).toBeInTheDocument();
      expect(history().queryByRole("listitem")).not.toBeInTheDocument();
    });

    it("shows why the versions could not be loaded", async () => {
      mockLoad(active());
      vi.spyOn(client, "fetchImageSettingHistory").mockRejectedValue(
        new client.ApiError(500, { error: "boom", detail: "Speicher nicht erreichbar." }),
      );

      await openHistory();

      expect(await history().findByText(/Speicher nicht erreichbar\./)).toBeInTheDocument();
      expect(history().queryByRole("listitem")).not.toBeInTheDocument();
    });

    it("shows date, editor, the active mark and the line of each version", async () => {
      mockLoad(active());
      vi.spyOn(client, "fetchImageSettingHistory").mockResolvedValue({
        versions: [
          active({ loras: [{ file: "hat.safetensors", weight: 1 }] }),
          active({ version_id: "00000000-0000-0000-0000-000000000002", created_by: null, is_active: false, created_at: "2026-10-01T08:00:00Z" }),
        ],
      });

      await openHistory();

      const items = await history().findAllByRole("listitem");
      expect(items).toHaveLength(2);
      const cellsOf = (item: HTMLElement) =>
        [...item.querySelectorAll("div > span")].map((cell) => cell.textContent);
      expect(cellsOf(items[0])).toEqual([formatDateTime("2026-10-05T10:00:00Z"), "admin-1", "aktuell"]);
      expect(cellsOf(items[1])).toEqual([formatDateTime("2026-10-01T08:00:00Z"), "System"]);
      expect(within(items[0]).getByText("sdxl.modal, 1 LoRA(s)")).toBeInTheDocument();
      expect(within(items[1]).getByText("sdxl.modal, 0 LoRA(s)")).toBeInTheDocument();
    });
  });
});
