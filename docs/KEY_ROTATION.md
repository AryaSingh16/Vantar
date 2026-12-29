# MultiFernet Key Rotation Guide

This document describes the key-rotation operational procedure for Vantar's field-level encryption (PII at rest, such as analyst/user email addresses).

---

## 1. Architecture: Cryptographic MultiFernet

Vantar utilizes `cryptography.fernet.MultiFernet`.
`MultiFernet` accepts a list of Fernet instances:
- **Writes / New Encryption**: Always performed with the **first key** in the list (`keys[0]`, the active primary key).
- **Reads / Decryption**: Attempts decryption using each key in the list sequentially until successful.

This enables zero-downtime key rotation without needing to decrypt and re-encrypt the entire database in a single blocking maintenance window.

---

## 2. Key Format & Configuration

Keys are stored in the `FIELD_ENCRYPTION_KEYS` environment variable as a comma-separated list of Base64-encoded 32-byte Fernet keys:

```bash
FIELD_ENCRYPTION_KEYS="<NEW_PRIMARY_KEY>,<PREVIOUS_KEY_1>,<PREVIOUS_KEY_2>"
```

Generate a new Fernet key via OpenSSL or Python:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

## 3. Step-by-Step Rotation Runbook

### Phase 1: Deploy New Key (Active Write Key)
1. Generate the new key:
   ```bash
   NEW_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
   ```
2. Prepend `NEW_KEY` to `FIELD_ENCRYPTION_KEYS` in your secrets manager (`.env` or Docker env):
   ```bash
   FIELD_ENCRYPTION_KEYS="$NEW_KEY,$OLD_KEY"
   ```
3. Restart or reload API and worker containers:
   ```bash
   docker compose up -d api worker
   ```
4. **Result**: All new writes/updates are encrypted with `NEW_KEY`. All existing records encrypted with `OLD_KEY` remain readable.

### Phase 2: Batch Re-encryption of Legacy Records
Execute the maintenance rotation script to re-encrypt records currently stored with older keys:
```bash
docker compose exec api python -m scripts.rotate_encryption_keys
```
*The script iterates over user records, decrypts the email using `MultiFernet`, and updates `user.email = user.email`, which triggers encryption under `NEW_KEY`.*

### Phase 3: Retire Old Key
Once all database records are verified to use the new key:
1. Remove `OLD_KEY` from `FIELD_ENCRYPTION_KEYS`:
   ```bash
   FIELD_ENCRYPTION_KEYS="$NEW_KEY"
   ```
2. Restart API and worker containers.
3. Archive `OLD_KEY` in the cold key archive according to your bank's key retention policy.
