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

    response = requests.get(mod_url, headers=headers, params=params, stream=True)
    return response

def GET_json_paginated(endpoint:str, params:dict):
    '''
    handles pagination. Update these docs later
    '''
    headers = {
        "X-API-Key": API_KEY,
        "Accept":"*/*",
    }
    #update params to limit stream size (replays can get VERY big)
    params["limit"] = 500
    mod_url = url + endpoint

    all_items = []
    while True:
        with GET_json(endpoint, params) as response:
            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 30))
                time.sleep(wait)
                continue

            response.raise_for_status()
            response.raw.decode_content = True  # Decompresses gzip automatically

            content_type = response.headers.get("Content-Type", "")
            print("Content-Type:", content_type)
            print("Headers:", dict(response.headers))

            # Case A: Standard JSON object/array (e.g., /api/runs/list)
            if "application/json" in content_type:
                payload = response.json()
                items = payload.get("items") or payload.get("runs") or []
                all_items.extend(items)
                next_cursor = payload.get("cursor")

            # Case B: JSONL / NDJSON stream (e.g., /api/exports/runs)
            else:
                batch = []
                for raw_line in response.raw:
                    line = raw_line.decode("utf-8").strip()
                    if line:
                        batch.append(json.loads(line))
                all_items.extend(batch)
                next_cursor = response.headers.get(
                    "X-Next-Cursor"
                ) or response.headers.get("Cursor")

                if not next_cursor:
                    break

            params["cursor"] = next_cursor
            time.sleep(1)
    return all_items


def GET_replay(run_hash:str, params:dict):
    '''
    returns whole replay JSON
    '''
    endpoint = f"runs/{run_hash}/replay"
    run = GET_json(endpoint, params) #this will contain empty lines, needs to be cleaned b4 JSONify
    lines = []
    for line in run.text.strip().split("\n"):
        if line:  
            line_json = json.loads(line)
            lines.append(line_json)
    return lines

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
    run_hash :: run hash 
    params :: HTTP params - see docs
    '''
    endpoint = f"runs/{run_hash}/replay"
    run = GET_json(endpoint, params) #this will contain empty lines, needs to be cleaned b4 JSONify
    maps = []
    print("STATUS:", run.status_code)
    print("RESPONSE LENGTH:", len(run.content))
    print("TEXT LENGTH:", len(run.text))

    lines = run.text.splitlines()

    for i in range(1658, 1663):
        if i < len(lines):
            print(f"LINE {i}: LENGTH={len(lines[i])}")
            print(repr(lines[i]))
            
    for i, line in enumerate(run.text.strip().split("\n")):
        if not line.strip():
            continue
        try:
            line_json = json.loads(line)
        except json.JSONDecodeError as e:
            print(f"FAILED ON LINE {i}")
            print(f"ERROR: {e}")
            print(f"LINE LENGTH: {len(line)}")
            print(f"ERROR POSITION: {e.pos}")
            print(f"CONTENT AROUND ERROR: {repr(line[max(0, e.pos-50):e.pos+50])}")
            print(f"FULL LINE: {repr(line)}")
            raise

        if line_json["t"] == "map":
            maps.append(line_json)

        print(line_json)
    return maps
    