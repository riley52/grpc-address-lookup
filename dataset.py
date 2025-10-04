# dataset.py
import os
import csv
import gzip
import grpc
from concurrent import futures

import dataset_pb2
import dataset_pb2_grpc


def _normalize_zip(val):
    """Extract first 5 digits from a ZIP-like field."""
    if val is None:
        return None
    s = str(val)
    digits = "".join(ch for ch in s if ch.isdigit())
    if len(digits) >= 5:
        return int(digits[:5])
    return None


def _find_key(fieldmap_lower, candidates):
    """Return the *original* header name matching any lowercase candidate."""
    for cand in candidates:
        if cand in fieldmap_lower:
            return fieldmap_lower[cand]  # original-cased header
    return None


def load_addresses(path="addresses.csv.gz"):
    """
    Returns dict[int zip] -> sorted list[str addresses].
    Tries to detect common header names for ZIP and Address.
    """
    zip_to_addrs = {}

    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return {}

        # map lower->original
        lower_to_orig = {h.lower(): h for h in reader.fieldnames}

        zip_key = _find_key(
            lower_to_orig,
            ["zip", "zipcode", "zip_code", "zip5", "postalcode", "postal_code"],
        )
        addr_key = _find_key(
            lower_to_orig,
            ["address", "full_address", "fulladdress", "fulladdr", "site_address", "street_address"],
        )

        # fallback components if needed
        hn_keys   = ["house_nbr", "house_no", "house_number", "housenum", "addr_hnbr", "addrnum", "number"]
        pre_keys  = ["predir", "prefix_dir", "pre_dir"]
        st_keys   = ["street", "st_name", "streetname", "stname", "name"]
        typ_keys  = ["st_type", "type", "suffix", "sttype"]
        unit_keys = ["unit", "apt", "apartment", "unit_no", "unit_num"]

        def _first_present(keys, row):
            for k in keys:
                orig = lower_to_orig.get(k)
                if orig and row.get(orig):
                    return str(row[orig]).strip()
            return None

        for row in reader:
            z = None
            if zip_key and row.get(zip_key):
                z = _normalize_zip(row.get(zip_key))
            if z is None:
                continue  # skip rows without a valid ZIP

            if addr_key and row.get(addr_key):
                addr = str(row[addr_key]).strip()
            else:
                # assemble a reasonable address string if no single address column
                parts = []
                hn   = _first_present(hn_keys, row)
                pre  = _first_present(pre_keys, row)
                st   = _first_present(st_keys, row)
                typ  = _first_present(typ_keys, row)
                unit = _first_present(unit_keys, row)

                if hn:  parts.append(hn)
                if pre: parts.append(pre)
                if st:  parts.append(st)
                if typ: parts.append(typ)
                if unit: parts.append(f"Unit {unit}")

                addr = " ".join(p for p in parts if p)
                if not addr:
                    continue  # no usable address fields, skip

            zip_to_addrs.setdefault(z, []).append(addr)

    # ensure alphanumeric ascending sort
    for z in zip_to_addrs:
        zip_to_addrs[z] = sorted(zip_to_addrs[z])

    return zip_to_addrs


class PropertyLookupServicer(dataset_pb2_grpc.PropertyLookupServicer):
    def __init__(self, data):
        self.data = data

    def LookupByZip(self, request, context):
        zip_code = int(request.zip)
        limit = max(0, int(request.limit))
        addrs = self.data.get(zip_code, [])
        return dataset_pb2.LookupResp(addrs=addrs[:limit] if limit > 0 else [])


def serve():
    data_path = os.environ.get("DATASET_PATH", "addresses.csv.gz")
    data = load_addresses(data_path)

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=1),
        options=[("grpc.so_reuseport", 0)],
    )
    dataset_pb2_grpc.add_PropertyLookupServicer_to_server(
        PropertyLookupServicer(data), server
    )
    server.add_insecure_port("0.0.0.0:5000")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
