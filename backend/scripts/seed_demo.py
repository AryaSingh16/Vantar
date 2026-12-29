"""
Demo seed script for Fusion Bridge.
Inserts a self-consistent set of demo data directly into the database.
Safe to re-run — uses INSERT ... ON CONFLICT DO NOTHING for idempotency.

Usage:
    python -m scripts.seed_demo

Environment variables (auto-read from .env / docker env):
    DATABASE_URL  (default: postgresql+asyncpg://fusion:fusion@localhost:5432/fusionbridge)
"""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://fusion:fusion@localhost:5432/fusionbridge"
)

NOW = datetime.now(timezone.utc)


def ts(minutes_ago: int = 0) -> datetime:
    return NOW - timedelta(minutes=minutes_ago)


def uid() -> str:
    return str(uuid.uuid4())


DEMO_MARKER = "demo-seed-v1"  # stored in metadata to detect re-runs


async def seed(db: AsyncSession):
    # -----------------------------------------------
    # Guard: skip if already seeded
    # -----------------------------------------------
    result = await db.execute(
        text("SELECT COUNT(*) FROM events WHERE source = :src"),
        {"src": DEMO_MARKER}
    )
    if result.scalar_one() > 0:
        print("Demo data already present. Skipping (re-run is idempotent).")
        return

    print("Seeding demo data...")

    # -----------------------------------------------
    # Entity IDs
    # -----------------------------------------------
    user_id   = "demo-user-001"
    device_id = "demo-device-001"
    ip_addr   = "185.220.101.50"   # known Tor exit node range
    session_id = uid()
    account_id = "demo-account-001"
    bene_id    = "demo-bene-001"

    # -----------------------------------------------
    # Events (raw inserts to bypass Kafka/worker)
    # -----------------------------------------------
    events = [
        # 1. Reconnaissance — DGA DNS query
        dict(
            event_id=uid(), timestamp=ts(90), event_type="DNS", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, device_id=device_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.75, severity="HIGH", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"query_domain": "xn--abc-abc.ru", "is_dga_domain": True, "threat_category": "malware"},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 2. Failed auth x3
        dict(
            event_id=uid(), timestamp=ts(85), event_type="AUTHENTICATION", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, device_id=device_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.65, severity="HIGH", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"success": False, "mfa_used": False, "auth_method": "password", "failure_reason": "bad_credentials"},
            metadata_={"seed": DEMO_MARKER}
        ),
        dict(
            event_id=uid(), timestamp=ts(83), event_type="AUTHENTICATION", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, device_id=device_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.70, severity="HIGH", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"success": False, "mfa_used": False, "auth_method": "password", "failure_reason": "bad_credentials"},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 3. Successful auth from attacker IP (no MFA)
        dict(
            event_id=uid(), timestamp=ts(80), event_type="AUTHENTICATION", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, device_id=device_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.85, severity="CRITICAL", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"success": True, "mfa_used": False, "auth_method": "password"},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 4. New device enrolled
        dict(
            event_id=uid(), timestamp=ts(78), event_type="DEVICE", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, device_id="attacker-device-002",
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.80, severity="HIGH", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"is_new_device": True, "is_known_device": False, "device_type": "mobile", "os": "Android"},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 5. Account profile change (email changed)
        dict(
            event_id=uid(), timestamp=ts(75), event_type="ACCOUNT", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, account_id=account_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.70, severity="HIGH", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"action": "email_change", "old_value_hash": "abc", "new_value_hash": "xyz"},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 6. Beneficiary created
        dict(
            event_id=uid(), timestamp=ts(60), event_type="BENEFICIARY", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, account_id=account_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.90, severity="CRITICAL", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"action": "created", "beneficiary_name": "Shadow Corp LLC",
                     "beneficiary_account": bene_id, "beneficiary_bank": "UNKNOWN",
                     "beneficiary_country": "CY", "is_first_payment": True},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 7. Large international wire transfer
        dict(
            event_id=uid(), timestamp=ts(55), event_type="TRANSACTION", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, account_id=account_id,
            ip_address=ip_addr, geo_country="RU", geo_city="Moscow",
            geo_latitude=55.7558, geo_longitude=37.6176,
            risk_signal=0.97, severity="CRITICAL", is_attack=True,
            attack_scenario_id="ato-demo-001",
            details={"transaction_type": "wire", "amount": 47500.00, "currency": "USD",
                     "beneficiary_id": bene_id, "beneficiary_name": "Shadow Corp LLC",
                     "is_international": True, "is_new_beneficiary": True, "channel": "online"},
            metadata_={"seed": DEMO_MARKER}
        ),
        # 8. Endpoint — suspicious process (separate cyber incident)
        dict(
            event_id=uid(), timestamp=ts(30), event_type="ENDPOINT", source=DEMO_MARKER,
            schema_version="1.0", user_id=user_id, device_id=device_id,
            ip_address="10.0.0.55", geo_country="US", geo_city="New York",
            geo_latitude=40.7128, geo_longitude=-74.0060,
            risk_signal=0.80, severity="HIGH", is_attack=True,
            attack_scenario_id="malware-demo-002",
            details={"hostname": "CORP-PC-042", "process_name": "powershell.exe",
                     "process_hash": "abc123", "is_suspicious_process": True,
                     "command_line": "powershell -enc JAB..."},
            metadata_={"seed": DEMO_MARKER}
        ),
    ]

    # Bulk-insert events
    for e in events:
        await db.execute(
            text("""
                INSERT INTO events
                  (event_id, timestamp, event_type, source, schema_version,
                   user_id, device_id, account_id, session_id, ip_address,
                   geo_latitude, geo_longitude, geo_country, geo_city,
                   risk_signal, severity, details, metadata, is_attack, attack_scenario_id)
                VALUES
                  (:event_id, :timestamp, :event_type, :source, :schema_version,
                   :user_id, :device_id, :account_id, :session_id, :ip_address,
                   :geo_latitude, :geo_longitude, :geo_country, :geo_city,
                   :risk_signal, :severity, CAST(:details AS JSONB), CAST(:metadata_ AS JSONB),
                   :is_attack, :attack_scenario_id)
                ON CONFLICT (event_id) DO NOTHING
            """),
            {
                "event_id": e["event_id"],
                "timestamp": e["timestamp"],
                "event_type": e["event_type"],
                "source": e["source"],
                "schema_version": e["schema_version"],
                "user_id": e.get("user_id"),
                "device_id": e.get("device_id"),
                "account_id": e.get("account_id"),
                "session_id": e.get("session_id"),
                "ip_address": e.get("ip_address"),
                "geo_latitude": e.get("geo_latitude"),
                "geo_longitude": e.get("geo_longitude"),
                "geo_country": e.get("geo_country"),
                "geo_city": e.get("geo_city"),
                "risk_signal": e.get("risk_signal"),
                "severity": e.get("severity"),
                "details": __import__("json").dumps(e.get("details", {})),
                "metadata_": __import__("json").dumps(e.get("metadata_", {})),
                "is_attack": e.get("is_attack", False),
                "attack_scenario_id": e.get("attack_scenario_id"),
            }
        )

    # -----------------------------------------------
    # Entities
    # -----------------------------------------------
    entity_rows = [
        ("USER",       user_id,            ts(120), ts(55),  0.92, 8),
        ("DEVICE",     device_id,          ts(120), ts(30),  0.72, 5),
        ("IP_ADDRESS", ip_addr,            ts(90),  ts(55),  0.95, 7),
        ("ACCOUNT",    account_id,         ts(90),  ts(55),  0.90, 3),
        ("BENEFICIARY",bene_id,            ts(60),  ts(55),  0.88, 1),
        ("DEVICE",     "attacker-device-002", ts(78), ts(78), 0.85, 1),
    ]
    entity_ids = {}
    for etype, evalue, first_seen, last_seen, risk, count in entity_rows:
        r = await db.execute(
            text("""
                INSERT INTO entities (entity_type, entity_value, first_seen, last_seen, risk_score, event_count, metadata)
                VALUES (:et, :ev, :fs, :ls, :rs, :ec, CAST('{}' AS JSONB))
                ON CONFLICT (entity_type, entity_value) DO UPDATE SET last_seen=EXCLUDED.last_seen, risk_score=GREATEST(entities.risk_score, EXCLUDED.risk_score), event_count=entities.event_count+EXCLUDED.event_count
                RETURNING id
            """),
            {"et": etype, "ev": evalue, "fs": first_seen, "ls": last_seen, "rs": risk, "ec": count}
        )
        entity_ids[(etype, evalue)] = r.scalar_one()

    user_eid   = entity_ids[("USER",       user_id)]
    device_eid = entity_ids[("DEVICE",     device_id)]
    ip_eid     = entity_ids[("IP_ADDRESS", ip_addr)]
    account_eid= entity_ids[("ACCOUNT",    account_id)]
    bene_eid   = entity_ids[("BENEFICIARY",bene_id)]

    # -----------------------------------------------
    # Entity Relationships
    # -----------------------------------------------
    rels = [
        (user_eid,   device_eid,  "USER_OWNS_DEVICE"),
        (user_eid,   ip_eid,      "USER_OWNS_IP_ADDRESS"),
        (user_eid,   account_eid, "USER_OWNS_ACCOUNT"),
        (account_eid,bene_eid,    "ACCOUNT_TRANSACTED_WITH_BENEFICIARY"),
    ]
    for src, tgt, rtype in rels:
        await db.execute(
            text("""
                INSERT INTO entity_relationships (source_entity_id, target_entity_id, relationship_type, first_seen, last_seen, strength, event_count)
                VALUES (:s, :t, :r, :fs, :ls, 1.0, 1)
                ON CONFLICT (source_entity_id, target_entity_id, relationship_type) DO NOTHING
            """),
            {"s": src, "t": tgt, "r": rtype, "fs": ts(90), "ls": ts(55)}
        )

    # -----------------------------------------------
    # Attack Chain
    # -----------------------------------------------
    chain_id = "demo-chain-ato-001"
    r = await db.execute(
        text("""
            INSERT INTO attack_chains (chain_id, status, severity, risk_score, started_at, detected_at, summary, entity_ids, metadata)
            VALUES (:cid, 'ACTIVE', 'CRITICAL', 0.95, :started, :detected,
                    'Account Takeover leading to Unauthorized Wire Transfer of $47,500',
                    CAST(:eids AS JSONB), CAST('{}' AS JSONB))
            ON CONFLICT (chain_id) DO NOTHING
            RETURNING id
        """),
        {
            "cid": chain_id,
            "started": ts(90),
            "detected": ts(55),
            "eids": __import__("json").dumps([user_eid, device_eid, ip_eid, account_eid, bene_eid])
        }
    )
    chain_db_id = r.scalar_one_or_none()

    if chain_db_id:
        await db.execute(text("DELETE FROM attack_chain_events WHERE attack_chain_id = :cid"), {"cid": chain_db_id})
        for idx, e in enumerate(events):
            if e["event_type"] != "ENDPOINT":
                await db.execute(
                    text("""
                        INSERT INTO attack_chain_events (attack_chain_id, event_id, sequence_order, contribution_score)
                        VALUES (:cid, :eid, :seq, 0.1)
                    """),
                    {"cid": chain_db_id, "eid": e["event_id"], "seq": idx}
                )

    r_malware = await db.execute(
        text("""
            INSERT INTO attack_chains (chain_id, status, severity, risk_score, started_at, detected_at, summary, entity_ids, metadata)
            VALUES (:cid, 'ACTIVE', 'HIGH', 0.80, :started, :detected,
                    'Suspicious PowerShell Execution on CORP-PC-042',
                    CAST(:eids AS JSONB), CAST('{}' AS JSONB))
            ON CONFLICT (chain_id) DO NOTHING
            RETURNING id
        """),
        {
            "cid": "demo-chain-malware-002",
            "started": ts(15),
            "detected": ts(14),
            "eids": __import__("json").dumps([user_eid, device_eid])
        }
    )
    chain_malware_db_id = r_malware.scalar_one_or_none()
    if not chain_malware_db_id:
        r_malware = await db.execute(text("SELECT id FROM attack_chains WHERE chain_id = 'demo-chain-malware-002'"))
        chain_malware_db_id = r_malware.scalar_one()

    # Link endpoint event to malware chain
    await db.execute(text("DELETE FROM attack_chain_events WHERE attack_chain_id = :cid"), {"cid": chain_malware_db_id})
    endpoint_event = next((e for e in events if e["event_type"] == "ENDPOINT"), None)
    if endpoint_event:
        await db.execute(
            text("""
                INSERT INTO attack_chain_events (attack_chain_id, event_id, sequence_order, contribution_score)
                VALUES (:cid, :eid, 0, 0.9)
            """),
            {"cid": chain_malware_db_id, "eid": endpoint_event["event_id"]}
        )

    # -----------------------------------------------
    # Alert
    # -----------------------------------------------
    alert_id = "demo-alert-001"
    r2 = await db.execute(
        text("""
            INSERT INTO alerts (alert_id, attack_chain_id, severity, status, title, description, entity_ids, risk_score, event_count)
            VALUES (:aid, :acid, 'CRITICAL', 'NEW',
                    'Account Takeover + $47,500 Wire Transfer Detected',
                    'Attacker authenticated from Tor IP, changed email, created beneficiary, and wired $47,500 within 35 minutes.',
                    CAST(:eids AS JSONB), 0.95, 7)
            ON CONFLICT (alert_id) DO NOTHING
            RETURNING id
        """),
        {
            "aid": alert_id,
            "acid": chain_db_id,
            "eids": __import__("json").dumps([user_eid, ip_eid, account_eid])
        }
    )
    alert_db_id = r2.scalar_one_or_none()

    # Second alert — endpoint/malware
    r3 = await db.execute(
        text("""
            INSERT INTO alerts (alert_id, attack_chain_id, severity, status, title, description, entity_ids, risk_score, event_count)
            VALUES (:aid, :cid, 'HIGH', 'NEW',
                    'Suspicious PowerShell Execution on CORP-PC-042',
                    'Encoded PowerShell command executed, likely loader stage.',
                    CAST(:eids AS JSONB), 0.80, 1)
            ON CONFLICT (alert_id) DO UPDATE SET attack_chain_id = :cid
            RETURNING id
        """),
        {
            "aid": "demo-alert-002",
            "cid": chain_malware_db_id,
            "eids": __import__("json").dumps([user_eid, device_eid])
        }
    )
    alert2_db_id = r3.scalar_one_or_none()

    # -----------------------------------------------
    # Investigation
    # -----------------------------------------------
    await db.execute(
        text("""
            INSERT INTO investigations (investigation_id, alert_id, status, severity, title, notes)
            VALUES (:iid, :aid, 'IN_PROGRESS', 'CRITICAL',
                    'ATO + Wire Fraud Investigation — demo-user-001',
                    'Priority investigation. User authenticated from Tor exit node. Wire transfer of $47,500 to new overseas beneficiary. Escalated to fraud team.')
            ON CONFLICT (investigation_id) DO NOTHING
        """),
        {"iid": "demo-inv-001", "aid": alert_db_id}
    )

    # -----------------------------------------------
    # Risk Scores
    # -----------------------------------------------
    for eid, etype, cyber, identity, txn, temporal, fusion in [
        (user_eid,    "USER",        0.75, 0.90, 0.95, 0.80, 0.92),
        (ip_eid,      "IP_ADDRESS",  0.90, 0.00, 0.00, 0.60, 0.75),
        (account_eid, "ACCOUNT",     0.00, 0.70, 0.95, 0.60, 0.85),
    ]:
        await db.execute(
            text("""
                INSERT INTO risk_scores (entity_id, entity_type, risk_level, cyber_score, identity_score, transaction_score, temporal_score, fusion_score, contributors)
                VALUES (:eid, :etype,
                        CASE WHEN :fusion >= 0.9 THEN 'CRITICAL' WHEN :fusion >= 0.7 THEN 'HIGH' WHEN :fusion >= 0.5 THEN 'MEDIUM' ELSE 'LOW' END,
                        :cyber, :identity, :txn, :temporal, :fusion,
                        CAST(:contributors AS JSONB))
                ON CONFLICT DO NOTHING
            """),
            {
                "eid": eid, "etype": etype,
                "cyber": cyber, "identity": identity, "txn": txn,
                "temporal": temporal, "fusion": fusion,
                "contributors": __import__("json").dumps([
                    {"signal_name": "demo_seed", "contribution": fusion, "description": "Demo seeded risk score"}
                ])
            }
        )

    await db.commit()
    print("✅ Demo seed complete:")
    print("   - 9 events (DNS, AUTH x3, DEVICE, ACCOUNT, BENEFICIARY, TRANSACTION, ENDPOINT)")
    print("   - 6 entities with relationships")
    print("   - 1 attack chain (CRITICAL)")
    print("   - 2 alerts (CRITICAL + HIGH)")
    print("   - 1 investigation (IN_PROGRESS)")
    print("   - 3 risk scores")


async def main():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        await seed(session)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
