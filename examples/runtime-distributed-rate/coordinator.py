"""Fixture-only local Docker PostgreSQL client; never accepts an external endpoint."""
import os,re,sqlite3,subprocess
class PostgresRateStore:
    def __init__(self,container,password):
        if not re.fullmatch(r"distributed-rate-[0-9a-f]{12}",container):raise ValueError("fixture container required")
        self.container=container;self.password=password
    def query(self,sql):
        return subprocess.run(["docker","exec","-i","-e","PGPASSWORD","-e","PGOPTIONS","-e","PGCONNECT_TIMEOUT",self.container,
            "psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_rate","-d","postgres"],
            input=sql.encode(),capture_output=True,timeout=8,
            env={**os.environ,"PGPASSWORD":self.password,"PGOPTIONS":"-c statement_timeout=2500","PGCONNECT_TIMEOUT":"2"})
    def admit(self,source):
        if source not in ("crm","seo","support"):raise ValueError("unknown scope")
        try:
            # Source is selected from a fixed allow-list, never constructed from arbitrary text.
            r=self.query("SELECT rate_lab.admit('"+source+"');")
            out=r.stdout.decode().strip()
            if r.returncode or not re.fullmatch(r"(?:[0-9]|10)",out):raise sqlite3.OperationalError("rate coordinator unavailable")
            return int(out)
        except (OSError,UnicodeError,subprocess.SubprocessError):
            raise sqlite3.OperationalError("rate coordinator unavailable") from None
