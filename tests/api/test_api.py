from src.api.spirecodex import *
import time

def test_json_retrieval():
    run_hash = "4f5cd5325c1d6946"
    test_params = {
            "lang":"en",
            "run_hash":run_hash 
        }
    endpoint = f"runs/{run_hash}/replay"
    run = GET_json(endpoint, test_params)
    print(run.text)
    # return json
    return

def test_json_clean():
    run_hash = "97c644f7ec566a83"
    test_params = {
            "lang":"en",
            "run_hash":run_hash,
        }
    endpoint = f"runs/{run_hash}/replay"
    out = GET_replay(endpoint, test_params)
    print(out[0])
    print(out[-1])
    return out


def test_run_retrieval():
    run_hash = "4f5cd5325c1d6946"
    test_params = {
        "lang":"en",
        "run_hash":run_hash 
    }
    maps = GET_maps(run_hash, test_params)
    print("ACT 1 MAP", maps[0])
    return maps

test_json_clean()