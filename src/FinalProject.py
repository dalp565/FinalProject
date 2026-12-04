#import json
from __future__ import annotations

from typing import ClassVar

import requests
import textual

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

FormValue = str | int | float | bool
FormRecord = dict[str, FormValue]
API_MOD_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
HEADERS = {"User-Agent":"WFCD-MOD-LIBRARY"}


def find_and_get_all_mods(source_url):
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