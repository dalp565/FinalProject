#import json
from __future__ import annotations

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

#Important goals:
#TODO: Build the JSON reader and import the community made API.
#TODO: Create a code that reads the API out and formats it.
#TODO: Create a visual index that the program can use to display items with the pygame library.
#TODO: Create logic around modding/arcane restrictions (i.e. warframe mods go to warframes only, warframes must have an orokin reactor
# to have x amount of space, riven mods have a "creation" screen).
#TODO: Damage output logic.

#Advanced goals I might not make it to:
#TODO: Add a build description and commentary section. So the builds have notes one what they're able to do/are doing.
# For examples see the overframe builds and how users have set up their publicly available builds.
#TODO: Save builds feature.
#TODO: Custom icons for each warframe/companion.
#TODO: Add music player.
#TODO: Use a GUI module to make the window re-sizeable.
""" 
RULES: 
1. DO NOT ATTEMPT TO WRITE THIS ALONE. Ask for help when learning JSON and implementing it into the code.
2. Make it functional first, make it pretty/more advanced later.
3. Add comments. Always.
4. Always ask someone else to review the code.
5. Take breaks. Don't stare at the computer for hours on end frying your brain like you did with the last projects.
6. Remember to have fun.
"""
# Unifies data types, saves on conversion/code length.
FormValue = str | int | float | bool
FormRecord = dict[str, FormValue]
API_MOD_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
HEADERS = {"User-Agent":"WFCD-LIBRARY"}

#Class that creates/holds the TUI in the Terminal.
class WF_Modding_Project(App[None]):
    TITLE = "Modding Terminal"
    SUB_TITLE = "Displaying mod list"
    TCSS_PATH = "wf_modding_project_list.tcss"
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("crtl+f", "focus_filter", "Filter"),
        Binding("pageup", "prev_record", "Prev"),
        Binding("pagedown", "next_record", "Next"),
        Binding("ctrl+s", "save", "Save"),
        Binding("ctrl+r", "reset", "Reset"),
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

    @property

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
    except Value as error:
        print(f"The API did not return valid JSON: {error}")
        raise SystemExit(1) from error
    return (post)

if __name__ == "__main__":
    main()