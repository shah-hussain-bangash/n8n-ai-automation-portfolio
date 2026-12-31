"""Fixture-only combined rate and receipt transaction, never forwards or dispatches."""
import re,sqlite3,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ("runtime-webhook-ingress","runtime-rate-limit","runtime-distributed-rate")]
from limiter import LimitedHandler,LimitedServer
from coordinator import PostgresRateStore

class PostgresReceiptStore(PostgresRateStore):
    def receive(self,source,event_id,digest):
        if source not in ("crm","seo","support") or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",event_id) or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ValueError("invalid receipt metadata")
        try:
            # Each argument has a fixed allow-list; no arbitrary SQL inputs.
            result=self.query("SELECT rate_lab.receive('"+source+"','"+event_id+"','"+digest+"');")
            out=result.stdout.decode().strip()
            if result.returncode or not re.fullmatch(r"accepted|duplicate|conflict|capacity|throttle:(?:[1-9]|10)",out):
                raise sqlite3.OperationalError("coordinator unavailable")
            return out
        except (OSError,UnicodeError,subprocess.SubprocessError):
            raise sqlite3.OperationalError("coordinator unavailable") from None

class AtomicHandler(LimitedHandler):
    def receive(self,source,event_id,digest,now):
        try:outcome=self.server.store.receive(source,event_id,digest)
        except (sqlite3.Error,ValueError):return self.response(503,"receipt_store_unavailable")
        if outcome.startswith("throttle:"):
            self.retry_after=int(outcome.split(":")[1])
            return self.response(429,"rate_limited")
        if outcome in ("duplicate","conflict"):return self.response(409,"event_already_received")
        if outcome=="capacity":return self.response(503,"receipt_store_capacity")
        if outcome=="accepted":return self.response(202,"fixture_received")
        return self.response(503,"receipt_store_unavailable")

class AtomicServer(LimitedServer):
    def __init__(self,store,keys,clock,slots=16):
        super().__init__(store,keys,None,clock,slots)
        self.RequestHandlerClass=AtomicHandler
