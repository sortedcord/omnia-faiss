import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.tree import Tree
from rich.syntax import Syntax


console = Console()
logger = logging.getLogger(__name__)


# Default templates and structures
DEFAULT_SCENARIO = {
    "scenario": {
        "id": "",
        "title": "",
        "description": "",
        "player_id": "player",
        "world_time": "2026-04-14 12:00",
        "location": "Village",
    },
    "entities": [],
    "spatial_graph": {
        "world": {
            "id": "world",
            "name": "The World",
            "description": "A vast and mysterious realm.",
            "regions": [],
        }
    },
}

DEFAULT_ENTITY = {
    "id": "",
    "name": "",
    "traits": [],
    "stats": {},
    "voice_sample": "",
    "current_mood": "Neutral",
    "memories": [],
    "metadata": {"location": "", "spatial_descriptor": ""},
}

DEFAULT_LOCATION = {"id": "", "name": "", "description": "", "pois": []}

DEFAULT_POI = {"id": "", "name": "", "description": "", "connections": []}

DEFAULT_CONNECTION = {
    "target": "",
    "portal": "",
    "portal_state_descriptor": "open",
    "vision_prop": 5,
    "sound_prop": 5,
    "bidirectional": True,
}


class ScenarioBuilder:
    """Interactive scenario builder with rich CLI interface."""

    def __init__(self):
        self.scenario = json.loads(json.dumps(DEFAULT_SCENARIO))
        self.entities_dict: Dict[str, Dict[str, Any]] = {}

    def run(self) -> None:
        """Start the interactive scenario builder."""
        console.clear()
        self._show_welcome()

        while True:
            choice = self._show_main_menu()

            if choice == "1":
                self._edit_scenario_metadata()
            elif choice == "2":
                self._manage_entities()
            elif choice == "3":
                self._manage_spatial_graph()
            elif choice == "4":
                self._preview_scenario()
            elif choice == "5":
                if self._save_scenario():
                    break
            elif choice == "6":
                if Confirm.ask("[yellow]Exit without saving?"):
                    console.print("[red]✗ Scenario discarded.[/red]")
                    break

    def _show_welcome(self) -> None:
        """Display welcome message."""
        welcome_text = """
[bold cyan]╔════════════════════════════════════════════╗[/bold cyan]
[bold cyan]║[/bold cyan]  [bold]Omnia Scenario Builder[/bold]                  [bold cyan]║[/bold cyan]
[bold cyan]║[/bold cyan]  Create interactive game scenarios        [bold cyan]║[/bold cyan]
[bold cyan]╚════════════════════════════════════════════╝[/bold cyan]

Create compelling scenarios with entities, locations, and spatial connections.
"""
        console.print(welcome_text)

    def _show_main_menu(self) -> str:
        """Show main menu and return user choice."""
        console.print("\n[bold]Main Menu[/bold]")
        console.print(
            "1. [cyan]Scenario Metadata[/cyan] - Title, description, world time"
        )
        console.print("2. [cyan]Manage Entities[/cyan] - Add, edit, remove characters")
        console.print("3. [cyan]Spatial Graph[/cyan] - Locations, POIs, connections")
        console.print("4. [cyan]Preview[/cyan] - View complete scenario")
        console.print("5. [cyan]Save Scenario[/cyan] - Save to JSON file")
        console.print("6. [cyan]Exit[/cyan] - Quit without saving")

        choice = Prompt.ask("\nChoice", choices=["1", "2", "3", "4", "5", "6"])
        return choice

    # ═══════════════════════════════════════════════════════════════════════════
    # SCENARIO METADATA
    # ═══════════════════════════════════════════════════════════════════════════

    def _edit_scenario_metadata(self) -> None:
        """Edit scenario metadata (title, description, etc.)."""
        console.clear()
        console.print("[bold cyan]Scenario Metadata[/bold cyan]\n")

        meta = self.scenario["scenario"]

        # Scenario ID
        meta["id"] = Prompt.ask("Scenario ID", default=meta["id"], console=console)

        # Title
        meta["title"] = Prompt.ask("Title", default=meta["title"], console=console)

        # Description
        console.print("\nEnter description (press Enter twice to finish):")
        lines = []
        while True:
            line = input()
            if not line:
                if lines:
                    break
            else:
                lines.append(line)
        if lines:
            meta["description"] = "\n".join(lines)

        # World time
        meta["world_time"] = Prompt.ask(
            "World time (YYYY-MM-DD HH:MM)", default=meta["world_time"], console=console
        )

        # Player ID
        meta["player_id"] = Prompt.ask(
            "Player entity ID", default=meta["player_id"], console=console
        )

        # Location
        meta["location"] = Prompt.ask(
            "Starting location", default=meta["location"], console=console
        )

        console.print("[green]✓ Scenario metadata updated[/green]")

    # ═══════════════════════════════════════════════════════════════════════════
    # ENTITIES MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    def _manage_entities(self) -> None:
        """Manage entities menu."""
        while True:
            console.clear()
            console.print("[bold cyan]Manage Entities[/bold cyan]\n")

            self._list_entities()

            console.print("\n1. [cyan]Add Entity[/cyan]")
            console.print("2. [cyan]Edit Entity[/cyan]")
            console.print("3. [cyan]Remove Entity[/cyan]")
            console.print("4. [cyan]Generate Entity (LLM)[/cyan]")
            console.print("5. [cyan]Back[/cyan]")

            choice = Prompt.ask("Choice", choices=["1", "2", "3", "4", "5"])

            if choice == "1":
                self._add_entity()
            elif choice == "2":
                self._edit_entity()
            elif choice == "3":
                self._remove_entity()
            elif choice == "4":
                self._generate_entity()
            elif choice == "5":
                break

    def _list_entities(self) -> None:
        """Display table of current entities."""
        if not self.scenario["entities"]:
            console.print("[yellow]No entities yet[/yellow]")
            return

        table = Table(title="Entities")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Traits", style="magenta")
        table.add_column("Location", style="blue")

        for entity in self.scenario["entities"]:
            traits_str = ", ".join(entity.get("traits", []))[:30]
            location = entity.get("metadata", {}).get("location", "—")
            table.add_row(entity["id"], entity["name"], traits_str, location)

        console.print(table)

    def _add_entity(self) -> None:
        """Add a new entity."""
        console.clear()
        console.print("[bold cyan]Add New Entity[/bold cyan]\n")

        entity = json.loads(json.dumps(DEFAULT_ENTITY))

        entity["id"] = Prompt.ask("Entity ID (unique)")
        entity["name"] = Prompt.ask("Name")

        # Traits
        console.print("Enter traits (comma-separated):")
        traits_str = input()
        entity["traits"] = [t.strip() for t in traits_str.split(",") if t.strip()]

        # Stats
        if Confirm.ask("Add stats?"):
            while True:
                stat_name = Prompt.ask("Stat name (or 'done')")
                if stat_name.lower() == "done":
                    break
                stat_value = Prompt.ask(f"Value for {stat_name}", default="10")
                try:
                    entity["stats"][stat_name] = int(stat_value)
                except ValueError:
                    console.print("[red]Invalid value, skipped[/red]")

        # Voice sample
        entity["voice_sample"] = Prompt.ask(
            "Voice sample (characteristic quote)", default="[Add voice sample]"
        )

        # Mood
        entity["current_mood"] = Prompt.ask("Current mood", default="Neutral")

        # Metadata
        entity["metadata"]["location"] = Prompt.ask("Starting location ID")
        entity["metadata"]["spatial_descriptor"] = Prompt.ask(
            "Spatial descriptor (position in location)"
        )

        self.scenario["entities"].append(entity)
        console.print("[green]✓ Entity added[/green]")

    def _edit_entity(self) -> None:
        """Edit an existing entity."""
        if not self.scenario["entities"]:
            console.print("[yellow]No entities to edit[/yellow]")
            return

        entity_ids = [e["id"] for e in self.scenario["entities"]]
        entity_id = Prompt.ask("Entity ID to edit", choices=entity_ids)

        entity = next(e for e in self.scenario["entities"] if e["id"] == entity_id)

        console.print("\nEdit fields (leave blank to skip):")

        # Quick edit fields
        if new_name := Prompt.ask("Name", default=entity["name"]):
            entity["name"] = new_name

        if new_mood := Prompt.ask("Mood", default=entity["current_mood"]):
            entity["current_mood"] = new_mood

        if new_descriptor := Prompt.ask(
            "Spatial descriptor", default=entity["metadata"]["spatial_descriptor"]
        ):
            entity["metadata"]["spatial_descriptor"] = new_descriptor

        console.print("[green]✓ Entity updated[/green]")

    def _remove_entity(self) -> None:
        """Remove an entity."""
        if not self.scenario["entities"]:
            console.print("[yellow]No entities to remove[/yellow]")
            return

        entity_ids = [e["id"] for e in self.scenario["entities"]]
        entity_id = Prompt.ask("Entity ID to remove", choices=entity_ids)

        if Confirm.ask(f"Remove {entity_id}?", default=False):
            self.scenario["entities"] = [
                e for e in self.scenario["entities"] if e["id"] != entity_id
            ]
            console.print("[green]✓ Entity removed[/green]")

    def _request_llm_json(
        self, system_prompt: str, user_prompt: str
    ) -> Optional[Dict[str, Any]]:
        """Invoke the LLM and parse a JSON object response."""
        from omnia.llm_runtime import invoke_llm

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response_text = invoke_llm(messages)
        logger.debug("Scenario builder raw LLM response: %s", response_text)

        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            console.print("[red]✗ LLM response was not valid JSON. Try again.[/red]")
            logger.error("Scenario builder invalid JSON response: %s", response_text)
            return None

    def _get_all_location_ids(self) -> List[str]:
        world = self.scenario["spatial_graph"]["world"]
        return [loc["id"] for loc in self._get_all_locations_recursive(world)]

    def _select_location_from_all(self) -> Optional[Dict[str, Any]]:
        world = self.scenario["spatial_graph"]["world"]
        all_locations = self._get_all_locations_recursive(world)

        if not all_locations:
            console.print("[red]No locations exist[/red]")
            return None

        location_choices = [f"{loc['name']} ({loc['id']})" for loc in all_locations]
        location_choice = Prompt.ask("Location", choices=location_choices)
        return next(
            loc
            for loc in all_locations
            if f"{loc['name']} ({loc['id']})" == location_choice
        )

    def _generate_entity(self) -> None:
        """Generate a new entity using the LLM."""
        console.clear()
        console.print("[bold cyan]Generate Entity (LLM)[/bold cyan]\n")

        seed = Prompt.ask("Describe the entity to generate")
        meta = self.scenario["scenario"]
        location_ids = self._get_all_location_ids()

        system_prompt = """
You are helping build a game scenario.
Return ONLY a single-line JSON object with keys:
id, name, traits, stats, voice_sample, current_mood, metadata.
- id: short snake_case identifier
- traits: array of 3-6 short traits
- stats: object with integer values (1-20)
- metadata: object with keys "location" and "spatial_descriptor"
No commentary. ASCII only.
""".strip()

        user_prompt = f"""
Scenario title: {meta.get("title")}
Scenario description: {meta.get("description")}
Available location IDs: {", ".join(location_ids) if location_ids else "None"}
Entity request: {seed}
""".strip()

        payload = self._request_llm_json(system_prompt, user_prompt)
        if not payload:
            return

        entity = json.loads(json.dumps(DEFAULT_ENTITY))
        entity["id"] = str(payload.get("id", "")).strip()
        entity["name"] = str(payload.get("name", "")).strip()

        traits = payload.get("traits", [])
        if isinstance(traits, str):
            traits = [t.strip() for t in traits.split(",") if t.strip()]
        if isinstance(traits, list):
            entity["traits"] = [str(t).strip() for t in traits if str(t).strip()]

        stats = payload.get("stats", {})
        if isinstance(stats, dict):
            for key, value in stats.items():
                key = str(key).strip()
                if not key:
                    continue
                try:
                    entity["stats"][key] = int(value)
                except (TypeError, ValueError):
                    continue

        voice_sample = payload.get("voice_sample", "")
        if isinstance(voice_sample, str) and voice_sample.strip():
            entity["voice_sample"] = voice_sample.strip()

        current_mood = payload.get("current_mood", "")
        if isinstance(current_mood, str) and current_mood.strip():
            entity["current_mood"] = current_mood.strip()

        metadata = payload.get("metadata", {})
        if isinstance(metadata, dict):
            location = metadata.get("location", "")
            spatial_descriptor = metadata.get("spatial_descriptor", "")
            if isinstance(location, str):
                entity["metadata"]["location"] = location.strip()
            if isinstance(spatial_descriptor, str):
                entity["metadata"]["spatial_descriptor"] = spatial_descriptor.strip()

        existing_ids = {e["id"] for e in self.scenario["entities"]}
        while not entity["id"] or entity["id"] in existing_ids:
            if entity["id"] in existing_ids:
                console.print(
                    f"[red]✗ Entity ID '{entity['id']}' already exists[/red]"
                )
            entity["id"] = Prompt.ask("Entity ID (unique)", default=entity["id"])

        if not entity["name"]:
            entity["name"] = Prompt.ask("Name")

        if location_ids and entity["metadata"]["location"] not in location_ids:
            console.print(
                "[yellow]LLM returned an unknown location. Please choose.[/yellow]"
            )
            entity["metadata"]["location"] = Prompt.ask(
                "Entity location", choices=location_ids
            )

        console.print("\nGenerated entity:")
        syntax = Syntax(json.dumps(entity, indent=2), "json", theme="monokai")
        console.print(syntax)

        if Confirm.ask("Add this entity?", default=True):
            self.scenario["entities"].append(entity)
            console.print("[green]✓ Entity added[/green]")
        else:
            console.print("[yellow]Entity discarded[/yellow]")

    # ═══════════════════════════════════════════════════════════════════════════
    # SPATIAL GRAPH
    # ═══════════════════════════════════════════════════════════════════════════

    def _manage_spatial_graph(self) -> None:
        """Manage spatial graph (locations, POIs, connections)."""
        while True:
            console.clear()
            console.print("[bold cyan]Spatial Graph[/bold cyan]\n")

            self._show_spatial_tree()

            console.print("\n1. [cyan]Manage Regions[/cyan]")
            console.print("2. [cyan]Add Location[/cyan]")
            console.print(
                "3. [cyan]Add Nested Location[/cyan] (under existing location)"
            )
            console.print("4. [cyan]Add POI to Location[/cyan]")
            console.print("5. [cyan]Add Connection[/cyan]")
            console.print("6. [cyan]Generate Location (LLM)[/cyan]")
            console.print("7. [cyan]Generate POI (LLM)[/cyan]")
            console.print("8. [cyan]Back[/cyan]")

            choice = Prompt.ask(
                "Choice", choices=["1", "2", "3", "4", "5", "6", "7", "8"]
            )

            if choice == "1":
                self._manage_regions()
            elif choice == "2":
                self._add_location()
            elif choice == "3":
                self._add_nested_location()
            elif choice == "4":
                self._add_poi()
            elif choice == "5":
                self._add_connection()
            elif choice == "6":
                self._generate_location()
            elif choice == "7":
                self._generate_poi()
            elif choice == "8":
                break

    def _show_spatial_tree(self) -> None:
        """Display spatial graph as tree."""
        world = self.scenario["spatial_graph"]["world"]
        tree = Tree(f"🌍 {world['name']}")

        regions = world.get("regions", [])
        for region in regions:
            region_node = tree.add(f"📍 {region['name']} ({region['id']})")
            locations = region.get("locations", [])
            for location in locations:
                loc_node = region_node.add(f"📍 {location['name']} ({location['id']})")
                pois = location.get("pois", [])
                for poi in pois:
                    conn_count = len(poi.get("connections", []))
                    loc_node.add(
                        f"📌 {poi['name']} ({poi['id']}) [{conn_count} connections]"
                    )

        console.print(tree)

    def _manage_regions(self) -> None:
        """Manage regions in the spatial graph."""
        while True:
            console.clear()
            console.print("[bold cyan]Manage Regions[/bold cyan]\n")

            self._list_regions()

            console.print("\n1. [cyan]Add Region[/cyan]")
            console.print("2. [cyan]Edit Region[/cyan]")
            console.print("3. [cyan]Remove Region[/cyan]")
            console.print("4. [cyan]Back[/cyan]")

            choice = Prompt.ask("Choice", choices=["1", "2", "3", "4"])

            if choice == "1":
                self._add_region()
            elif choice == "2":
                self._edit_region()
            elif choice == "3":
                self._remove_region()
            elif choice == "4":
                break

    def _list_regions(self) -> None:
        """Display table of current regions."""
        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])

        if not regions:
            console.print("[yellow]No regions yet[/yellow]")
            return

        table = Table(title="Regions")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Locations", style="magenta")

        for region in regions:
            locations_count = len(region.get("locations", []))
            table.add_row(region.get("id", ""), region.get("name", ""), str(locations_count))

        console.print(table)

    def _select_region(self) -> Optional[Dict[str, Any]]:
        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])

        if not regions:
            console.print("[red]No regions exist[/red]")
            return None

        region_choices = [f"{r['name']} ({r['id']})" for r in regions]
        region_choice = Prompt.ask("Region", choices=region_choices)
        return next(
            r for r in regions if f"{r['name']} ({r['id']})" == region_choice
        )

    def _add_region(self) -> None:
        """Add a new region to the spatial graph."""
        console.clear()
        console.print("[bold cyan]Add Region[/bold cyan]\n")

        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])
        existing_ids = {r.get("id") for r in regions}
        existing_names = {r.get("name") for r in regions}

        region_id = Prompt.ask("Region ID")
        while not region_id or region_id in existing_ids:
            if region_id in existing_ids:
                console.print(f"[red]✗ Region ID '{region_id}' already exists[/red]")
            region_id = Prompt.ask("Region ID")

        region_name = Prompt.ask("Region name")
        while not region_name or region_name in existing_names:
            if region_name in existing_names:
                console.print(
                    f"[red]✗ Region name '{region_name}' already exists[/red]"
                )
            region_name = Prompt.ask("Region name")

        region_description = Prompt.ask("Region description", default="A region")

        region = {
            "id": region_id,
            "name": region_name,
            "description": region_description,
            "locations": [],
        }
        regions.append(region)
        world["regions"] = regions

        console.print("[green]✓ Region added[/green]")

    def _edit_region(self) -> None:
        """Edit an existing region."""
        region = self._select_region()
        if not region:
            return

        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])
        existing_ids = {r.get("id") for r in regions if r is not region}
        existing_names = {r.get("name") for r in regions if r is not region}

        new_id = Prompt.ask("Region ID", default=region.get("id", ""))
        while not new_id or new_id in existing_ids:
            if new_id in existing_ids:
                console.print(f"[red]✗ Region ID '{new_id}' already exists[/red]")
            new_id = Prompt.ask("Region ID", default=region.get("id", ""))

        new_name = Prompt.ask("Region name", default=region.get("name", ""))
        while not new_name or new_name in existing_names:
            if new_name in existing_names:
                console.print(f"[red]✗ Region name '{new_name}' already exists[/red]")
            new_name = Prompt.ask("Region name", default=region.get("name", ""))

        new_description = Prompt.ask(
            "Region description", default=region.get("description", "")
        )

        region["id"] = new_id
        region["name"] = new_name
        region["description"] = new_description

        console.print("[green]✓ Region updated[/green]")

    def _remove_region(self) -> None:
        """Remove a region from the spatial graph."""
        region = self._select_region()
        if not region:
            return

        region_name = region.get("name", "")
        region_id = region.get("id", "")
        if not Confirm.ask(
            f"Remove region {region_name} ({region_id}) and all nested locations?",
            default=False,
        ):
            console.print("[yellow]Remove cancelled[/yellow]")
            return

        world = self.scenario["spatial_graph"]["world"]
        world["regions"] = [r for r in world.get("regions", []) if r is not region]
        console.print("[green]✓ Region removed[/green]")

    def _add_location(self) -> None:
        """Add a new location to the spatial graph."""
        console.clear()
        console.print("[bold cyan]Add New Location[/bold cyan]\n")

        # Get or create region
        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])

        if not regions:
            console.print("[yellow]No regions yet. Creating default region...[/yellow]")
            region = {
                "id": "region_1",
                "name": "Main Region",
                "description": "A region",
                "locations": [],
            }
            world["regions"] = [region]
        else:
            region_names = [r["name"] for r in regions]
            region_name = Prompt.ask("Region", choices=region_names)
            region = next(r for r in regions if r["name"] == region_name)

        location = json.loads(json.dumps(DEFAULT_LOCATION))
        location["id"] = Prompt.ask("Location ID")
        location["name"] = Prompt.ask("Location name")
        location["description"] = Prompt.ask("Location description")

        region.setdefault("locations", []).append(location)
        console.print("[green]✓ Location added[/green]")

    def _generate_location(self) -> None:
        """Generate a new location using the LLM."""
        console.clear()
        console.print("[bold cyan]Generate Location (LLM)[/bold cyan]\n")

        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])

        if not regions:
            console.print("[yellow]No regions yet. Creating default region...[/yellow]")
            region = {
                "id": "region_1",
                "name": "Main Region",
                "description": "A region",
                "locations": [],
            }
            world["regions"] = [region]
        else:
            region_names = [r["name"] for r in regions]
            region_name = Prompt.ask("Region", choices=region_names)
            region = next(r for r in regions if r["name"] == region_name)

        seed = Prompt.ask("Describe the location to generate")
        meta = self.scenario["scenario"]
        existing_location_ids = self._get_all_location_ids()

        system_prompt = """
You are helping build a game scenario.
Return ONLY a single-line JSON object with keys:
id, name, description, pois.
- id: short snake_case identifier
- description: 1-3 sentences
- pois: array of objects with keys id, name, description
No commentary. ASCII only.
""".strip()

        user_prompt = f"""
Scenario title: {meta.get("title")}
Scenario description: {meta.get("description")}
Existing location IDs: {", ".join(existing_location_ids) if existing_location_ids else "None"}
Location request: {seed}
""".strip()

        payload = self._request_llm_json(system_prompt, user_prompt)
        if not payload:
            return

        location = json.loads(json.dumps(DEFAULT_LOCATION))
        location["id"] = str(payload.get("id", "")).strip()
        location["name"] = str(payload.get("name", "")).strip()
        location["description"] = str(payload.get("description", "")).strip()

        while not location["id"] or location["id"] in existing_location_ids:
            if location["id"] in existing_location_ids:
                console.print(
                    f"[red]✗ Location ID '{location['id']}' already exists[/red]"
                )
            location["id"] = Prompt.ask("Location ID", default=location["id"])

        if not location["name"]:
            location["name"] = Prompt.ask("Location name")

        if not location["description"]:
            location["description"] = Prompt.ask("Location description")

        pois_payload = payload.get("pois", [])
        if isinstance(pois_payload, list):
            seen_poi_ids = set()
            for poi_payload in pois_payload:
                if not isinstance(poi_payload, dict):
                    continue
                poi = json.loads(json.dumps(DEFAULT_POI))
                poi["id"] = str(poi_payload.get("id", "")).strip()
                poi["name"] = str(poi_payload.get("name", "")).strip()
                poi["description"] = str(poi_payload.get("description", "")).strip()
                if not poi["id"] or not poi["name"] or poi["id"] in seen_poi_ids:
                    continue
                seen_poi_ids.add(poi["id"])
                location["pois"].append(poi)

        console.print("\nGenerated location:")
        syntax = Syntax(json.dumps(location, indent=2), "json", theme="monokai")
        console.print(syntax)

        if Confirm.ask("Add this location?", default=True):
            region.setdefault("locations", []).append(location)
            console.print("[green]✓ Location added[/green]")
        else:
            console.print("[yellow]Location discarded[/yellow]")

    def _add_nested_location(self) -> None:
        """Add a nested location under an existing location."""
        console.clear()
        console.print("[bold cyan]Add Nested Location[/bold cyan]\n")

        # Get all locations recursively
        all_locations = self._get_all_locations_recursive(
            self.scenario["spatial_graph"]["world"]
        )

        if not all_locations:
            console.print("[red]No locations exist to nest under[/red]")
            return

        # Show available parent locations
        location_choices = [f"{loc['name']} ({loc['id']})" for loc in all_locations]
        console.print("Select parent location:")
        parent_name = Prompt.ask("Parent location", choices=location_choices)

        # Find the selected parent location (need to search recursively)
        parent_location = next(
            (l for l in all_locations if f"{l['name']} ({l['id']})" == parent_name),
            None,
        )

        if not parent_location:
            console.print("[red]Parent location not found[/red]")
            return

        # Create nested location
        location = json.loads(json.dumps(DEFAULT_LOCATION))
        location["id"] = Prompt.ask("Location ID")
        location["name"] = Prompt.ask("Location name")
        location["description"] = Prompt.ask("Location description")

        # Add to parent's locations
        parent_location.setdefault("locations", []).append(location)
        console.print(
            f"[green]✓ Nested location added under {parent_location['name']}[/green]"
        )

    def _get_all_locations_recursive(
        self, node: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get all locations recursively from spatial graph."""
        locations = []

        # Get locations from regions
        for region in node.get("regions", []):
            for location in region.get("locations", []):
                locations.append(location)
                # Recursively get nested locations
                locations.extend(self._get_nested_locations(location))

        return locations

    def _get_nested_locations(self, location: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get all nested locations recursively."""
        nested = []
        for nested_loc in location.get("locations", []):
            nested.append(nested_loc)
            # Recursively get deeper nested locations
            nested.extend(self._get_nested_locations(nested_loc))
        return nested

    def _add_poi(self) -> None:
        """Add a point of interest to a location."""
        console.clear()
        console.print("[bold cyan]Add POI[/bold cyan]\n")

        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])

        if not regions:
            console.print("[red]No regions exist[/red]")
            return

        # Select region
        region_names = [r["name"] for r in regions]
        region_name = Prompt.ask("Region", choices=region_names)
        region = next(r for r in regions if r["name"] == region_name)

        # Select location
        locations = region.get("locations", [])
        if not locations:
            console.print("[red]No locations in this region[/red]")
            return

        location_names = [l["name"] for l in locations]
        location_name = Prompt.ask("Location", choices=location_names)
        location = next(l for l in locations if l["name"] == location_name)

        # Add POI
        poi = json.loads(json.dumps(DEFAULT_POI))
        poi["id"] = Prompt.ask("POI ID")
        poi["name"] = Prompt.ask("POI name")
        poi["description"] = Prompt.ask("POI description")

        location.setdefault("pois", []).append(poi)
        console.print("[green]✓ POI added[/green]")

    def _generate_poi(self) -> None:
        """Generate a point of interest using the LLM."""
        console.clear()
        console.print("[bold cyan]Generate POI (LLM)[/bold cyan]\n")

        location = self._select_location_from_all()
        if not location:
            return

        seed = Prompt.ask("Describe the POI to generate")
        meta = self.scenario["scenario"]

        system_prompt = """
You are helping build a game scenario.
Return ONLY a single-line JSON object with keys:
id, name, description.
- id: short snake_case identifier
- description: 1-2 sentences
No commentary. ASCII only.
""".strip()

        user_prompt = f"""
Scenario title: {meta.get("title")}
Scenario description: {meta.get("description")}
Location name: {location.get("name")}
Location description: {location.get("description")}
POI request: {seed}
""".strip()

        payload = self._request_llm_json(system_prompt, user_prompt)
        if not payload:
            return

        poi = json.loads(json.dumps(DEFAULT_POI))
        poi["id"] = str(payload.get("id", "")).strip()
        poi["name"] = str(payload.get("name", "")).strip()
        poi["description"] = str(payload.get("description", "")).strip()

        existing_ids = {p["id"] for p in location.get("pois", [])}
        while not poi["id"] or poi["id"] in existing_ids:
            if poi["id"] in existing_ids:
                console.print(f"[red]✗ POI ID '{poi['id']}' already exists[/red]")
            poi["id"] = Prompt.ask("POI ID", default=poi["id"])

        if not poi["name"]:
            poi["name"] = Prompt.ask("POI name")

        if not poi["description"]:
            poi["description"] = Prompt.ask("POI description")

        console.print("\nGenerated POI:")
        syntax = Syntax(json.dumps(poi, indent=2), "json", theme="monokai")
        console.print(syntax)

        if Confirm.ask("Add this POI?", default=True):
            location.setdefault("pois", []).append(poi)
            console.print("[green]✓ POI added[/green]")
        else:
            console.print("[yellow]POI discarded[/yellow]")

    def _add_connection(self) -> None:
        """Add connection between POIs."""
        console.clear()
        console.print("[bold cyan]Add Connection[/bold cyan]\n")

        world = self.scenario["spatial_graph"]["world"]
        all_pois = self._get_all_pois(world)

        if len(all_pois) < 2:
            console.print("[red]Need at least 2 POIs to create connections[/red]")
            return

        poi_choices = [f"{poi['name']} ({poi['id']})" for poi in all_pois]

        console.print("Source POI:")
        source_name = Prompt.ask("From", choices=poi_choices)
        source_poi = next(
            p for p in all_pois if f"{p['name']} ({p['id']})" == source_name
        )

        console.print("\nTarget POI:")
        target_choices = [
            f"{p['name']} ({p['id']})" for p in all_pois if p["id"] != source_poi["id"]
        ]
        target_name = Prompt.ask("To", choices=target_choices)
        target_poi = next(
            p for p in all_pois if f"{p['name']} ({p['id']})" == target_name
        )

        # Connection properties
        connection = json.loads(json.dumps(DEFAULT_CONNECTION))
        connection["target"] = target_poi["id"]
        connection["portal"] = Prompt.ask("Portal name", default="passage")
        connection["portal_state_descriptor"] = Prompt.ask(
            "Portal state", default="open"
        )
        connection["vision_prop"] = int(
            Prompt.ask("Vision propagation (0-10)", default="5")
        )
        connection["sound_prop"] = int(
            Prompt.ask("Sound propagation (0-10)", default="5")
        )
        connection["bidirectional"] = Confirm.ask("Bidirectional?", default=True)

        source_poi.setdefault("connections", []).append(connection)

        # Add reverse connection if bidirectional
        if connection["bidirectional"]:
            reverse_conn = json.loads(json.dumps(DEFAULT_CONNECTION))
            reverse_conn["target"] = source_poi["id"]
            reverse_conn["portal"] = connection["portal"]
            reverse_conn["portal_state_descriptor"] = connection[
                "portal_state_descriptor"
            ]
            reverse_conn["vision_prop"] = connection["vision_prop"]
            reverse_conn["sound_prop"] = connection["sound_prop"]
            reverse_conn["bidirectional"] = True
            target_poi.setdefault("connections", []).append(reverse_conn)

        console.print("[green]✓ Connection added[/green]")

    def _get_all_pois(self, world: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get all POIs from the world."""
        pois = []
        for region in world.get("regions", []):
            for location in region.get("locations", []):
                pois.extend(location.get("pois", []))
        return pois

    # ═══════════════════════════════════════════════════════════════════════════
    # PREVIEW & SAVE
    # ═══════════════════════════════════════════════════════════════════════════

    def _preview_scenario(self) -> None:
        """Show a preview of the scenario."""
        console.clear()

        # Summary panel
        meta = self.scenario["scenario"]
        summary = f"""
[cyan]ID:[/cyan] {meta["id"]}
[cyan]Title:[/cyan] {meta["title"]}
[cyan]Description:[/cyan] {meta["description"][:100]}...
[cyan]World Time:[/cyan] {meta["world_time"]}
[cyan]Player ID:[/cyan] {meta["player_id"]}
"""
        console.print(Panel(summary, title="Scenario Summary"))

        # Entities
        console.print(f"\n[bold]Entities:[/bold] {len(self.scenario['entities'])}")
        for entity in self.scenario["entities"]:
            console.print(f"  • {entity['name']} ({entity['id']})")

        # Spatial structure
        world = self.scenario["spatial_graph"]["world"]
        regions = world.get("regions", [])
        locations_count = sum(len(r.get("locations", [])) for r in regions)
        pois_count = sum(
            len(l.get("pois", [])) for r in regions for l in r.get("locations", [])
        )
        connections_count = sum(
            len(p.get("connections", []))
            for r in regions
            for l in r.get("locations", [])
            for p in l.get("pois", [])
        )

        spatial_info = f"""
[cyan]Regions:[/cyan] {len(regions)}
[cyan]Locations:[/cyan] {locations_count}
[cyan]POIs:[/cyan] {pois_count}
[cyan]Connections:[/cyan] {connections_count}
"""
        console.print(Panel(spatial_info, title="Spatial Graph"))

        # JSON preview
        if Confirm.ask("\nShow JSON preview?"):
            json_str = json.dumps(self.scenario, indent=2)
            syntax = Syntax(json_str, "json", theme="monokai", line_numbers=False)
            console.print(syntax)

        Prompt.ask("\nPress Enter to continue")

    def _save_scenario(self) -> bool:
        """Save scenario to file."""
        # Validate required fields
        if not self.scenario["scenario"]["id"]:
            console.print("[red]✗ Scenario ID is required[/red]")
            return False

        if not self.scenario["scenario"]["title"]:
            console.print("[red]✗ Scenario title is required[/red]")
            return False

        if not self.scenario["entities"]:
            console.print("[yellow]⚠ Warning: No entities in scenario[/yellow]")

        # Get filename
        scenario_id = self.scenario["scenario"]["id"]
        default_filename = f"{scenario_id}.json"

        filename = Prompt.ask("Filename", default=default_filename, console=console)

        # Ensure .json extension
        if not filename.endswith(".json"):
            filename += ".json"

        # Save to scenarios directory
        scenarios_dir = Path(__file__).parent.parent.parent / "scenarios"
        scenarios_dir.mkdir(exist_ok=True)

        filepath = scenarios_dir / filename

        if filepath.exists() and not Confirm.ask(
            f"Overwrite {filename}?", default=False
        ):
            console.print("[yellow]Save cancelled[/yellow]")
            return False

        try:
            with open(filepath, "w") as f:
                json.dump(self.scenario, f, indent=2)
            console.print(f"\n[green]✓ Scenario saved to {filepath}[/green]")
            return True
        except Exception as e:
            console.print(f"[red]✗ Error saving: {e}[/red]")
            return False


def main() -> None:
    """Entry point for scenario builder CLI."""
    try:
        builder = ScenarioBuilder()
        builder.run()
    except KeyboardInterrupt:
        console.print("\n[yellow]✗ Interrupted[/yellow]")
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        raise


if __name__ == "__main__":
    main()
