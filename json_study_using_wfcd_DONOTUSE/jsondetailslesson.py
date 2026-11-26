import json
import re
import requests

def fetch_and_parse_mod(mod_name="Growing Power"):
    url = "https://raw.githubusercontent.com/WFCD/warframe-items/master/data/json/Mods.json"
    
    headers = {"User-Agent": "WarframeDataGuide/1.0"}
    print(f"Fetching global mod database...")
    
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    mods_list = response.json()
    
    # Locate the target mod (case-insensitive search)
    target_mod = next((m for m in mods_list if m.get("name", "").lower() == mod_name.lower()), None)
            
    if not target_mod:
        print(f"Mod '{mod_name}' not found.")
        return None

    # 1. Extract General Information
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

    # 2. Extract and Parse Rank Progression Tables (`levelStats`)
    raw_level_stats = target_mod.get("levelStats", [])
    structured_stats = []

    for rank_idx, entry in enumerate(raw_level_stats):
        stat_text = entry.get("stats", [""])[0]
        
        # Parse numerical stats (e.g., strength percentage and duration) using Regex
        strength_match = re.search(r"(\d+%)", stat_text)
        duration_match = re.search(r"(\d+s)", stat_text)
        
        structured_stats.append({
            "rank": rank_idx,
            "ability_strength": strength_match.group(1) if strength_match else None,
            "duration": duration_match.group(1) if duration_match else None,
            "raw_text": stat_text
        })

    # Combine into a single unified JSON payload
    complete_payload = {
        "mod_name": target_mod.get("name"),
        "general_information": general_information,
        "stats_table": structured_stats
    }

    return complete_payload

if __name__ == "__main__":
    mod_data = fetch_and_parse_mod("Growing Power")
    if mod_data:
        print(json.dumps(mod_data, indent=4, ensure_ascii=False))