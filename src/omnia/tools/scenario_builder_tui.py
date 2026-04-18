import json
from pathlib import Path
from typing import Any, Optional

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.reactive import reactive
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    ListItem,
    ListView,
    Rule,
    Select,
    TabbedContent,
    TabPane,
    TextArea,
)

from omnia.tools.scenario_builder import DEFAULT_SCENARIO
from omnia.tools.scenario_tui import EntitiesScreen, SpatialGraphScreen
from omnia.tools.scenario_tui.prompts import PathPrompt


class ScenarioItem(ListItem):
    def __init__(self, path: Path) -> None:
        super().__init__(Label(path.name))
        self.path = path


class ScenarioBuilderTUI(App):
    CSS = """
    Screen {
        layout: vertical;
    }
    #main {
        height: 1fr;
    }
    #left {
        width: 30%;
        min-width: 24;
        border: round $primary;
        padding: 1;
    }
    #right {
        width: 1fr;
        border: round $primary;
        padding: 1;
    }
    #scenario_list {
        height: 1fr;
    }
    #scenario-options {
        margin-bottom: 1;
        height: auto;
    }
    #scenario-tabs {
        height: 1fr;
        min-height: 1fr;
    }
    #scenario-metadata-tab,
    #scenario-json-tab {
        height: 1fr;
    }
    #metadata-form {
        height: 1fr;
        min-height: 1fr;
    }
    #metadata-actions {
        height: auto;
    }
    #meta-description,
    #world-description {
        height: 4;
    }
    #editor {
        height: 1fr;
    }
    #scenario-placeholder {
        height: 1fr;
        content-align: center middle;
        color: $text-muted;
    }
    #status {
        height: 1;
        padding: 0 1;
    }
    #prompt-title {
        padding: 1 1 0 1;
    }
    #prompt-input {
        margin: 0 1 1 1;
    }
    #prompt-buttons {
        padding: 0 1 1 1;
    }
    .hidden {
        display: none;
    }
    """

    current_path: reactive[Optional[Path]] = reactive(None)
    scenario_active: reactive[bool] = reactive(False)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="main"):
            with Vertical(id="left"):
                yield Label("Scenarios", id="left-title")
                yield ListView(id="scenario_list")
                with Horizontal(id="left-actions"):
                    yield Button("New", id="new")
                    yield Button("Import", id="import")
                    yield Button("Refresh", id="refresh")
                with Horizontal(id="left-save-actions"):
                    yield Button("Save", id="save", variant="primary")
                    yield Button("Export", id="export")
            with Vertical(id="right"):
                yield Label("No scenario loaded", id="current-path")
                yield Label(
                    "Create a new scenario or select one from the list to begin.",
                    id="scenario-placeholder",
                )
                with Horizontal(id="scenario-options"):
                    yield Button("Entities", id="entities")
                    yield Button("Spatial Graph", id="spatial_graph")
                with TabbedContent(id="scenario-tabs"):
                    with TabPane("Metadata", id="scenario-metadata-tab"):
                        with VerticalScroll(id="metadata-form"):
                            yield Label("Scenario Metadata", id="meta-title")
                            yield Label("Scenario ID", id="meta-id-label")
                            yield Input(id="meta_id")
                            yield Label("Title", id="meta-title-label")
                            yield Input(id="meta_title")
                            yield Label("Description", id="meta-desc-label")
                            yield TextArea(id="meta-description")
                            yield Label("World time", id="meta-worldtime-label")
                            yield Input(id="meta_world_time")
                            yield Label("Player ID", id="meta-player-label")
                            yield Select([], prompt="Select player", id="meta_player")
                            yield Label("Location ID", id="meta-location-label")
                            yield Select([], prompt="Select location", id="meta_location")
                            yield Rule()
                            yield Label("World Metadata", id="world-title")
                            yield Label("World ID", id="world-id-label")
                            yield Input(id="world_id")
                            yield Label("World name", id="world-name-label")
                            yield Input(id="world_name")
                            yield Label("World description", id="world-desc-label")
                            yield TextArea(id="world-description")
                        with Horizontal(id="metadata-actions"):
                            yield Button("Apply", id="metadata_apply", variant="primary")
                            yield Button("Reload", id="metadata_reload")
                    with TabPane("JSON", id="scenario-json-tab"):
                        yield TextArea(id="editor")
        yield Label("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        self._ensure_scenarios_dir()
        self._load_scenario_list()
        self._set_editor_text("")
        self._set_scenario_active(False)
        self._set_status("Select or create a scenario to begin")

    def _scenarios_dir(self) -> Path:
        return Path.cwd()

    def _ensure_scenarios_dir(self) -> None:
        self._scenarios_dir().mkdir(exist_ok=True)

    def _load_scenario_list(self) -> None:
        list_view = self.query_one("#scenario_list", ListView)
        list_view.clear()
        for path in sorted(self._scenarios_dir().glob("*.json")):
            list_view.append(ScenarioItem(path))

    def _set_status(self, message: str) -> None:
        self.query_one("#status", Label).update(message)

    def _set_current_path(self, path: Optional[Path]) -> None:
        self.current_path = path
        self._update_current_path_label()

    def _update_current_path_label(self) -> None:
        label = self.query_one("#current-path", Label)
        if not self.scenario_active:
            label.update("No scenario loaded")
        elif self.current_path:
            label.update(f"Editing: {self.current_path}")
        else:
            label.update("Editing: [new scenario]")

    def _set_editor_text(self, text: str) -> None:
        editor = self.query_one("#editor", TextArea)
        editor.text = text

    def _set_scenario_active(self, active: bool) -> None:
        self.scenario_active = active
        editor = self.query_one("#editor", TextArea)
        placeholder = self.query_one("#scenario-placeholder", Label)
        options = self.query_one("#scenario-options", Horizontal)
        tabs = self.query_one("#scenario-tabs", TabbedContent)
        for button_id in (
            "entities",
            "spatial_graph",
            "save",
            "export",
            "metadata_apply",
            "metadata_reload",
        ):
            self.query_one(f"#{button_id}", Button).disabled = not active
        if active:
            editor.remove_class("hidden")
            placeholder.add_class("hidden")
            options.remove_class("hidden")
            tabs.remove_class("hidden")
        else:
            editor.add_class("hidden")
            placeholder.remove_class("hidden")
            options.add_class("hidden")
            tabs.add_class("hidden")
        self._update_current_path_label()

    def _get_editor_text(self) -> str:
        return self.query_one("#editor", TextArea).text

    def _parse_editor_json(self) -> Optional[dict[str, Any]]:
        try:
            return json.loads(self._get_editor_text())
        except json.JSONDecodeError as exc:
            self._set_status(f"Invalid JSON: {exc}")
            return None

    def _collect_location_options(self, payload: dict[str, Any]) -> list[tuple[str, str]]:
        spatial_graph = payload.get("spatial_graph", {})
        world = spatial_graph.get("world", {})
        options: list[tuple[str, str]] = []
        seen: set[str] = set()

        def walk_locations(locations: list[dict[str, Any]]) -> None:
            for location in locations:
                location_id = str(location.get("id", "")).strip()
                location_name = str(location.get("name", "")).strip()
                if location_id and location_id not in seen:
                    seen.add(location_id)
                    label = (
                        f"{location_name} ({location_id})"
                        if location_name
                        else location_id
                    )
                    options.append((label, location_id))
                walk_locations(location.get("locations", []))

        for region in world.get("regions", []):
            walk_locations(region.get("locations", []))

        return options

    def _collect_entity_options(self, payload: dict[str, Any]) -> list[tuple[str, str]]:
        options: list[tuple[str, str]] = []
        for entity in payload.get("entities", []):
            entity_id = str(entity.get("id", "")).strip()
            name = str(entity.get("name", "")).strip()
            if not entity_id:
                continue
            label = f"{name} ({entity_id})" if name else entity_id
            options.append((label, entity_id))
        return options

    def _load_metadata_from_payload(self, payload: dict[str, Any]) -> None:
        meta = payload.get("scenario", {})
        self.query_one("#meta_id", Input).value = str(meta.get("id", ""))
        self.query_one("#meta_title", Input).value = str(meta.get("title", ""))
        self.query_one("#meta-description", TextArea).text = str(
            meta.get("description", "")
        )
        self.query_one("#meta_world_time", Input).value = str(
            meta.get("world_time", "")
        )

        entity_options = self._collect_entity_options(payload)
        player_select = self.query_one("#meta_player", Select)
        player_select.set_options(entity_options)
        player_value = str(meta.get("player_id", "")).strip()
        valid_player_ids = {value for _, value in entity_options}
        player_select.value = (
            player_value if player_value in valid_player_ids else Select.NULL
        )

        location_options = self._collect_location_options(payload)
        location_select = self.query_one("#meta_location", Select)
        location_select.set_options(location_options)
        location_value = str(meta.get("location", "")).strip()
        valid_location_ids = {value for _, value in location_options}
        location_select.value = (
            location_value if location_value in valid_location_ids else Select.NULL
        )

        spatial_graph = payload.get("spatial_graph", {})
        world = spatial_graph.get("world", {})
        self.query_one("#world_id", Input).value = str(world.get("id", ""))
        self.query_one("#world_name", Input).value = str(world.get("name", ""))
        self.query_one("#world-description", TextArea).text = str(
            world.get("description", "")
        )

    def _apply_metadata_changes(self) -> None:
        payload = self._parse_editor_json()
        if payload is None:
            return

        meta = payload.setdefault("scenario", {})
        meta["id"] = self.query_one("#meta_id", Input).value.strip()
        meta["title"] = self.query_one("#meta_title", Input).value.strip()
        meta["description"] = self.query_one("#meta-description", TextArea).text.strip()
        meta["world_time"] = self.query_one("#meta_world_time", Input).value.strip()

        player_select = self.query_one("#meta_player", Select)
        player_value = (
            "" if player_select.value is Select.NULL else str(player_select.value)
        )
        meta["player_id"] = player_value

        location_select = self.query_one("#meta_location", Select)
        location_value = (
            "" if location_select.value is Select.NULL else str(location_select.value)
        )
        meta["location"] = location_value

        spatial_graph = payload.setdefault("spatial_graph", {})
        world = spatial_graph.setdefault("world", {})
        world["id"] = self.query_one("#world_id", Input).value.strip()
        world["name"] = self.query_one("#world_name", Input).value.strip()
        world["description"] = self.query_one("#world-description", TextArea).text.strip()

        self._set_editor_text(json.dumps(payload, indent=2))
        self._set_status("Metadata updated")

    def _default_filename(self, payload: Optional[dict[str, Any]]) -> str:
        scenario_id = ""
        if payload:
            scenario_id = str(payload.get("scenario", {}).get("id", "")).strip()
        return f"{scenario_id}.json" if scenario_id else "scenario.json"

    def _resolve_save_path(self, path_str: str) -> Path:
        path = Path(path_str).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        if path.suffix != ".json":
            path = path.with_suffix(".json")
        return path

    def _load_from_path(self, path: Path) -> None:
        try:
            content = path.read_text()
        except FileNotFoundError:
            self._set_status(f"File not found: {path}")
            return
        except OSError as exc:
            self._set_status(f"Error reading {path}: {exc}")
            return

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            self._set_status(f"Invalid JSON in {path}: {exc}")
            return

        self._set_editor_text(json.dumps(parsed, indent=2))
        self._set_current_path(path)
        self._set_scenario_active(True)
        self._load_metadata_from_payload(parsed)
        self._set_status(f"Loaded {path}")

    def _write_to_path(self, path: Path) -> None:
        payload = self._parse_editor_json()
        if payload is None:
            return

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, indent=2) + "\n")
        except OSError as exc:
            self._set_status(f"Error saving {path}: {exc}")
            return
        if not path.exists():
            self._set_status(f"Save failed: {path}")
            return

        self._set_current_path(path)
        self._set_status(f"Saved {path}")
        self._load_scenario_list()

    def _open_import_prompt(self) -> None:
        self.push_screen(PathPrompt("Import from path"), callback=self._handle_import_path)

    def _handle_import_path(self, result: Optional[str]) -> None:
        if result:
            self._load_from_path(Path(result).expanduser())

    def _open_save_prompt(self, default_name: str) -> None:
        self.push_screen(
            PathPrompt("Save as (current directory)", default_name),
            callback=self._handle_save_path,
        )

    def _handle_save_path(self, result: Optional[str]) -> None:
        if result:
            self._write_to_path(self._resolve_save_path(result))

    def _open_export_prompt(self, default_name: str) -> None:
        self.push_screen(
            PathPrompt("Export to path", default_name),
            callback=self._handle_export_path,
        )

    def _handle_export_path(self, result: Optional[str]) -> None:
        if result:
            self._write_to_path(self._resolve_save_path(result))

    def _open_entities_screen(self) -> None:
        payload = self._parse_editor_json()
        if payload is None:
            return
        scenario_copy = json.loads(json.dumps(payload))
        self.push_screen(EntitiesScreen(scenario_copy), callback=self._handle_entities_result)

    def _handle_entities_result(self, result: Optional[dict[str, Any]]) -> None:
        if result is None:
            self._set_status("Entity changes discarded")
            return
        self._set_editor_text(json.dumps(result, indent=2))
        self._load_metadata_from_payload(result)
        self._set_status("Entities updated")

    def _open_spatial_screen(self) -> None:
        payload = self._parse_editor_json()
        if payload is None:
            return
        scenario_copy = json.loads(json.dumps(payload))
        self.push_screen(SpatialGraphScreen(scenario_copy), callback=self._handle_spatial_result)

    def _handle_spatial_result(self, result: Optional[dict[str, Any]]) -> None:
        if result is None:
            self._set_status("Spatial graph changes discarded")
            return
        self._set_editor_text(json.dumps(result, indent=2))
        self._load_metadata_from_payload(result)
        self._set_status("Spatial graph updated")

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, ScenarioItem):
            self._load_from_path(event.item.path)

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "new":
            payload = json.loads(json.dumps(DEFAULT_SCENARIO))
            payload["scenario"]["location"] = ""
            payload["scenario"]["player_id"] = ""
            self._set_editor_text(json.dumps(payload, indent=2))
            self._set_current_path(None)
            self._set_scenario_active(True)
            self._load_metadata_from_payload(payload)
            self._set_status("New scenario created")
        elif button_id == "refresh":
            self._load_scenario_list()
            self._set_status("Scenario list refreshed")
        elif button_id == "import":
            self._open_import_prompt()
        elif (
            button_id
            in {
                "save",
                "export",
                "entities",
                "spatial_graph",
                "metadata_apply",
                "metadata_reload",
            }
            and not self.scenario_active
        ):
            self._set_status("Load or create a scenario first")
            return
        elif button_id == "save":
            payload = self._parse_editor_json()
            if payload is None:
                return
            if self.current_path:
                self._write_to_path(self.current_path)
                return

            default_name = self._default_filename(payload)
            self._open_save_prompt(default_name)
        elif button_id == "export":
            payload = self._parse_editor_json()
            if payload is None:
                return
            default_name = self._default_filename(payload)
            self._open_export_prompt(default_name)
        elif button_id == "entities":
            self._open_entities_screen()
        elif button_id == "spatial_graph":
            self._open_spatial_screen()
        elif button_id == "metadata_apply":
            self._apply_metadata_changes()
        elif button_id == "metadata_reload":
            payload = self._parse_editor_json()
            if payload is None:
                return
            self._load_metadata_from_payload(payload)
            self._set_status("Metadata reloaded")


def main() -> None:
    ScenarioBuilderTUI().run()


if __name__ == "__main__":
    main()
