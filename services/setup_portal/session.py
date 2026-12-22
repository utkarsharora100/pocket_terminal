"""Small, thread-safe pairing state machine; no browser framework."""
import hmac
import secrets
import threading
import time

# Pairing still expires ten minutes after launch. Only an already paired
# SSH login operation may extend the authenticated session.
REMOTE_LOGIN_SECONDS = 30 * 60
REMOTE_SETUP_SECONDS = REMOTE_LOGIN_SECONDS + 5 * 60

class PairingSession:
    def __init__(self,ttl=600,code=None):
        self.code=code or f"{secrets.randbelow(100000000):08d}"
        self.expires=time.monotonic()+ttl
        self.pair_expires=self.expires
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

    @property
    def pairing_expired(self):
        with self.lock:return time.monotonic()>=self.pair_expires

    def extend_remote(self):
        """Extend only an authenticated operation already holding the save claim."""
        with self.lock:
            if not self.saving or not self.cookie or self.done:
                raise ValueError("No authenticated setup operation.")
            self.expires=max(self.expires,time.monotonic()+REMOTE_SETUP_SECONDS)

    def valid_pair_nonce(self,nonce):
        with self.lock:
            return not self.done and not self.pairing_expired and hmac.compare_digest(nonce.encode(),self.pair_nonce.encode())

    def pair(self,code):
        with self.lock:
            if self.done or self.saving or self.pairing_expired:return None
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
