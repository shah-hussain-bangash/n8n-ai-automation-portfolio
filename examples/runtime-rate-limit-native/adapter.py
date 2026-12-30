"""Compose the already tested limiter and native forwarding adapter in the private lab."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runtime-webhook-ingress"),str(ROOT/"runtime-rate-limit"),str(ROOT/"runtime-webhook-native")]
from limiter import LimitedServer,LimitedHandler,RateStore
from connected import ConnectedHandler,DeliveryStore,NativeForwarder

class RateConnectedHandler(LimitedHandler,ConnectedHandler):
    """Limiter receive calls ConnectedHandler.receive only on admission."""

class RateConnectedServer(LimitedServer):
    def __init__(self,store,keys,rate,forwarder,clock,slots=4):
        super().__init__(store,keys,rate,clock,slots)
        self.forwarder=forwarder
        self.RequestHandlerClass=RateConnectedHandler
