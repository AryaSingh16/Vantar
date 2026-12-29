from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.audit import AuditLog

class AuditService:
    @staticmethod
    def compute_entry_hash(
        prev_hash: str,
        audit_id: str,
        timestamp_str: str,
        user_id: Optional[int],
        action: str,
        resource_type: str,
        resource_id: Optional[str],
        before_state: Optional[Dict[str, Any]],
        after_state: Optional[Dict[str, Any]],
    ) -> str:
        payload = (
            f"{prev_hash}|{audit_id}|{timestamp_str}|{user_id}|"
            f"{action}|{resource_type}|{resource_id}|"
            f"{json.dumps(before_state, sort_keys=True) if before_state else ''}|"
            f"{json.dumps(after_state, sort_keys=True) if after_state else ''}"
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    async def log_event(
        self,
        session: AsyncSession,
        action: str,
        resource_type: str,
        user_id: Optional[int] = None,
        resource_id: Optional[str] = None,
        before_state: Optional[Dict[str, Any]] = None,
        after_state: Optional[Dict[str, Any]] = None,
        reason: Optional[str] = None,
        ip_address: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> AuditLog:
        # Establish chain link with previous record
        latest_stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(1)
        res = await session.execute(latest_stmt)
        latest_log = res.scalar_one_or_none()

        prev_hash = latest_log.entry_hash if (latest_log and latest_log.entry_hash) else "GENESIS"
        audit_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        now_str = now.isoformat()

        entry_hash = self.compute_entry_hash(
            prev_hash=prev_hash,
            audit_id=audit_id,
            timestamp_str=now_str,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            before_state=before_state,
            after_state=after_state,
        )

        audit_entry = AuditLog(
            audit_id=audit_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            before_state=before_state,
            after_state=after_state,
            reason=reason,
            timestamp=now,
            ip_address=ip_address,
            correlation_id=correlation_id,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        session.add(audit_entry)
        await session.flush()
        return audit_entry

    async def verify_chain(self, session: AsyncSession) -> Dict[str, Any]:
        stmt = select(AuditLog).order_by(AuditLog.id.asc())
        res = await session.execute(stmt)
        logs = res.scalars().all()

        if not logs:
            return {
                "verified": True,
                "total_records": 0,
                "message": "Audit log chain is empty; no tamper events detected."
            }

        expected_prev = "GENESIS"
        for idx, entry in enumerate(logs):
            if idx == 0:
                if entry.prev_hash not in (None, "GENESIS"):
                    return {
                        "verified": False,
                        "tampered_at_id": entry.id,
                        "error": f"Genesis block broken: expected GENESIS, found {entry.prev_hash}",
                    }
            else:
                if entry.prev_hash != expected_prev:
                    return {
                        "verified": False,
                        "tampered_at_id": entry.id,
                        "error": f"Hash link broken at id {entry.id}: prev_hash does not match previous entry_hash",
                    }

            computed = self.compute_entry_hash(
                prev_hash=entry.prev_hash or "GENESIS",
                audit_id=entry.audit_id,
                timestamp_str=entry.timestamp.isoformat(),
                user_id=entry.user_id,
                action=entry.action,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                before_state=entry.before_state,
                after_state=entry.after_state,
            )
            if entry.entry_hash and computed != entry.entry_hash:
                return {
                    "verified": False,
                    "tampered_at_id": entry.id,
                    "error": f"Row hash mismatch at id {entry.id}: computed {computed} != stored {entry.entry_hash}",
                }
            expected_prev = entry.entry_hash or computed

        return {
            "verified": True,
            "total_records": len(logs),
            "latest_hash": logs[-1].entry_hash if logs else None,
            "message": "Cryptographic audit hash chain fully verified.",
        }

audit_service = AuditService()
