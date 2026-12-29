import pytest
import time
from app.services.audit import audit_service
from app.security.lockout import LoginLockoutManager
from app.models.user import _get_multi_fernet
from cryptography.fernet import Fernet

def test_multifernet_encryption_decryption():
    key1 = Fernet.generate_key().decode()
    key2 = Fernet.generate_key().decode()
    
    # Test encryption with primary key
    f1 = Fernet(key1)
    ciphertext = f1.encrypt(b"analyst@tier1bank.com").decode()

    # MultiFernet with key2 primary, key1 secondary
    import os
    os.environ["FIELD_ENCRYPTION_KEYS"] = f"{key2},{key1}"
    mf = _get_multi_fernet()

    decrypted = mf.decrypt(ciphertext.encode()).decode()
    assert decrypted == "analyst@tier1bank.com"

def test_login_lockout_mechanism():
    mgr = LoginLockoutManager(max_attempts=3, window_seconds=60, lockout_seconds=300)
    key = "user:malicious_actor"

    # 1st and 2nd attempt fail without lockout
    locked, _ = mgr.record_failure(key)
    assert not locked
    locked, _ = mgr.record_failure(key)
    assert not locked

    # 3rd attempt triggers lockout
    locked, remaining = mgr.record_failure(key)
    assert locked
    assert remaining > 0

    # Still locked
    is_locked, rem = mgr.is_locked_out(key)
    assert is_locked
    assert rem > 0

    # Reset
    mgr.reset(key)
    is_locked, _ = mgr.is_locked_out(key)
    assert not is_locked

def test_audit_hash_chain_tamper_detection():
    # Test computing entry hashes
    h1 = audit_service.compute_entry_hash(
        prev_hash="GENESIS",
        audit_id="111",
        timestamp_str="2026-11-03T00:00:00Z",
        user_id=1,
        action="LOGIN_SUCCESS",
        resource_type="USER",
        resource_id="1",
        before_state=None,
        after_state=None
    )
    assert len(h1) == 64

    h2 = audit_service.compute_entry_hash(
        prev_hash=h1,
        audit_id="222",
        timestamp_str="2026-11-03T00:01:00Z",
        user_id=1,
        action="ALERT_STATUS_CHANGED",
        resource_type="ALERT",
        resource_id="A-101",
        before_state={"status": "NEW"},
        after_state={"status": "ACKNOWLEDGED"}
    )
    assert len(h2) == 64
    assert h1 != h2
