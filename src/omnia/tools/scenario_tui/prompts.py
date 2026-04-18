from typing import Optional

from textual.app import ComposeResult
from textual.containers import Grid, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label


class PathPrompt(ModalScreen[Optional[str]]):
    def __init__(self, title: str, default: str = "") -> None:
        super().__init__()
        self.title = title
        self.default = default

    def compose(self) -> ComposeResult:
        yield Label(self.title, id="prompt-title")
        yield Input(value=self.default, id="prompt-input")
        with Horizontal(id="prompt-buttons"):
            yield Button("OK", id="ok", variant="primary")
            yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one(Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "ok":
            value = self.query_one(Input).value.strip()
            self.dismiss(value or None)
        else:
            self.dismiss(None)


class NodeTypePrompt(ModalScreen[Optional[str]]):
    CSS = """
    NodeTypePrompt {
        align: center middle;
    }
    #dialog {
        layout: grid;
        grid-size: 2;
        grid-gutter: 1 2;
        grid-rows: 1fr 3;
        padding: 0 1;
        width: 60;
        height: 11;
        border: thick $background 80%;
        background: $surface;
    }
    #node-type-title {
        column-span: 2;
        content-align: center middle;
    }
    """

    def compose(self) -> ComposeResult:
        with Grid(id="dialog"):
            yield Label("Select node type", id="node-type-title")
            yield Button("🗺️ Region", id="node_region", variant="primary")
            yield Button("📍 Location", id="node_location")
            yield Button("⭐ POI", id="node_poi")
            yield Button("Cancel", id="node_cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "node_region":
            self.dismiss("region")
        elif event.button.id == "node_location":
            self.dismiss("location")
        elif event.button.id == "node_poi":
            self.dismiss("poi")
        else:
            self.dismiss(None)
