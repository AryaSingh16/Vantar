from __future__ import annotations

import time
from typing import Dict, List, Tuple
from collections import defaultdict

class LoginLockoutManager:
    """In-memory rate limiting and account lockout tracker for authentication attempts."""
    def __init__(self, max_attempts: int = 5, window_seconds: int = 300, lockout_seconds: int = 900):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.lockout_seconds = lockout_seconds
        self._failures: Dict[str, List[float]] = defaultdict(list)
        self._lockouts: Dict[str, float] = {}

    def is_locked_out(self, key: str) -> Tuple[bool, int]:
        """Check if an identifier (username or IP) is currently locked out."""
        now = time.time()
        locked_until = self._lockouts.get(key)
        if locked_until and locked_until > now:
            remaining = int(locked_until - now)
            return True, remaining
        elif locked_until:
            # Lockout expired
            del self._lockouts[key]
            self._failures[key] = []
        return False, 0

    def record_failure(self, key: str) -> Tuple[bool, int]:
        """Record a failed attempt. Triggers lockout if threshold is exceeded."""
        now = time.time()
        # Clean older attempts outside window
        recent = [t for t in self._failures[key] if now - t <= self.window_seconds]
        recent.append(now)
        self._failures[key] = recent

        if len(recent) >= self.max_attempts:
            locked_until = now + self.lockout_seconds
            self._lockouts[key] = locked_until
            return True, self.lockout_seconds
        return False, 0

    def reset(self, key: str) -> None:
        """Reset failed attempts on successful login."""
        self._failures.pop(key, None)
        self._lockouts.pop(key, None)

login_lockout = LoginLockoutManager()
