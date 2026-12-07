#import json
from __future__ import annotations

#Standard built in modules with python
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, ClassVar

# Modules to be installed via pip:
import requests
from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.pretty import Pretty
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.reactive import reactive
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    RichLog,
    Select,
    SelectionList,
    Static,
    Switch,
)

#Advanced goals I might not make it to:
#TODO: Add a build description and commentary section. So the builds have notes one what they're able to do/are doing.
# For examples see the overframe builds and how users have set up their publicly available builds.
#TODO: Save builds feature.
#TODO: Custom icons for each warframe/companion. (Dream goal we are not making it to that.)
#TODO: Add music player.
#TODO: Use a GUI module to make the window re-sizeable.
#TODO: Create logic around modding/arcane restrictions (i.e. warframe mods go to warframes only, warframes must have an orokin reactor
# to have x amount of space, riven mods have a "creation" screen).
#TODO: Damage output logic.
""" 
RULES: 
1. DO NOT ATTEMPT TO WRITE THIS ALONE. Ask for help when learning JSON and implementing it into the code.
2. Make it functional first, make it pretty/more advanced later.
3. Add comments. Always.
4. Always ask someone else to review the code.
5. Take breaks. Don't stare at the computer for hours on end frying your brain.
6. Remember to have fun.
"""

#Right so after some reading of the API I had a bit of trouble with the mod type/
# displaying the mod information by myself.
# So this part I'm doing with guidance on how to read API data and funnel it into
# display-able data. ALSO IT WILL LOOK WEIRD BUT BEAR WITH WE SPEAKING COMPUTER!!

#This splits the raw WFCD stat strings on literal "\n" aka new lines.
SPLIT_LINE_REGEX = re.compile(r"(?:\\n|\n)+")
# This line matches the leading multiplier/value +optional unit +state level
# e.g. Mod has a stat of "+15% Damage", "+5m Loot Radar" it will match damage and loot radar
# to each other
STAT_REGEX = re.compile(
    r"^(x)?([+-]?\d+(?:\.\d+)?)(%|m|s|x|/s)?\s+(.*)$",
    re.IGNORECASE,
)
# Now we're going to color code the tags here and define a tag style list later.
TAG_REGEX = re.compile(r"<([^>]+)>")
# This next one is tricky to explain but bear with, this groups the standalone numeric
#tokens inside descriptive text. SO if a mod has multiple ranks (some of them have 10!)
# all the descriptions can be written together!!
EMBEDDED_NUM_REGEX = re.compile(
    r"(?<!\w)[+-]?x?\d+(?:\.\d+)?(?:%|m|s|x|/s)?",
    re.IGNORECASE,
)

#Now we're matching the damage type to a Rich display style for the detail panel.
#After the TAU Update was announced...OH DEAR GOD THERE'S MORE AND THEY DO COOL STUFF.
# WE ARE NOT ACCOUNTING FOR BIND/MARROW/REND. But for future development out of terminal:
# These combine with the Tau damage type.
# Rich documentation for colors: https://rich.readthedocs.io/en/stable/appendix/colors.html
TAG_STYLES: dict[str, str] = {
    "DT_FIRE_COLOR": "orange1",
    "DT_FREEZE_COLOR": "cyan",
    "DT_ELECTRICITY_COLOR": "bright_magenta",
    "DT_POISON_COLOR": "green",
    "DT_CORROSIVE_COLOR": "chartreuse2",
    "DT_VIRAL_COLOR": "magenta",
    "DT_RADIATION_COLOR": "yellow",
    "DT_MAGNETIC_COLOR": "dodger_blue1",
    "DT_EXPLOSION_COLOR": "red1",
    "DT_GAS_COLOR": "spring_green3",
    "DT_SLASH_COLOR": "indian_red1",
    "DT_IMPACT_COLOR": "steel_blue1",
    "DT_PUNCTURE_COLOR": "khaki1",
    "DT_SENTIENT": "bright_cyan",
    "DT_RADIANT_COLOR": "bright_yellow",
    # FUTURE MODS GO HERE
}

# Unifies data types, saves on conversion/code length. It also makes it
# easier to read.
FormValue = str | int | float | bool
FormRecord = dict[str, FormValue]
API_MOD_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
HEADERS = {"User-Agent":"WFCD-LIBRARY"}

#TODO: Fix up TCSS, and fix window pane information bug.
#Class that creates/holds the TUI in the Terminal.
class WF_Modding_Project_SearchApp(App[None]):
    TITLE = "Modding Terminal"
    SUB_TITLE = "Displaying mod list"
    CSS_PATH = "wf_modding_project_list.tcss"
    #I'm adding a debug here because I need to fix the page update.
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+d", "toggle_debug", "Debug"),
        Binding("ctrl+f", "focus_filter", "Filter"),
        Binding("q", "quit", "Quit"),
    ]

    current_index: reactive[int | None] = reactive(0, init=False)

    # Initializes code WITHIN the class and stays there.
    # Also ranges the list
    def __init__(self, initial_records: list[FormRecord]) -> None:
        if not initial_records:
            raise ValueError("initial_records must contain at least one dictionary.")

        super().__init__()
        self._records: list[FormRecord] = [dict (rec) for rec in initial_records]
        self._filtered_indices:list[int] = list(range(len(self._records)))
        self._selected_indices: set[int] = set()

    # Compose helps to build the TUI in the terminal and how it should look/be formatted.
    # This uses Textual's built in TUI formatting.
    # TCSS Documentation: https://textual.textualize.io/css_types/
    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id= "filter-bar"):
            yield Input(
                placeholder= "Type what you would like to find today Operator!",
                id= "filter-input"
            )
            # NOW WE FILTER THE MODS....but by weapon type :)
            # This draws a drop down menu that adds type filters to the terminal
            yield Select(
                self._fields_options("type", "All Types"),
                value="ALL",
                allow_blank=False,
                id="type-filter",
                classes="filter-select",
            )

        with Horizontal(id = "workspace"):
            #BEHOLD A TUPLE THAT GETS EVERYTHING OUT
            items = [
                    (self._record_label(1,rec), i, False)
                    for i, rec in enumerate(self._records)
                    ]
            # This should create the selected mods window
            with Vertical(id = "list-pane"):
                option_list = SelectionList(*items, id = "record-list")
                option_list.border_title = f"Mods({len(self._records)}) - 0 selected"
                yield option_list
            
            # This creates the mod details window:
            with Vertical(id="detail-pane"):
                selected_view = VerticalScroll(id="selected-view")
                selected_view.border_title = "Selected Mods"
                with selected_view:
                    yield Static(id= "selected-content")

                detail_view = VerticalScroll(id="detail-pane")
                detail_view.border_title = "Details"
                with detail_view:
                    yield Static(id="raw-preview")

        # Here's the debug window!! This will hopefully help find the updating problem.        
        # Scrollable debug message bar at the bottom (right above Footer).
        # Call `self.debug("...")` anywhere in the app to print messages here.
        debug_log = RichLog(markup=True, highlight=True, id="debug-log")
        debug_log.border_title = "Debug"
        debug_log.display = False
        yield debug_log

        yield Footer()

    # make list, use list, love the list, in list we trust
    def records(self) -> list[FormRecord]:
        return[dict(rec)for rec in self._records]
    # Indexes and lists out the items.
    def _record_label(self, index: int, record: FormRecord) -> str:
        # Use the name field of the dictionary IF it exists otherwise use index
        name = str(record.get("name") or f"Record {index +1}")
        #Shows the mod type as a secondary column to it's name.
        mod_type = str(record.get("type") or "")
        #Pad out the columns
        col_width = 32
        #If screen isn't wide enough to display name, do not try to, use ...
        if len(name) > col_width -1:
            name - name [: col_width - 2] + "…"

        label = Text()
        #Creates name column width and styled with dim
        label.append(f"{name:<{col_width}}")
        label.append(mod_type, style="dim")
        return label

    # formatting the list and adding color values to certain aspects
    def _format_value(self, value:FormValue) -> str:
        if isinstance(value, bool):
            return "[bold green]True[/]" if value else "[bold red] False[/]"
        if isinstance(value,(int,float)):
            return f"[cyan]{value}[/]"
        return str (value)
    
    def on_mount(self) -> None:
        selection_list = self.query_one("#record-list", SelectionList)
        selection_list.highlighted = 0
        selection_list.focus()
        self._update_selected_view()
        self._render_details(self._filtered_indices[0] if self._filtered_indices else None)
        self.debug(f"Loaded {len(self._records)} records.")

    # Much like the painters of old we're copying the greats here.
    # This function is goint to take the tuple and grab a field and use it for our filter.
    def _fields_options(self, field: str, all_label: str) -> list[tuple[str,str]]:
        # This fields and collects the records of the mods and then sorts them
        # alphabetically to make it nice and neat.
        unique_values: set[str] = set()
        for rec in self._records:
            raw = rec.get(field)
            if raw is None:
                continue
            text = str(raw).strip()
            if text:
                unique_values.add(text)

        values = sorted(unique_values)

        options: list[tuple[str,str]] = [(all_label,"ALL")]
        for value in values:
            options.append((value,value))
        return options

    def debug(self, message: object) -> None:
        #For I am dumb purposes behold the debugger.
        log = self.query_one("#debug-log", RichLog)
        ts = datetime.now().strftime("%H:%M:%S")
        if isinstance(message, str):
            log.write(f"[dim]{ts}[/] {message}")
        else:
            log.write(f"[dim]{ts}[/] {message!r}")    

    # Here we toggle the debugger
    def action_toggle_debug(self) -> None:
        """Show or hide the bottom debug bar (bound to ``Ctrl+D``)."""
        log = self.query_one("#debug-log", RichLog)
        log.display = not log.display

    #Filter event tracker.
    async def watch_current_index(self, index: int | None) -> None:

        fields = self.query_one("#fields", VerticalScroll)
        await fields.remove_children()

        if index is None:
            await fields.mount(
                Label("No items match the current filter.", id="empty-state")
            )
        else:
            await fields.mount()

    #Selection function that triggers a selection event
    @property
    def selected_records(self) -> list[FormRecord]:
        return[self._records[i] for i in sorted (self._selected_indices)]

    #This lil guy displays the details of the selected item in a render event.
    def _render_details (self, record_idx: int | None) ->None:
        detail_view = self.query_one("#detail-pane", Vertical)
        raw_preview = self.query_one("#raw-preview", Static)

        if record_idx is None:
            detail_view.border_title = "Details"
            raw_preview.update("[italic dim]No items match the current filter.[/]")
            return
 
        record = self._records[record_idx]
        name = record.get("name") or f"Record {record_idx+1}"
        detail_view.border_title= f"Mod - {name}"
        general_info = self.show_general_info(record)
        parsed_stats = parse_level_stats(record.get("levelStats"))
        breakdown_table = self.build_mods_breakdown_table(
            [(record, parsed_stats)], show_mod_column=False
        )

        raw_preview.update(
            Group(
                general_info,
                "",
                Rule("Stat Breakdown", style="dim"),
                breakdown_table,
            )
        )
        detail_view.scroll_home(animate=False)

    def _update_selected_view(self) ->None:
        #Refreshes to show selected mods.
        selected_view = self.query_one("#selected-view", VerticalScroll)
        selected_mods = self.selected_records

        if not selected_mods:
            selected_view.display =False
            return

        selected_view.border_title = f"Selected Mods({len(selected_mods)})"
        self.query_one("#selected-content", Static).update(
            self.build_selected_mods_view(selected_mods)
        )
        selected_view.display = True
    # No time to teach this logic but this parses the mods to display them.
    def build_selected_mods_view(
            self, selected_mods: list[FormRecord]
    ) -> RenderableType:
        #We're going to use Rich to build a summarizeable list of checked mods
        if not selected_mods:
            return Text.assemble(("Selected Mods: ", "bold"), ("None", "dim"))
        parsed_mods = [(mod, parse_level_stats(mod.get("levelStats"))) for mod in selected_mods
        ]
        selected_names = [str(mod.get("name") or "Unnamed") for mod, _ in parsed_mods]
        selected_line = Text.assemble(
            ("Selected Mods: ", "bold"),
            (",".join(selected_names), "cyan"),
        )
        stat_counts: dict[str, int] = {}
        for _, parsed in parsed_mods:
            for stat_name in parsed["stat_names"]:
                stat_counts[stat_name] = stat_counts.get(stat_name, 0) + 1

        if stat_counts:
            formatted_stats = [
                f"{stat} (x{count})" if count > 1 else stat
                for stat, count in stat_counts.items()
            ]
            stats_line = Text.assemble(
                ("Affected Stats: ", "bold"),
                (", ".join(formatted_stats), "green"),
            )
        else:
            stats_line = Text.assemble(
                ("Affected Stats: ", "bold"),
                ("None", "dim"),
            )

        table = self.build_mods_breakdown_table(parsed_mods, show_mod_column=True)

        return Group(
            selected_line,
            stats_line,
            "",
            Rule("Selected Mods Breakdown", style="dim"),
            table,
        )

    #This fucntion builds a breakdown table for each mod displayed.
    def build_mods_breakdown_table(
        self,
        parsed_mods: list[tuple[FormRecord, dict[str, Any]]],
        *,
        show_mod_column: bool = True,
    )-> Table:
        table = Table(
            show_header=True,
            header_style="bold",
            box=None,
            pad_edge=False,
            expand=True,
        )
        if show_mod_column:
            table.add_column("Mod", style="bold cyan", no_wrap=True)
        table.add_column("Ranks", style="dim", no_wrap=True)
        table.add_column("Stat", no_wrap=False)
        table.add_column("Stat Change by Rank", ratio=2)

        # Dynamic stats per mod
        for mod_idx, (mod, parsed) in enumerate(parsed_mods):
            mod_name = str(mod.get("name") or "Unnamed")
            has_ranks = bool(parsed["by_rank"])
            max_rank: int = parsed["max_rank"]
            ranks_label = (
                f"R0–R{max_rank}"
                if has_ranks and max_rank > 0
                else ("R0" if has_ranks else "—")
            )

            by_stat: dict[str, dict[str, Any]] = parsed["by_stat"]
            effects: list[dict[str, Any]] = parsed["effects"]

            mod_rows: list[tuple[Text, Text]] = []

            # 1. Numeric stats affected by this mod across each of its ranks.
            for stat_label, meta in by_stat.items():
                stat_cell = Text(stat_label, style=_style_my_tags(meta["tags"]))
                if meta["lower_is_better"]:
                    stat_cell.append(" ↓", style="dim")

                changes_cell = Text()
                # Output rank-by-rank, comma-separated
                for rank in range(max_rank + 1):
                    if rank > 0:
                        changes_cell.append(", ", style="dim")
                    changes_cell.append(f"R{rank}: ", style="dim")
                    val = meta["values"].get(rank)
                    if val is None:
                        changes_cell.append("—", style="dim")
                    else:
                        formatted = _format_status_values(val, meta["unit"])
                        val_style = (
                            "yellow" if val < 0 and not meta["lower_is_better"] else ""
                        )
                        changes_cell.append(formatted, style=val_style)

                mod_rows.append((stat_cell, changes_cell))

            # 2. Descriptive or multi-scaling effects (e.g., augment mods).
            for effect in effects:
                effect_style = _style_my_tags(effect["tags"])
                stat_cell = Text(
                    effect["condition"] or "Effect",
                    style=effect_style or "italic",
                )
                rank_values: dict[int, list[str]] = effect["rank_values"]
                changes_cell = Text()
                if rank_values:
                    for pos, (rank, tokens) in enumerate(rank_values.items()):
                        if pos > 0:
                            changes_cell.append(", ", style="dim")
                        changes_cell.append(f"R{rank}: ", style="dim")
                        changes_cell.append(" / ".join(tokens), style=effect_style)
                else:
                    latest_rank = max(effect["by_rank"])
                    changes_cell.append(
                        effect["by_rank"][latest_rank], style=effect_style
                    )
                mod_rows.append((stat_cell, changes_cell))

            # 3. Fallback row if the mod has no parsed stats or effects.
            if not mod_rows:
                mod_rows.append(
                    (Text("—", style="dim"), Text("No rank stats", style="dim"))
                )

            is_last_mod = mod_idx == len(parsed_mods) - 1
            for row_idx, (stat_cell, changes_cell) in enumerate(mod_rows):
                row_values: list[str | Text] = []
                if show_mod_column:
                    row_values.append(mod_name if row_idx == 0 else "")
                row_values.extend(
                    [
                        ranks_label if row_idx == 0 else "",
                        stat_cell,
                        changes_cell,
                    ]
                )
                table.add_row(
                    *row_values,
                    end_section=(not is_last_mod and row_idx == len(mod_rows) - 1),
                )

        return table

    def build_stats_view(self, parsed_stats: dict[str, Any]) -> RenderableType:
        # This function is going to build a viewable stat for the terminal.
        by_stat: dict[str, dict[str,Any]] = parsed_stats["by stat"]
        effects: list[dict[str, Any]] = parsed_stats["effects"]
        max_rank: int = parsed_stats["max_rank"]

        if not by_stat and not effects:
            return Text("No rank stats available.", style="dim")

        sections: list[RenderableType] = []

        # 1. Numeric stats table: ranks as rows so 10-rank mods stay narrow and readable.
        if by_stat:
            sections.append(Rule("Stats by Rank", style="dim"))
            table = Table(
                show_header=True, header_style="bold", box=None, pad_edge=False
            )
            table.add_column("Rank", style="bold dim", justify="right")

            stat_items = list(by_stat.items())
            # Dynamic stat columns
            for stat_label, meta in stat_items:
                header = Text(stat_label, style=_style_my_tags(meta["tags"]))
                if meta["lower_is_better"]:
                    header.append(" ↓", style="dim")
                table.add_column(header, justify="left")

            # Dynamic rows per rank
            for rank in range(max_rank + 1):
                row_cells: list[str] = [f"R{rank}"]
                for _, meta in stat_items:
                    val = meta["values"].get(rank)
                    row_cells.append(
                        _format_status_values(val, meta["unit"])
                        if val is not None
                        else "—"
                    )
                table.add_row(*row_cells)

            # Return a list of Rich types using unpacking
            sections.append(table)

        # 2. Descriptive / augment / multi-scaling effects grouped across ranks.
        if effects:
            if sections:
                sections.append("")
            sections.append(Rule("Effects", style="dim"))

            # Dynamic effects list
            for idx, effect in enumerate(effects):
                if idx > 0:
                    sections.append("")

                style = _style_my_tags(effect["tags"])
                # Display the highest-rank phrasing as the headline description.
                latest_rank = max(effect["by_rank"])
                desc_text = Text()
                if effect["condition"]:
                    desc_text.append(f"{effect['condition']}: ", style="bold")
                desc_text.append(effect["by_rank"][latest_rank], style=style)
                if effect["lower_is_better"]:
                    desc_text.append(" (lower is better)", style="dim")
                sections.append(desc_text)

                # If embedded values change across ranks, show a compact rank table.
                rank_values: dict[int, list[str]] = effect["rank_values"]
                if rank_values:
                    ef_table = Table(
                        show_header=True,
                        header_style="bold dim",
                        box=None,
                        pad_edge=False,
                    )
                    ef_table.add_column("Rank", style="bold dim", justify="right")
                    ef_table.add_column("Scaling")
                    for rank, tokens in rank_values.items():
                        ef_table.add_row(f"R{rank}", ", ".join(tokens))
                    sections.append(ef_table)

        return Group(*sections)

    #Now we add the display formatting:
    def show_general_info(self, warframe_mod: dict[str, Any]) -> Table:
        #Note that it compacts the rows in the padding and separates the label and
        #columns with outer ages and use a table.
        grid = Table.grid(padding=(0,1))
        grid.add_column(style="bold dim")
        grid.add_column()

        fields = [
            ("Name", warframe_mod.get("name")),
            ("Rarity", warframe_mod.get("rarity")),
            ("Type", warframe_mod.get("type")),
            ("Polarity", warframe_mod.get("polarity")),
            ("Description", warframe_mod.get("description")),
            ("Compatiblity Type", warframe_mod.get("compatName")),
        ]
        for label, value in fields:
            if value is not None:
                grid.add_row(f"{label}:", str(value))
        return grid

    #THE PROBLEM CHILD.
    #Getting this filter function to work and learning how to was HARD.
    # Not that the filter MUST be set to the searchable ranges(need to figure out a function to
    #add more searchable categories).
    #Query bug was here, fixed logic so function only references self.
    def _apply_filter(self) -> None:
        # 1. Normalize the search text for case-insensitive substring matching.
        #Aka code plays the matching game.
        filter_text = self.query_one("#filter-input", Input).value.strip().lower()
        # 2. Collect real indexes from `self._records` whose values match
        #    (or keep every index when the filter box is empty).
        #Uses the tuple to do that.
        #Code fix: Filter crash in _filtered indices, created a connection to Select
        #widget and case sensitivty detection logic.
        selected_type = self.query_one("#type-filter", Select).value
        self._filtered_indices = [
            i
            for i, rec in enumerate(self._records)
            #Added parenthesis to make sure the filter fires off and only takes care of items in parenthesis.
            if (not filter_text or filter_text in str(rec.get("name") or "").lower())
            and (
                selected_type == "ALL"
                or str(rec.get("type") or "").strip() == selected_type
            )
        ]

        # 3. Query `#record-list` and replace its displayed rows in place.
        # Will then get the items record list pulls up.
        #Changed _filtered_indices to _selected_indices to stop mass selection bug.
        selection_list = self.query_one("#record-list", SelectionList)
        selection_list.clear_options()
        selection_list.add_options(
            [
                (
                    self._record_label(i, self._records[i]),
                    i,
                    i in self._selected_indices,
                )
                for i in self._filtered_indices
            ]
        )
        self.debug(f"Filtered to {len(self._filtered_indices)} records.")

        # 4. Update the border title to show "Items (shown/total)" while
        #   filtered, or "Items (total)" when the search box is cleared.
        total = len(self._records)
        shown = len(self._filtered_indices)
        selected_count = len(self._selected_indices)
        count_text = f"{shown}/{total}" if filter_text else f"{total}"
        selection_list.border_title = (
            f"Items ({count_text})-{selected_count}selected"
        )
        # 5. Reset the highlight to the first visible match (when any exist).
        # Added [0] so line only references the first item. (bug)
        if self._filtered_indices:
            selection_list.highlighted = 0
            self._render_details(self._filtered_indices[0])
        else:
            self._render_details(None)

    @on(SelectionList.SelectionToggled, "#record-list")
    def handle_selection_toggle(
        self, event: SelectionList.SelectionToggled[int]
    )-> None:
        record_idx = event.selection.value

        is_selected = record_idx in event.selection_list.selected
        if is_selected:
            self._selected_indices.add(record_idx)
        else:
            self._selected_indices.discard(record_idx)

        total = len(self._records)
        shown = len(self._filtered_indices)
        selection_count = len(self._selected_indices)
        filter_text = self.query_one("#filter-input", Input).value.strip()
        count_text = f"{shown}/{total}" if filter_text else f"Mods ({total})"
        event.selection_list.border_title = (
            f"Mod(s) Available ({count_text}) - {selection_count} selected"
        )
        state = "[green]selected[/]" if is_selected else "[yellow]deselected[/]"
        name = self._records[record_idx].get("name") or f"Record {record_idx + 1}"
        self.debug(f"Toggled [bold]{name}[/] to {state}")
        self._update_selected_view()

    # With two different events this code has been changed to be a generic check.
    #This is a double event handler, and the hardest thing to write. 
    #Bug fix: added another @on event to catch both events made by user.
    @on(Input.Changed, "#filter-input")
    @on(Select.Changed,"#type-filter")
    def handle_filter_changed(self) -> None:
        """Re-filter the list immediately on every keystroke.

        Args:
            event: Textual ``Input.Changed`` message containing the updated
                text in ``event.value``.
        """
        # Pass the latest text from the Input widget into our filter helper.
        self._apply_filter()

    @on(Input.Submitted, "#filter-input")
    def handle_filter_submitted(self) -> None:
        """Move focus into ``#record-list`` when Enter is pressed in the filter."""

        self.query_one("#record-list", SelectionList).focus()

    # Action methods follow Textual's `action_<name>()` naming convention and
    # are triggered automatically by matching entries in `BINDINGS` (here
    # `Binding("ctrl+f", "focus_filter", "Filter")`) or via the Command Palette.
    #Aka this triggers any bindings made.

    #Added a @on to trigger highter on items
    @on(SelectionList.SelectionHighlighted, "#record-list")
    def handle_record_highlighted(
        self, event: SelectionList.SelectionHighlighted[int]
    ) ->None:
        self._render_details(event.selection.value)
        # if 0 <= event.option_index < len(self._filtered_indices):
        #     target_idx = self._filtered_indices[event.option_index]
        #     if target_idx != self.current_index:
        #         self.current_index = target_idx
 
        # if 0 <= event.option_index < len(self._filtered_indices):
        #     target_idx = self._filtered_indices[event.option_index]
        #     if target_idx != self.current_index:
        #         self.current_index = target_idx

    def action_focus_filter(self) -> None:
        """Focus the top filter input (bound to ``Ctrl+F``)."""
        # Move keyboard focus back to `#filter-input` from anywhere in the app.
        self.query_one("#filter-input", Input).focus()


MODS_CACHE_PATH = Path(__file__).resolve().parent / "Mods.json"


# This gets all the mods from the Communtiy made API.
def find_and_get_all_mods(source_url):
    #GET retrieves the data and the timeout limits the wait for network activity,
    #raise_for_status catches the HTTP errors, excepts track the others.
    #It the API works it returns the list available from the link in API_MOD_URL
    try:
        response = requests.get(API_MOD_URL, headers=HEADERS, timeout= 10)
        response.raise_for_status()
        post = response.json()
    except requests.RequestException as error:
        print(f"Could not retrieve the post:{error}")
        raise SystemExit(1) from error
    except ValueError as error:
        print(f"The API did not return valid JSON: {error}")
        raise SystemExit(1) from error
    return (post)


#Make damage types pretty
def _style_my_tags(tags: list[str]) -> str:
    for tag in tags:
        if tag in TAG_STYLES:
            return TAG_STYLES[tag]
        return ""


# Find and format the status values
def _format_status_values(value: float, unit: str) -> str:
    num = f"{value:g}"
    if unit == "x":
        return f"x{num}"
    sign = "+" if value >0 else ""
    return f"{sign}{num}{unit}"


#RIGHT TOKENS. THIS IS ANOTHER WE DO NOT HAVE TIME FOR YOU TO LEARN THIS
def _extract_varying_tokens(
    rank_texts: dict[int, str],
) -> dict[int, list[str]]:
    """Extract only the embedded numeric tokens that change across ranks.

    Args:
        rank_texts: Mapping of 0-based rank index to cleaned effect text.

    Returns:
        Mapping of ``rank -> [changed_token, ...]``, or an empty dict if the
        text is identical across all ranks (or token counts differ).
    """
    if len(rank_texts) <= 1:
        return {}

    tokens_by_rank = {
        rank: EMBEDDED_NUM_REGEX.findall(text) for rank, text in rank_texts.items()
    }
    counts = {len(tokens) for tokens in tokens_by_rank.values()}
    if len(counts) != 1 or 0 in counts:
        return {}

    token_count = next(iter(counts))
    varying_positions = [
        pos
        for pos in range(token_count)
        if len({tokens[pos] for tokens in tokens_by_rank.values()}) > 1
    ]
    if not varying_positions:
        return {}

    return {
        rank: [tokens[pos] for pos in varying_positions]
        for rank, tokens in tokens_by_rank.items()
    }


# BEHOLD: EVIL
# This function specifically was written with help.
# This gave headaches and migraines galore.
# This function parses the API data and grabs all the details to put them together.
def parse_level_stats(level_stats: list[dict[str, list[str]]] | None) -> dict[str, Any]:
    """Parse a Warframe mod's ``levelStats`` array into structured stats and effects.

    Handles real WFCD ``Mods.json`` quirks:
    - Splits multi-stat strings on literal ``\\n``, newlines, and ``<LINE_SEPARATOR>``
    - Tracks conditional trigger prefixes ending with ``:`` (e.g., ``When Damaged:``)
    - Captures numeric values with units (``%``, ``m``, ``s``, ``/s``) and ``x`` multipliers
    - Preserves Warframe tags (``<LOWER_IS_BETTER>``, ``<DT_*_COLOR>``) as metadata
    - Separates clean numeric progression rows (``by_stat``) from descriptive or
      multi-scaling augment effects (``effects``), avoiding per-rank key explosion

    Args:
        level_stats: Raw ``levelStats`` list from a WFCD mod record, where each
            element represents one 0-based mod rank and maps ``"stats"`` to a
            list of raw stat strings (e.g., ``[{"stats": ["+15% Damage"]}]``).
            May be ``None`` or empty for mods without rank-based stats.

    Returns:
        Dictionary summarizing the mod's stat progression with keys:
            - ``"max_rank"`` (``int``): Highest 0-based rank index
              (``len(level_stats) - 1``), or ``0`` if ``level_stats`` is empty
              or ``None``.
            - ``"stat_names"`` (``list[str]``): Unique numeric stat labels in
              order of first appearance.
            - ``"by_rank"`` (``dict[int, list[dict[str, Any]]]``): Maps each
              0-based rank to its list of parsed fragment dicts, each containing
              ``"stat"``, ``"value"``, ``"unit"``, ``"is_percent"``,
              ``"condition"``, ``"lower_is_better"``, ``"tags"``, ``"text"``,
              and ``"raw"``.
            - ``"by_stat"`` (``dict[str, dict[str, Any]]``): Pivoted mapping of
              each numeric stat label to ``{"unit", "lower_is_better", "tags",
              "values": {rank: float}}``.
            - ``"effects"`` (``list[dict[str, Any]]``): Grouped descriptive or
              multi-scaling effects, each containing ``"template"``,
              ``"condition"``, ``"lower_is_better"``, ``"tags"``,
              ``"by_rank"`` (``{rank: text}``), and ``"rank_values"``
              (``{rank: [varying_tokens]}``).
    """
    # Early return: if a mod has no `levelStats` (None or empty list), return a
    # consistent empty structure so callers never have to check for None.
    if not level_stats:
        return {
            "max_rank": 0,
            "stat_names": [],
            "by_rank": {},
            "by_stat": {},
            "effects": [],
        }

    # Stores parsed stat fragments grouped by 0-based rank (0 = R0, 1 = R1, ...).
    by_rank: dict[int, list[dict[str, Any]]] = {}

    # -------------------------------------------------------------------------
    # Pass 1: Split, clean, and parse every raw stat fragment for every rank.
    # -------------------------------------------------------------------------
    # Each element in `level_stats` corresponds to one mod rank (`rank` = 0, 1, ...).
    for rank, entry in enumerate(level_stats):
        parsed_lines: list[dict[str, Any]] = []

        for raw_line in entry.get("stats", []):
            # Split on <LINE_SEPARATOR> first and reset `active_condition` for
            # each section so trigger prefixes don't leak across sections.
            for section in raw_line.split("<LINE_SEPARATOR>"):
                active_condition: str | None = None

                # A single entry can contain multiple lines separated by real
                # newlines or literal "\n" sequences; parse each fragment separately.
                for fragment in SPLIT_LINE_REGEX.split(section):
                    # Extract Warframe markup tags (e.g., <DT_FIRE_COLOR> or
                    # <LOWER_IS_BETTER>) BEFORE stripping them from display text.
                    tags = TAG_REGEX.findall(fragment)
                    # <LOWER_IS_BETTER> is a semantic flag (e.g., recoil), not a color.
                    lower_is_better = "LOWER_IS_BETTER" in tags
                    meta_tags = [t for t in tags if t != "LOWER_IS_BETTER"]

                    # Strip all <...> tags and collapse extra whitespace into single spaces.
                    clean = " ".join(TAG_REGEX.sub("", fragment).strip().split())
                    if not clean:
                        continue

                    # Lines ending with ":" (e.g., "When Damaged:") are trigger
                    # headers, not stats—save them to attach to following lines.
                    if clean.endswith(":"):
                        active_condition = clean[:-1].strip()
                        continue

                    # Try to parse a leading numeric stat (e.g., "+15% Damage"
                    # or "x1.1 Damage to Grineer") into 4 regex capture groups.
                    match = STAT_REGEX.match(clean)
                    if match:
                        prefix_x, val_str, suffix_unit, stat_name = match.groups()
                        value: float | None = float(val_str)
                        # Prefer a suffix unit ("%", "m", "s", "/s"); otherwise
                        # fall back to a leading "x" multiplier (or "").
                        unit = (suffix_unit or (prefix_x or "")).lower()
                    else:
                        # No leading number: treat as a descriptive/augment effect.
                        value = None
                        unit = ""
                        stat_name = clean

                    parsed_lines.append(
                        {
                            "stat": stat_name,
                            "value": value,
                            "unit": unit,
                            "is_percent": unit == "%",
                            "condition": active_condition,
                            "lower_is_better": lower_is_better,
                            "tags": meta_tags,
                            "text": clean,
                            "raw": raw_line,
                        }
                    )

        by_rank[rank] = parsed_lines

    # -------------------------------------------------------------------------
    # Pre-check before Pass 2: Detect numeric lines whose *label* also changes.
    # -------------------------------------------------------------------------
    # Some mods scale a second number inside the stat description itself (e.g.,
    # Adaptation: R0 "+5% Resistance ... for 10s" -> R1 "+10% Resistance ... for 20s").
    # Replacing embedded numbers with "{#}" lets us group those labels together
    # under one template key `(condition, template)`. If a template produces
    # >1 distinct label across ranks, we route it to `effects` instead of
    # creating a separate `by_stat` row for every rank.
    numeric_label_variants: dict[tuple[str | None, str], set[str]] = {}
    for parsed_lines in by_rank.values():
        for rec in parsed_lines:
            if rec["value"] is not None:
                tmpl = EMBEDDED_NUM_REGEX.sub("{#}", rec["stat"])
                # `setdefault` initializes an empty set the first time we see
                # this `(condition, tmpl)` key, then `.add()` records the label.
                numeric_label_variants.setdefault((rec["condition"], tmpl), set()).add(
                    rec["stat"]
                )

    # Keep only templates whose stat label varied across ranks (2+ variants).
    varying_numeric_templates = {
        key for key, variants in numeric_label_variants.items() if len(variants) > 1
    }

    # -------------------------------------------------------------------------
    # Pass 2: Pivot clean numeric stats into `by_stat` and group descriptive or
    # multi-scaling lines into deduplicated `effects`.
    # -------------------------------------------------------------------------
    # `by_stat` flips rank-first data (`R0 -> [Damage, Accuracy]`) into
    # stat-first data (`Damage -> {values: {0: 15.0, 1: 30.0, ...}}`), which
    # makes displaying per-stat tables straightforward.
    by_stat: dict[str, dict[str, Any]] = {}
    effect_groups: dict[tuple[str | None, str], dict[str, Any]] = {}

    for rank, parsed_lines in by_rank.items():
        for rec in parsed_lines:
            stat_tmpl = EMBEDDED_NUM_REGEX.sub("{#}", rec["stat"])
            # A fragment is a clean numeric stat if it parsed a leading float
            # AND its label does not change across ranks.
            is_clean_numeric = (
                rec["value"] is not None
                and (rec["condition"], stat_tmpl) not in varying_numeric_templates
            )

            if is_clean_numeric:
                # Include any trigger condition in the stat key so conditional
                # bonuses stay distinct from unconditional ones.
                label = (
                    f"{rec['condition']}: {rec['stat']}"
                    if rec["condition"]
                    else rec["stat"]
                )
                # Create the stat's metadata entry once, or fetch the existing one.
                entry_meta = by_stat.setdefault(
                    label,
                    {
                        "unit": rec["unit"],
                        "lower_is_better": rec["lower_is_better"],
                        "tags": list(rec["tags"]),
                        "values": {},
                    },
                )
                # Record this rank's numeric value and merge flags/tags across ranks.
                entry_meta["values"][rank] = rec["value"]
                if rec["lower_is_better"]:
                    entry_meta["lower_is_better"] = True
                for tag in rec["tags"]:
                    if tag not in entry_meta["tags"]:
                        entry_meta["tags"].append(tag)
            else:
                # Normalize all numbers in the full text to "{#}" so all ranks
                # of the same descriptive/multi-scaling effect share one group.
                text_tmpl = EMBEDDED_NUM_REGEX.sub("{#}", rec["text"])
                group_key = (rec["condition"], text_tmpl)
                group = effect_groups.setdefault(
                    group_key,
                    {
                        "template": text_tmpl,
                        "condition": rec["condition"],
                        "lower_is_better": rec["lower_is_better"],
                        "tags": list(rec["tags"]),
                        "by_rank": {},
                    },
                )
                # Save this rank's cleaned phrasing and merge flags/tags.
                group["by_rank"][rank] = rec["text"]
                if rec["lower_is_better"]:
                    group["lower_is_better"] = True
                for tag in rec["tags"]:
                    if tag not in group["tags"]:
                        group["tags"].append(tag)

    # Enrich each effect group with `rank_values` (only the numeric tokens that
    # actually change across ranks). `{**group, ...}` copies `group`'s keys into
    # a new dict and adds `"rank_values"` alongside them.
    effects = [
        {**group, "rank_values": _extract_varying_tokens(group["by_rank"])}
        for group in effect_groups.values()
    ]

    # Assemble the final structured summary consumed by the UI builders.
    result = {
        "max_rank": len(level_stats) - 1,
        "stat_names": list(by_stat.keys()),
        "by_rank": by_rank,
        "by_stat": by_stat,
        "effects": effects,
    }

    # output_file = Path(__file__).with_name("level_stats_output.json")
    # output_file.write_text(json.dumps(result, indent=2), encoding="utf-8")

    return result
if __name__ == "__main__":
    mod_list = find_and_get_all_mods(API_MOD_URL)
    WF_Modding_Project_SearchApp(mod_list).run()