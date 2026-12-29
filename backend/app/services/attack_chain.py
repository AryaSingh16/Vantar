import uuid
import logging
from datetime import timedelta
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.event import Event
from app.models.entity import Entity
from app.models.attack_chain import AttackChain, AttackChainEvent
from app.schemas.common import AttackChainStatus, Severity

logger = logging.getLogger(__name__)

CHAIN_WINDOW = timedelta(minutes=120)

class AttackChainService:
    def __init__(self, time_window_minutes: int = 120):
        self.time_window = timedelta(minutes=time_window_minutes)

    async def _find_active_chain_for_entities(
        self, session: AsyncSession, entity_ids: List[int], event_time
    ) -> Optional[AttackChain]:
        """
        Finds an active attack chain involving any of the given entities
        within the temporal window.
        """
        if not entity_ids:
            return None
            
        stmt = select(AttackChain).where(
            AttackChain.status == AttackChainStatus.ACTIVE
        ).order_by(AttackChain.detected_at.desc())
        
        result = await session.execute(stmt)
        active_chains = result.scalars().all()
        
        for chain in active_chains:
            # Check temporal window
            if chain.detected_at and (event_time - chain.detected_at) <= self.time_window:
                # Check entity overlap
                if set(chain.entity_ids).intersection(set(entity_ids)):
                    return chain
                    
        return None

    def _generate_chain_summary(self, events: List[Event]) -> str:
        """
        Generates a dynamic human-readable explanation of the attack chain based on the events.
        """
        if not events:
            return "Empty attack chain."
            
        event_types = [e.event_type for e in events]
        details = []
        
        has_auth = False
        has_tx = False
        has_net = False
        
        for e in events:
            if e.event_type == 'AUTHENTICATION':
                has_auth = True
                if e.user_id: details.append(f"Auth({e.user_id})")
            elif e.event_type == 'TRANSACTION':
                has_tx = True
                if e.details:
                    amt = e.details.get('amount')
                    if amt: details.append(f"Tx(${amt:,.2f})")
            elif e.event_type == 'NETWORK':
                has_net = True
                if e.ip_address: details.append(f"Net({e.ip_address})")
                
        detail_str = f": {' | '.join(sorted(set(details)))}" if details else "."
        
        if has_auth and has_tx:
            return f"Potential Account Takeover leading to Financial Fraud{detail_str}"
        elif has_auth and has_net:
            return f"Suspicious Access from Network{detail_str}"
        elif has_tx:
            return f"High-Risk Transaction{detail_str}"
        elif has_auth:
            return f"Credential Stuffing / Brute Force{detail_str}"
        else:
            return f"Suspicious sequence of {len(events)} events{detail_str}"

    async def _create_new_chain(self, session: AsyncSession, event: Event, entity_ids: List[int], score: float) -> AttackChain:
        chain = AttackChain(
            chain_id=str(uuid.uuid4()),
            status=AttackChainStatus.ACTIVE,
            severity=Severity.CRITICAL if score >= 0.9 else (Severity.HIGH if score >= 0.75 else (Severity.MEDIUM if score >= 0.5 else Severity.LOW)),
            risk_score=score,
            started_at=event.timestamp,
            detected_at=event.timestamp,
            entity_ids=entity_ids,
            summary=self._generate_chain_summary([event])
        )
        session.add(chain)
        await session.flush()
        
        chain_event = AttackChainEvent(
            attack_chain_id=chain.id,
            event_id=event.event_id,
            sequence_order=1,
            contribution_score=score
        )
        session.add(chain_event)
        
        return chain

    async def _append_to_chain(self, session: AsyncSession, chain: AttackChain, event: Event, entity_ids: List[int], score: float):
        # Update chain metadata
        chain.detected_at = event.timestamp
        chain.risk_score = max(chain.risk_score, score)
        if chain.risk_score >= 0.9:
            chain.severity = Severity.CRITICAL
        elif chain.risk_score >= 0.75:
            chain.severity = Severity.HIGH
        elif chain.risk_score >= 0.5:
            chain.severity = Severity.MEDIUM
        else:
            chain.severity = Severity.LOW
            
        # Merge new entities
        existing_entities = set(chain.entity_ids)
        existing_entities.update(entity_ids)
        chain.entity_ids = list(existing_entities)
        
        # Determine sequence order
        stmt = select(func.max(AttackChainEvent.sequence_order)).where(
            AttackChainEvent.attack_chain_id == chain.id
        )
        result = await session.execute(stmt)
        max_order = result.scalar() or 0
        
        chain_event = AttackChainEvent(
            attack_chain_id=chain.id,
            event_id=event.event_id,
            sequence_order=max_order + 1,
            contribution_score=score
        )
        session.add(chain_event)

        # In a real app we'd fetch all events to regenerate the summary, 
        # but for performance we'll just append a note or re-evaluate lazily
        chain.summary = "Updated: " + self._generate_chain_summary([event]) # simplified

    async def process_event(self, session: AsyncSession, event: Event, entities: List[Entity], risk_score: float):
        """
        Evaluate if an event should be part of an attack chain.
        Only events with a notable risk score trigger chain logic.
        """
        # Threshold for considering an event suspicious enough to start/join a chain
        if risk_score < 0.3:
            return None
            
        entity_ids = [e.id for e in entities]
        
        chain = await self._find_active_chain_for_entities(session, entity_ids, event.timestamp)
        
        from sqlalchemy.sql import func
        
        if chain:
            await self._append_to_chain(session, chain, event, entity_ids, risk_score)
            logger.info(f"Appended event {event.event_id} to attack chain {chain.chain_id}")
            return chain
        else:
            chain = await self._create_new_chain(session, event, entity_ids, risk_score)
            logger.info(f"Created new attack chain {chain.chain_id} starting with event {event.event_id}")
            return chain

attack_chain_service = AttackChainService()
