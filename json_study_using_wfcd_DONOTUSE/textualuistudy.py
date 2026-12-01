
from __future__ import annotations

import json
from typing import ClassVar

import requests
from rich.panel import Panel
from rich.pretty import Pretty
from rich.table import Table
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
    SelectionList,
    Static,
    Switch,
)

FormValue = str | int | float| bool
FormRecord = dict[str, FormValue]
# Future params to ignore: "archwing", ""

# So a couple days after instructed study I have realized I forgot to include comments here.
#I am that dumb.
#This is me clarifying some code.
# This is the class that holds the textual TUI.
#For the final probably best to focus on display data ONLY.
#For the future GUI def use the any provided button code here.
class Version01ListApp(App[None]):
    TITLE = "Stage 2: Add a filter"
    SUB_TITLE = "Displaying a list[dict] with SelectionList"
    CSS_PATH = "stage1_list.tcss"
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("crtl+f", "focus_filter", "Filter"),
        Binding("pageup", "prev_record", "Prev"),
        Binding("pagedown", "next_record", "Next"),
        Binding("ctrl+s", "save", "Save"),
        Binding("ctrl+r", "reset", "Reset"),
        Binding("q", "quit", "Quit"),
    ]

    current_index: reactive[int| None] = reactive(0, init=False )
    # inits the code here
    #note the list setup below and how it ranges the list.
    def __init__(self, initial_records: list[FormRecord]) -> None:
        if not initial_records:
            raise ValueError("initial_records must contain at least one dictionary.")
        
        super().__init__()
        self._records: list[FormRecord] = [dict(rec) for rec in initial_records]
        self._filtered_indices:list[int] = list(range(len(self._records)))
        self._selected_indices: set[int]= set()

    @property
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


    #MAKE THE THINGTM aka this is textual calling the tcss file for formatting.
    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="filter-bar"):
            yield Input(
                placeholder="Filter items by any value(CTRL+F)",
                id = "filter-input"
            )


        with Horizontal(id="workspace"):
            with Vertical(id="list-pane"):
                labels = [
                    #Note for the JSON listing, this tuple works!!!
                    (self._record_label(i, rec), i, False)
                    for i, rec in enumerate(self._records)
                ]
                option_list = SelectionList(*labels, id="record-list")
                option_list.border_title = f"Items ({len(self._records)})"
                yield option_list

            with VerticalScroll(id="detail-pane"):
                yield Static(id="detail-card")
                yield Static(id="raw-preview")
                yield Button("← Prev", id="prev-btn")
                yield Label("", id="record-status")
                yield Button("Next →", id="next-btn")

        yield Footer()


    def on_mount(self) -> None:
        selection_list = self.query_one("#record-list", SelectionList)
        selection_list.highlighted = 0
        self.query_one("#filter-input", Input).focus()
        # self._update_nav_controls
        self._render_details()

    #I wanted to test window setups here, I think I may need a tuple to get this to work?
    #trying to figure out how to write it
    async def watch_current_index(self, index: int | None) -> None:

        fields = self.query_one("#fields", VerticalScroll)
        await fields.remove_children()

        if index is None:
            await fields.mount(
                Label("No items match the current filter.", id="empty-state")
            )
        else:
            await fields.mount()

    #Here's the selection function that triggers a selection event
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

# This endpoint returns one post as a JSON object.
API_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
HEADERS = {"User-Agent": "api-get-lesson/1.0"}

# this function searches the open API
def get_all_mods(source_url):
    try:
        # GET retrieves data; the timeout limits waiting for network activity.
        response = requests.get(API_URL, headers=HEADERS, timeout=10)
        # HTTP errors such as 404 do not automatically raise an exception.
        response.raise_for_status()
        # Convert the JSON response into a Python dictionary.
        post = response.json()
        #just in case here's some errors if stuff goes down.
    except requests.RequestException as error:
        print(f"Could not retrieve the post: {error}")
        raise SystemExit(1) from error
    except ValueError as error:
        print(f"The API did not return valid JSON: {error}")
        raise SystemExit(1) from error
    return (post)

if __name__ == "__main__":
    mod_list = get_all_mods(API_URL)
    Version01ListApp(mod_list).run()