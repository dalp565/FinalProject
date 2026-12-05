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
}

# Unifies data types, saves on conversion/code length. It also makes it
# easier to read.
FormValue = str | int | float | bool
FormRecord = dict[str, FormValue]
API_MOD_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
HEADERS = {"User-Agent":"WFCD-LIBRARY"}

#Class that creates/holds the TUI in the Terminal.
class WF_Modding_Project_SearchApp(App[None]):
    TITLE = "Modding Terminal"
    SUB_TITLE = "Displaying mod list"
    TCSS_PATH = "wf_modding_project_list.tcss"
    BINDINGS: ClassVar[list[BindingType]] = [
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