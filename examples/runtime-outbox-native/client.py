"""One private HTTP request in the disposable network; only sanitized output."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime-webhook-native"))
from connected import NativeForwarder
def main():
    x=json.load(sys.stdin)
    try:
        status,body=NativeForwarder(x["server"],x["secret"]).request(x["payload"],header=x.get("header",True),wrong=x.get("wrong",False))
        result=body.get("result") if isinstance(body,dict) else None
        # Never expose a lease token, secret, raw response or error body.
        keys={"status","source","eventId","bodySha256"}
        print(json.dumps({"http":status,"result":result if isinstance(result,dict) and set(result)==keys else None}))
    except Exception:
        print(json.dumps({"http":0,"result":None}))
if __name__=="__main__":main()
