import requests
import os
import json
import time
from dotenv import load_dotenv
load_dotenv()

API_KEY = os.getenv("SPIRECODEX_KEY")
url = "https://spire-codex.com/api/"

def GET_json(endpoint:str, params:dict):
    '''
    sends a GET request to spirecodex
    endpoint :: api endpoint (see docs)
    params :: HTTP params for that particular endpoint (again, see docs)
    '''
    headers = {
        "X-API-Key": API_KEY, 
        "Accept": "*/*"
        }

    mod_url = url + endpoint

    #stream needs to be true here for chunking replay response
    response = requests.get(mod_url, headers=headers, params=params, stream=True)
    return response

def GET_replay(endpoint:str, params:dict):
    '''
    Parses and paginates a run's replay
    A crucial function that gets around rate-limiting + truncation from API and Pyscript
    endpoint :: api endpoint (see docs)
    params :: HTTP params for that particular endpoint (again, see docs)
    '''
    #update params to limit stream size (replays can get VERY big)
    params["limit"] = 500

    all_items = []
    while True:
        with GET_json(endpoint, params) as response:

            
            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 30))
                time.sleep(wait)
                continue

            response.raise_for_status()
            response.raw.decode_content = True  #easy gzip handling

            content_type = response.headers.get("Content-Type", "")
            
            #debug
            print("Content-Type:", content_type)
            print("Headers:", dict(response.headers))

            # wiggle room in case passed a JSON rather than a JSONL
            if "application/json" in content_type:
                payload = response.json()
                items = payload.get("items") or payload.get("runs") or []
                all_items.extend(items)
                next_cursor = payload.get("cursor")

            # base case
            else:
                batch = []
                for raw_line in response.raw:
                    line = raw_line.decode("utf-8").strip()
                    if line:
                        batch.append(json.loads(line))
                all_items.extend(batch)
                next_cursor = response.headers.get(
                    "X-Next-Cursor"
                ) or response.headers.get("Cursor") #tbh I don't know what these use for cursor tags so I included both main poss'

                if not next_cursor:
                    break

            params["cursor"] = next_cursor
            time.sleep(1)
    # print(all_items)
    return all_items

def GET_player_paths(run_hash:str, params:dict):
    '''
    returns player path information for a run
    '''
    replay = GET_replay(run_hash, params)
    room_decisions = []
    for line in replay:
        if line["t"] == "room":
            line.pop("s") #popping seconds and ms keys - not interested and cause dupe events on reload
            line.pop("ms")
            room_decisions.append(line)

    #ensuring no accidental room repeats in case of reload etc.
    unique_room_decisions = []
    for room in room_decisions:
        if room not in unique_room_decisions:
            unique_room_decisions.append(room)
    return unique_room_decisions

        

def GET_maps(run_hash:str, params:dict) -> list: 
    '''
    Returns map JSONs associated with a particular run
    0th index is act 1, 2nd index is act 3
    run_hash :: run hash 
    params :: HTTP params - see docs
    '''
    endpoint = f"runs/{run_hash}/replay"
    replay = GET_replay(endpoint, params) #this will contain empty lines, needs to be cleaned b4 JSONify
    maps = []
    for item in replay:
        if item["t"] == "map":
            maps.append(item)
    return maps
    