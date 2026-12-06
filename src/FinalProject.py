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
5. Take breaks. Don't stare at the computer for hours on end frying your brain like you did with the last projects.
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
    TCSS_PATH = "wf_modding_project_list.tcss"
    #I'm adding a debug here because I need to fix the page update.
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+d", "toggle_debug", "Debug"),
        Binding("crtl+f", "focus_filter", "Filter"),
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

                detail_view = VerticalScroll(id="detail-view")
                detail_view.border_title = "Details"
                with detail_view:
                    yield Static(id="detail-json")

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
        summary = record.get("name")
        return summary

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
        self.query_one("#filter-input", Input).focus()
        # self._update_nav_controls
        self._render_details()

    # Much like the painters of old we're copying the greats here.
    # This function is goint to take the tuple and grab a field and use it for our filter.
    def _fields_options(self, field: str, all_label: str) -> list[tuple[str,str]]:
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
        return[self.records[i] for i in sorted (self._selected_indices)]

    #This lil guy displays the details of the selected item in a render event.
    def _render_details (self) ->None:
        detail_card = self.query_one("#detail-card", Static)
        raw_preview = self.query_one("#raw-preview", Static)

        if self.current_index is None:
            detail_card.update(
                Panel(
                    "[italic dim] No items match the current filter.[/]",
                    title= "Item Details",
                    border_style= "yellow",
                )
            )
            raw_preview.update("")
            return

        idx = self.current_index
        record = self._records[idx]

        grid = Table.grid(expand=True, padding=(0,2))
        grid.add_column("Field", style="bold")
        grid.add_column("Value")
        grid.add_column("Type", justify="right", style="dim")

        for key, value in record.items():
            label = key.replace("_", "").title()
            grid.add_row(label, self._format_value(value), type(value).__name__)

        detail_card.update(
            Panel(
                grid,
                title=f"Mod Details",
                border_style="cyan"
            )
        )
        raw_preview.update(
            Panel(
                Pretty(record),
                title="Testing",
                border_style="bright_blue"
            )
        )


    #THE PROBLEM CHILD.
    #Getting this filter function to work and learning how to was HARD.
    # Not that the filter MUST be set to the searchable ranges(need to figure out a function to
    #add more searchable categories).
    def _apply_filter(self, query: str) -> None:
        """Filter ``#record-list`` to records whose values contain ``query``.

        Args:
            query: Case-insensitive search text from ``#filter-input``. An
                empty or whitespace-only string shows all records.
        """
        # 1. Normalize the search text for case-insensitive substring matching.
        filter_text = query.strip().lower()
        # 2. Collect real indexes from `self._records` whose values match
        #    (or keep every index when the filter box is empty).
        self._filtered_indices = [
            i
            for i, rec in enumerate(self._records)
            if not filter_text or filter_text in str(rec.get("name") or "").lower()
        ]

        # 3. Query `#record-list` and replace its displayed rows in place.
        selection_list = self.query_one("#record-list", SelectionList)
        selection_list.clear_options()
        selection_list.add_options(
            [
                (
                    self._record_label(i, self._records[i]),
                    i,
                    i in self._filtered_indices,
                )
                for i in self._filtered_indices
            ]
        )

        # 4. Update the border title to show "Items (shown/total)" while
        #    filtered, or "Items (total)" when the search box is cleared.
        total = len(self._records)
        shown = len(self._filtered_indices)
        selected_count = len(self._selected_indices)
        count_text = f"{shown}/{total}" if filter_text else f"{total}"
        selection_list.border_title = (
            f"Items ({count_text})-{selected_count}selected"
        )
        # 5. Reset the highlight to the first visible match (when any exist).
        if self._filtered_indices:
            selection_list.highlighted = 0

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
        count_text = f"{shown}/{total}" if filter_text else f"Items ({total})"
        event.selection_list.border_title = (
            f"Items ({count_text}) - {selection_count} selected"
        )
    # -------------------------------------------------------------------------
    # Event Handlers (`@on` decorator)
    # -------------------------------------------------------------------------
    # Textual widgets communicate by posting Message objects (events) that
    # bubble up the DOM tree to the App. `@on(MessageClass, "css-selector")`
    # binds a method to a specific message from matching widgets—cleaner than
    # the `on_input_changed` naming convention because you can pick any method
    # name and scope it to `#filter-input` so future Inputs won't trigger it.
    #
    # `Input.Changed` fires on every keystroke, passing the new text in
    # `event.value`.
    @on(Input.Changed, "#filter-input")
    def handle_filter_changed(self, event: Input.Changed) -> None:
        """Re-filter the list immediately on every keystroke.

        Args:
            event: Textual ``Input.Changed`` message containing the updated
                text in ``event.value``.
        """
        # Pass the latest text from the Input widget into our filter helper.
        self._apply_filter(event.value)

    # `Input.Submitted` fires when the user presses Enter inside `#filter-input`.
    # Notice that the `event` parameter is optional with `@on`: when a handler
    # doesn't need data from the message, you can omit `event` completely.
    @on(Input.Submitted, "#filter-input")
    def handle_filter_submitted(self) -> None:
        """Move focus into ``#record-list`` when Enter is pressed in the filter."""
        # Hand keyboard focus to the SelectionList so Up/Down arrows immediately
        # navigate the filtered results without pressing Tab first.
        self.query_one("#record-list", SelectionList).focus()

    # Action methods follow Textual's `action_<name>()` naming convention and
    # are triggered automatically by matching entries in `BINDINGS` (here
    # `Binding("ctrl+f", "focus_filter", "Filter")`) or via the Command Palette.
    
    def handle_record_highlighted(self, event:SelectionList.SelectionHighlighted) ->None:
        if 0 <= event.option_index < len(self._filtered_indices):
            target_idx = self._filtered_indices[event.option_index]
            if target_idx != self.current_index:
                self.current_index = target_idx

    def action_focus_filter(self) -> None:
        """Focus the top filter input (bound to ``Ctrl+F``)."""
        # Move keyboard focus back to `#filter-input` from anywhere in the app.
        self.query_one("#filter-input", Input).focus()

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

if __name__ == "__main__":
    mod_list = find_and_get_all_mods(API_MOD_URL)
    WF_Modding_Project_SearchApp(mod_list).run()