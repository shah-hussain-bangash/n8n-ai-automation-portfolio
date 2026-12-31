"""Disposable local PostgreSQL worker adapter; no external API or automatic scheduler."""
import json,os,re,subprocess,uuid
class FixtureWorker:
    def __init__(self,container,password):
        if not re.fullmatch(r"distributed-rate-[0-9a-f]{12}",container):raise ValueError("fixture container required")
        self.container=container;self.password=password
    def query(self,sql):
        return subprocess.run(["docker","exec","-i","-e","PGPASSWORD","-e","PGOPTIONS","-e","PGCONNECT_TIMEOUT",self.container,
            "psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_worker","-d","postgres"],
            input=sql.encode(),capture_output=True,timeout=8,
            env={**os.environ,"PGPASSWORD":self.password,"PGOPTIONS":"-c statement_timeout=2500","PGCONNECT_TIMEOUT":"2"})
    def scalar(self,sql):
        r=self.query(sql)
        if r.returncode:raise RuntimeError("worker database unavailable")
        return r.stdout.decode().strip()
    def claim(self):
        out=self.scalar("SELECT rate_lab.claim();")
        if not out:return None
        job=json.loads(out)
        if set(job)!={"source","eventId","digest","attempt","leaseUntil","token"}:raise ValueError("invalid job")
        uuid.UUID(job["token"])
        return job
    def apply(self,job):
        token=str(uuid.UUID(job["token"]))
        return self.scalar("SELECT rate_lab.apply_fixture('"+token+"');")
    def finish(self,job,outcome):
        token=str(uuid.UUID(job["token"]))
        if outcome not in ("success","transient","permanent"):raise ValueError("invalid outcome")
        return self.scalar("SELECT rate_lab.finish('"+token+"','"+outcome+"');")
