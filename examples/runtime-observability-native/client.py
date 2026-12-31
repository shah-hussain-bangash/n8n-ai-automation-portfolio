"""One private native request; retain successful aggregate responses only."""
import http.client,json,sys
def main():
    x=json.load(sys.stdin)
    try:
        assert x["role"] in ("reporter","monitor")
        conn=http.client.HTTPConnection(x["server"],5678,timeout=15)
        headers={"Content-Type":"application/json"}
        if x.get("header",True):headers["X-Fixture-Internal"]=x["secret"]
        try:
            conn.request("POST","/webhook/fixture-ops-"+x["role"],json.dumps(x["payload"]).encode(),headers)
            r=conn.getresponse();raw=r.read(8193)
            result=None
            if r.status==200 and len(raw)<=8192:
                body=json.loads(raw)
                if isinstance(body,dict) and set(body)=={"result"} and isinstance(body["result"],dict):result=body["result"]
            print(json.dumps({"http":r.status,"result":result}))
        finally:conn.close()
    except Exception:print(json.dumps({"http":0,"result":None}))
if __name__=="__main__":main()
