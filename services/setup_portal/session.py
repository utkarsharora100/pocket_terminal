"""Small, thread-safe pairing state machine; no browser framework."""
import hmac
import secrets
import threading
import time

class PairingSession:
    def __init__(self,ttl=600,code=None):
        self.code=code or f"{secrets.randbelow(100000000):08d}"
        self.expires=time.monotonic()+ttl
        self.cookie=""
        self.csrf=""
        self.pair_nonce=secrets.token_urlsafe(32)
        self.attempts=0
        self.closed=False
        self.saving=False
        self.lock=threading.RLock()

    @property
    def done(self):
        with self.lock:return self.closed or time.monotonic()>=self.expires

    def remaining_seconds(self):
        with self.lock:
            return 0 if self.done else max(1, int(self.expires-time.monotonic()))

    def valid_pair_nonce(self,nonce):
        with self.lock:
            return not self.done and hmac.compare_digest(nonce.encode(),self.pair_nonce.encode())

    def pair(self,code):
        with self.lock:
            if self.done or self.saving:return None
            if not hmac.compare_digest(code.encode(),self.code.encode()):
                self.attempts+=1
                if self.attempts>=5:self.closed=True
                return None
            self.cookie=secrets.token_urlsafe(32)
            self.csrf=secrets.token_urlsafe(32)
            return self.cookie

    def authorized(self,cookie,csrf=None):
        with self.lock:
            return not self.done and bool(self.cookie) and hmac.compare_digest(cookie.encode(),self.cookie.encode()) and (
                csrf is None or hmac.compare_digest(csrf.encode(),self.csrf.encode()))

    def claim_save(self,cookie,csrf):
        with self.lock:
            if self.saving or not self.authorized(cookie,csrf):return False
            self.saving=True
            return True

    def release_save(self,success):
        with self.lock:
            self.saving=False
            if success:self.closed=True
