import json
import re
import time

import requests

# This endpoint returns one post as a JSON object.
API_URL = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
HEADERS = {"User-Agent": "api-get-lesson/2.0"}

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


def find_match_mods(mod_search, mods_list): 
    #find items matching the user input
    mod_names = [
        item for item in mods_list 
        if (mod_name := item.get("polarity")) is not None and mod_search.lower() in item.get("polarity").lower()
        ] or None
    #checks for null points with None.
    return mod_names


# TODO: Use example code to build a search engine that parses mods and a specific mode that extracts info.
def extract_mod_info ():
target_mod = next((m for m in mods_list if m.get("name", "").lower() == mod_name.lower()), None)
        
if not target_mod:
    print(f"Mod '{mod_name}' not found.")
    return None

general_information = {
    "name": target_mod.get("name"),
    "type": target_mod.get("type"),
    "rarity": target_mod.get("rarity"),
    "polarity": target_mod.get("polarity"),
    "base_drain": target_mod.get("baseDrain"),
    "max_rank": target_mod.get("fusionLimit"),
    "tradable": target_mod.get("tradable"),
    "description": target_mod.get("description"),
    "introduced": target_mod.get("introduced"),
    "drops": target_mod.get("drops", [])
}
raw_level_stats = target_mod.get("levelStats", [])
structured_stats = []

for rank_idx, entry in enumerate(raw_level_stats):
    stat_text = entry.get("stats", [""])[0]

    strength_match = re.search(r"(\d+%)", stat_text)
    duration_match = re.search(r"(\d+s)", stat_text)
    
    structured_stats.append({
        "rank": rank_idx,
        "ability_strength": strength_match.group(1) if strength_match else None,
        "duration": duration_match.group(1) if duration_match else None,
        "raw_text": stat_text
    })
    complete_payload = {
    "mod_name": target_mod.get("name"),
    "general_information": general_information,
    "stats_table": structured_stats
}

return complete_payload

    
def main():
# List the returned field names, then display the full response and selected values.
    all_mods = get_all_mods(API_URL)
#print(f"JSON fields found: {', '.join(post[0].keys())}")
#print(json.dumps(post, indent = 3))
#print(f"Title: {post[0]['name']}")
# print(f"Body: {post['body']}")
    running = True
    while running:
        # okay so here's where the user puts their input
        user_input = input(
        "\nWhat are you looking for today Operator?: ")
        if user_input.lower() == "quit":
            running = False
        #TODO: if =/= result print error msg
        else:
            mod_names = find_match_mods(user_input,all_mods)
            # If the null point is called print error msg
            if mod_names is None:
                ERRORMESSAGE = "\nError Operator, I don't think that's a mod polarity.\n"
                for character in ERRORMESSAGE:
                    print(character, end="", flush=True )
                    time.sleep(0.1)
            else:
                # Human for "here are the results I found"
                FOUNDMESSAGE = f"\nMods with {user_input}: \n"
                for character in FOUNDMESSAGE:
                    print ( character, end="", flush = True)
                    time.sleep(0.1)
                # prints results in a for loop indented
                for result in mod_names in enumerate:
                    print (f"\t{result.get("name")}", flush=True)
                    time.sleep(0.1)
main()