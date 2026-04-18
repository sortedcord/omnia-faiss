import json
from typing import Any, Optional

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    ListItem,
    ListView,
    TextArea,
)

from omnia.tools.scenario_builder import DEFAULT_ENTITY


class EntityItem(ListItem):
    def __init__(self, index: int, entity: dict[str, Any]) -> None:
        super().__init__(Label(self._label(entity)))
        self.index = index

    @staticmethod
    def _label(entity: dict[str, Any]) -> str:
        name = str(entity.get("name") or "Unnamed").strip()
        entity_id = str(entity.get("id") or "no-id").strip()
        return f"{name} ({entity_id})"


class EntitiesScreen(Screen[Optional[dict[str, Any]]]):
    CSS = """
    Screen {
        layout: vertical;
    }
    #entities-main {
        height: 1fr;
    }
    #entity-left {
        width: 35%;
        min-width: 24;
        border: round $primary;
        padding: 1;
    }
    #entity-right {
        width: 1fr;
        border: round $primary;
        padding: 1;
    }
    #entity_list {
        height: 1fr;
    }
    #entity-form {
        height: 1fr;
    }
    #entity_stats,
    #entity_voice,
    #entity_memories {
        height: 4;
    }
    #entity-traits-label,
    #entity-stats-label,
    #entity-voice-label,
    #entity-memories-label {
        margin-top: 1;
    }
    #entity_status {
        height: 1;
        padding: 0 1;
    }
    """

    def __init__(self, scenario: dict[str, Any]) -> None:
        super().__init__()
        self.scenario = scenario
        self.entities = self.scenario.setdefault("entities", [])
        if not isinstance(self.entities, list):
            self.entities = []
            self.scenario["entities"] = self.entities
        self.selected_index: Optional[int] = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="entities-main"):
            with Vertical(id="entity-left"):
                yield Label("Entities", id="entity-title")
                yield ListView(id="entity_list")
                with Horizontal(id="entity-actions"):
                    yield Button("New", id="entity_new")
                    yield Button("Delete", id="entity_delete")
            with Vertical(id="entity-right"):
                yield Label("Entity Details", id="entity-current")
                with VerticalScroll(id="entity-form"):
                    yield Label("Entity ID", id="entity-id-label")
                    yield Input(id="entity_id")
                    yield Label("Name", id="entity-name-label")
                    yield Input(id="entity_name")
                    yield Label("Traits (comma-separated)", id="entity-traits-label")
                    yield Input(id="entity_traits")
                    yield Label("Stats (key=value per line)", id="entity-stats-label")
                    yield TextArea(id="entity_stats")
                    yield Label("Voice sample", id="entity-voice-label")
                    yield TextArea(id="entity_voice")
                    yield Label("Current mood", id="entity-mood-label")
                    yield Input(id="entity_mood")
                    yield Label("Location ID", id="entity-location-label")
                    yield Input(id="entity_location")
                    yield Label("Spatial descriptor", id="entity-spatial-label")
                    yield Input(id="entity_spatial")
                    yield Label(
                        "Memories (one per line; JSON allowed)",
                        id="entity-memories-label",
                    )
                    yield TextArea(id="entity_memories")
                with Horizontal(id="entity-actions-right"):
                    yield Button("Save", id="entity_save", variant="primary")
                    yield Button("Apply", id="entity_apply")
                    yield Button("Cancel", id="entity_cancel")
        yield Label("", id="entity_status")
        yield Footer()

    def on_mount(self) -> None:
        self._reload_entity_list(select_index=0 if self.entities else None)
        if self.entities:
            self._load_entity_into_form(self.entities[0])
            self.selected_index = 0
        else:
            self._load_entity_into_form(self._default_entity())
            self.selected_index = None
        self._set_status("Editing entities")

    def _set_status(self, message: str) -> None:
        self.query_one("#entity_status", Label).update(message)

    def _default_entity(self) -> dict[str, Any]:
        return json.loads(json.dumps(DEFAULT_ENTITY))

    def _load_entity_into_form(self, entity: dict[str, Any]) -> None:
        self.query_one("#entity_id", Input).value = str(entity.get("id", ""))
        self.query_one("#entity_name", Input).value = str(entity.get("name", ""))
        traits = entity.get("traits", [])
        if isinstance(traits, list):
            traits_text = ", ".join(str(t).strip() for t in traits if str(t).strip())
        else:
            traits_text = str(traits)
        self.query_one("#entity_traits", Input).value = traits_text

        stats = entity.get("stats", {})
        stats_lines = []
        if isinstance(stats, dict):
            for key, value in stats.items():
                stats_lines.append(f"{key}={value}")
        self.query_one("#entity_stats", TextArea).text = "\n".join(stats_lines)

        self.query_one("#entity_voice", TextArea).text = str(
            entity.get("voice_sample", "")
        )
        self.query_one("#entity_mood", Input).value = str(
            entity.get("current_mood", "")
        )

        metadata = (
            entity.get("metadata", {})
            if isinstance(entity.get("metadata"), dict)
            else {}
        )
        self.query_one("#entity_location", Input).value = str(
            metadata.get("location", "")
        )
        self.query_one("#entity_spatial", Input).value = str(
            metadata.get("spatial_descriptor", "")
        )

        memories = entity.get("memories", [])
        memory_lines = []
        if isinstance(memories, list):
            for memory in memories:
                if isinstance(memory, (dict, list)):
                    memory_lines.append(json.dumps(memory))
                else:
                    memory_lines.append(str(memory))
        self.query_one("#entity_memories", TextArea).text = "\n".join(memory_lines)

    def _build_entity_from_form(self) -> Optional[dict[str, Any]]:
        entity_id = self.query_one("#entity_id", Input).value.strip()
        name = self.query_one("#entity_name", Input).value.strip()
        if not entity_id or not name:
            self._set_status("Entity requires non-empty ID and name")
            return None

        entity = self._default_entity()
        entity["id"] = entity_id
        entity["name"] = name

        traits_value = self.query_one("#entity_traits", Input).value
        traits = [t.strip() for t in traits_value.split(",") if t.strip()]
        entity["traits"] = traits

        stats_text = self.query_one("#entity_stats", TextArea).text
        stats: dict[str, int] = {}
        for line in stats_text.splitlines():
            raw = line.strip()
            if not raw:
                continue
            if "=" not in raw:
                self._set_status(f"Invalid stats line (missing '='): {raw}")
                return None
            key, value = raw.split("=", 1)
            key = key.strip()
            value = value.strip()
            if not key or not value:
                self._set_status(f"Invalid stats line: {raw}")
                return None
            try:
                stats[key] = int(value)
            except ValueError:
                self._set_status(f"Stat value must be an integer: {raw}")
                return None
        entity["stats"] = stats

        entity["voice_sample"] = self.query_one("#entity_voice", TextArea).text.strip()
        mood = self.query_one("#entity_mood", Input).value.strip()
        entity["current_mood"] = mood if mood else "Neutral"

        entity["metadata"]["location"] = self.query_one(
            "#entity_location", Input
        ).value.strip()
        entity["metadata"]["spatial_descriptor"] = self.query_one(
            "#entity_spatial", Input
        ).value.strip()

        memories_text = self.query_one("#entity_memories", TextArea).text
        memories: list[Any] = []
        for line in memories_text.splitlines():
            raw = line.strip()
            if not raw:
                continue
            if raw.startswith(("{", "[")):
                try:
                    memories.append(json.loads(raw))
                except json.JSONDecodeError:
                    self._set_status(f"Invalid memory JSON: {raw}")
                    return None
            else:
                memories.append(raw)
        entity["memories"] = memories

        return entity

    def _reload_entity_list(self, select_index: Optional[int] = None) -> None:
        list_view = self.query_one("#entity_list", ListView)
        list_view.clear()
        for index, entity in enumerate(self.entities):
            list_view.append(EntityItem(index, entity))
        if select_index is not None and self.entities:
            clamped = max(0, min(select_index, len(self.entities) - 1))
            list_view.index = clamped
            self.selected_index = clamped

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, EntityItem):
            self.selected_index = event.item.index
            self._load_entity_into_form(self.entities[event.item.index])

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "entity_new":
            self.selected_index = None
            self._load_entity_into_form(self._default_entity())
            self._set_status("Creating new entity")
            return

        if button_id == "entity_save":
            entity = self._build_entity_from_form()
            if entity is None:
                return

            existing_ids = {
                e.get("id")
                for i, e in enumerate(self.entities)
                if i != self.selected_index
            }
            if entity["id"] in existing_ids:
                self._set_status(f"Entity ID '{entity['id']}' already exists")
                return

            if self.selected_index is None:
                self.entities.append(entity)
                self.selected_index = len(self.entities) - 1
            else:
                self.entities[self.selected_index] = entity

            self._reload_entity_list(select_index=self.selected_index)
            self._set_status("Entity saved")
            return

        if button_id == "entity_delete":
            if self.selected_index is None:
                self._set_status("Select an entity to delete")
                return
            removed = self.entities.pop(self.selected_index)
            self._reload_entity_list(select_index=self.selected_index)
            if self.entities:
                self._load_entity_into_form(
                    self.entities[min(self.selected_index, len(self.entities) - 1)]
                )
            else:
                self._load_entity_into_form(self._default_entity())
                self.selected_index = None
            self._set_status(f"Deleted {removed.get('name')}")
            return

        if button_id == "entity_apply":
            self.scenario["entities"] = self.entities
            self.dismiss(self.scenario)
            return

        if button_id == "entity_cancel":
            self.dismiss(None)
