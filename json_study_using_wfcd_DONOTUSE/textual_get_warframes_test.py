
from __future__ import annotations

import json
from typing import ClassVar

import requests
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Button,
    ContentSwitcher,
    DataTable,
    Footer,
    Header,
    Input,
    Markdown,
    SelectionList,
)

FormValue = str | int | float| bool
FormRecord = dict[str, FormValue]
# Future params to ignore: "archwing", ""


class Version01ListApp(App[None]):
    TITLE = "Stage 2: Add a filter"
    SUB_TITLE = "Displaying a list[dict] with SelectionList"
    CSS_PATH = "stage1_list.tcss"
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "quit", "Quit"),
    ]
    MARKDOWN_TEST = """ Look at them, they come to this place when they know they are not pure. 
    Tenno use the keys, but they are mere trespassers. Only I, Vor, know the true power of the Void. 
    I was cut in half, destroyed, but through it's Janus Key, the Void called to me. It brought me here and here I was reborn. 
    We cannot blame these creatures, they are being led by a false prophet, an impostor who knows not the secrets of the Void. 
    Behold the Tenno, come to scavenge and desecrate this sacred realm. My brothers, did I not tell of this day? 
    Did I not prophesize this moment? Now, I will stop them. Now I am changed, reborn through the energy of the Janus Key. 
    Forever bound to the Void. Let it be known, if the Tenno want true salvation, they will lay down their arms, and wait for the baptism of my Janus key. 
    It is time. I will teach these trespassers the redemptive power of my Janus key. They will learn it's simple truth. 
    The Tenno are lost, and they will resist. But I, Vor, will cleanse this place of their impurity."""

    
    def __init__(self, initial_records: list[FormRecord]) -> None:
        if not initial_records:
            raise ValueError("initial_records must contain at least one dictionary.")
        
        super().__init__()
        self._records: list[FormRecord] = [dict(rec) for rec in initial_records]
        self._filtered_indices:list[int] = list(range(len(self._records)))
        self._selected_indices: set[int]= set()


    # Indexes and lists out the items.
    def _record_label(self, index: int, record: FormRecord) -> str:
        summary = record.get("name")
        return summary


    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="buttons"):  
            yield Button("Search", id="SelectionList")  
            yield Button("Testing", id="markdown")

        with Horizontal(id="filter-bar"):
            yield Input(
                placeholder="Filter items by any value(CTRL+F)",
                id = "filter-input"
            )
        with ContentSwitcher(initial="data-table"):  
            yield DataTable(id="data-table")
            with VerticalScroll(id="markdown"):
                yield Markdown(self.MARKDOWN_TEST)


    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.query_one(ContentSwitcher).current = event.button.id  


        with Vertical(id="workspace"):
            items = [
                (self._record_label(i, rec), i, False)
                for i, rec in enumerate(self._records)
            ]
            selection_list = SelectionList(*items, id="record-list")
            selection_list.border_title = f"Items ({len(self._records)})"
            yield selection_list

        yield Footer()


    def on_mount(self) -> None:
        self = Version01ListApp(title=TITLE , classes= )
        selection_list = self.query_one("#record-list", SelectionList)
        selection_list.highlighted = 0
        self.query_one("#filter-input", Input).focus()


    def selected_records(self) -> list[FormRecord]:
        return[self.records[i] for i in sorted (self._selected_indices)]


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
    def action_focus_filter(self) -> None:
        """Focus the top filter input (bound to ``Ctrl+F``)."""
        # Move keyboard focus back to `#filter-input` from anywhere in the app.
        self.query_one("#filter-input", Input).focus()

# This endpoint returns one post as a JSON object.
#Okay so this URL link can go to multiple different items/pull up different stuff.
#Hypothesis: By combining the textual windows we can pull up full warframe stats, and create a table influenced by mod selection/
# companion/weapon output. i.e. The table takes damage output and has multiple categories for damage, weapons, etc.
#Creates a saved notes would be a long time after idea.
# Note to self: look into textual documentation for note taking and saving.
API_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Warframes.json"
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