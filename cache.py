# cache.py
import os
import time
import flask
from flask import Flask, request, jsonify
import grpc
from collections import OrderedDict
import dataset_pb2
import dataset_pb2_grpc

app = Flask("p2")

PROJECT = os.environ.get("PROJECT", "p2")
DATASET_SERVERS = [f"{PROJECT}-dataset-1:5000", f"{PROJECT}-dataset-2:5000"]
next_server_index = 0


# ---------- LRU Cache ----------
class LRUCache:
    def __init__(self, capacity=3):
        self.capacity = capacity
        self.store = OrderedDict()

    def get(self, key):
        if key in self.store:
            self.store.move_to_end(key)  # mark as recently used
            return self.store[key]
        return None

    def put(self, key, value):
        if key in self.store:
            self.store.move_to_end(key)
            self.store[key] = value
        else:
            self.store[key] = value
            if len(self.store) > self.capacity:
                self.store.popitem(last=False)  # evict LRU


cache_store = LRUCache(capacity=3)
# -------------------------------


def grpc_lookup(zipcode, limit, start_idx):
    """Up to 5 attempts alternating dataset servers."""
    idx = start_idx
    last_error = None
    for attempt in range(5):
        target = DATASET_SERVERS[idx]
        try:
            with grpc.insecure_channel(target) as ch:
                stub = dataset_pb2_grpc.PropertyLookupStub(ch)
                resp = stub.LookupByZip(dataset_pb2.LookupReq(zip=zipcode, limit=limit))
                return list(resp.addrs), str(idx + 1), None
        except grpc.RpcError as e:
            last_error = f"Attempt {attempt+1} failed contacting {target}: {e}"
            time.sleep(0.1)
            idx = 1 - idx
    return [], str(start_idx + 1), last_error


@app.route("/lookup/<zipcode>")
def lookup(zipcode):
    global next_server_index
    zipcode = int(zipcode)
    limit = request.args.get("limit", default=4, type=int)
    start_idx = next_server_index
    next_server_index = (next_server_index + 1) % len(DATASET_SERVERS)

    # ---- 1. Try cache first ----
    cached = cache_store.get(zipcode)
    if cached and limit <= 8:
        return jsonify({"addrs": cached[:limit], "source": "cache", "error": None})

    # ---- 2. Fetch from dataset servers ----
    # if limit<=8 and miss, still request 8 for caching
    req_limit = 8 if limit <= 8 else limit
    addrs, source, error = grpc_lookup(zipcode, req_limit, start_idx)

    # ---- 3. Update cache if we got data ----
    if addrs:
        cache_store.put(zipcode, addrs[:8])

    # ---- 4. Handle fallback: if all failed but cached data exists ----
    if not addrs and cached:
        return jsonify({"addrs": cached[:limit], "source": "cache", "error": error})

    return jsonify({"addrs": addrs[:limit], "source": source if addrs else "error", "error": error})


def main():
    app.run("0.0.0.0", port=8080, debug=False, threaded=False)


if __name__ == "__main__":
    main()
