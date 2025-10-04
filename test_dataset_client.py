# test_dataset_client.py
import sys
import grpc
import dataset_pb2
import dataset_pb2_grpc

def main():
    host = sys.argv[1] if len(sys.argv) > 1 else "localhost:5000"
    zip_code = int(sys.argv[2]) if len(sys.argv) > 2 else 53703
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 5

    with grpc.insecure_channel(host) as channel:
        stub = dataset_pb2_grpc.PropertyLookupStub(channel)
        resp = stub.LookupByZip(dataset_pb2.LookupReq(zip=zip_code, limit=limit))
        print(f"Got {len(resp.addrs)} addresses for {zip_code}:")
        for a in resp.addrs:
            print(a)

if __name__ == "__main__":
    main()
