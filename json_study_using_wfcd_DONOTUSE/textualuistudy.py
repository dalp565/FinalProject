
from __future__ import annotations

from typing import ClassVar

import json
import requests
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.widgets import Footer, Header, OptionList

FormValue = str | int | float| bool
FormRecord = dict[str, FormValue]

DEFAULT_RECORDS: list[FormRecord] = [
    {
        "username": "lotus_mom",
        "email": "mom@example.com",
        "port":8080,
        "timeout_sec": 3.5,
        "auto_sec": True,
        "notifications": False,
    },
    {
        "username": "operator_tenno",
        "email": "tenno@example.com",
        "port": 9000,
        "timeout_sec": 5.0,
        "auto_save": True,
        "notifications": True,
    },
    {
        "username": "drifer_tenno",
        "email": "spacetrauma@example.com",
        "port":8443,
        "timeout_sec": 2.0,
        "auto_save": False,
        "notifications": True,
    },
]


class Version01ListApp(App[None]):
    TITLE = "Stage 1: Item List"
    SUB_TITLE = "Displaying a list[dict] with OptionList"
    CSS_PATH = "stage1_list.tcss"
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "quit", "Quit"),
    ]

    
    def __init__(self, initial_records: list[FormRecord]) -> None:
        if not initial_records:
            raise ValueError("initial_records must contain at least one dictionary.")
        
        super().__init__()
        self._records: list[FormRecord] = [dict(rec) for rec in initial_records]


    # Indexes and lists out the items.
    def _record_label(self, index: int, record: FormRecord) -> str:
        summary = next(iter(record.values()), f"Record {index + 1}")
        return f"{index + 1}. {summary}"


    def compose(self) -> ComposeResult:
        yield Header()


        with Vertical(id="workspace"):
            labels = [self._record_label(i, rec) for i, rec in enumerate(self._records)]
            option_list = OptionList(*labels, id="record-list")
            option_list.border_title = f"Items ({len(self._records)})"
            yield option_list

        yield Footer()


    def on_mount(self) -> None:
        option_list = self.query_one("#record-list", OptionList)
        option_list.highlighted = 0
        option_list.focus()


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