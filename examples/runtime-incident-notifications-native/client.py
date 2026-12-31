"""Private fixture HTTP client; raw errors never emitted. Claim tokens remain in memory."""
import http.client,json,sys
def main():
    x=json.load(sys.stdin)
    try:
        assert x["route"] in ("poll","escalate","claim","receive","finish","ack","history")
        conn=http.client.HTTPConnection(x["server"],5678,timeout=15)
        headers={"Content-Type":"application/json"}
        if x.get("header",True):headers["X-Fixture-Internal"]=x["secret"]
        try:
            conn.request("POST","/webhook/fixture-notice-"+x["route"],json.dumps(x["payload"]).encode(),headers)
            r=conn.getresponse();raw=r.read(16385);result=None
            if r.status==200 and len(raw)<=16384:
                body=json.loads(raw)
                if isinstance(body,dict) and set(body)=={"result"} and isinstance(body["result"],dict):result=body["result"]
            print(json.dumps({"http":r.status,"result":result}))
        finally:conn.close()
    except Exception:print(json.dumps({"http":0,"result":None}))
if __name__=="__main__":main()
