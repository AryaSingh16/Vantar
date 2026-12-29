import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any, List, Set

from app.models.event import Event
from app.models.investigation import Investigation, AgentInsight
from app.models.attack_chain import AttackChainEvent

class InvestigationContextAgent:
    def __init__(self, session: AsyncSession):
        self.session = session
        
    async def get_investigation_events(self, investigation_id: int) -> List[Event]:
        # Get the alert and attack chain for this investigation
        stmt = select(Event).join(
            AttackChainEvent, Event.event_id == AttackChainEvent.event_id
        ).join(
            Investigation, Investigation.alert_id == select(Investigation.alert_id).where(Investigation.id == investigation_id).scalar_subquery()
        ).where(
            Investigation.id == investigation_id
        ).order_by(Event.timestamp.asc())
        
        # We actually just want the alert linked to the inv, then the chain linked to the alert
        inv_stmt = select(Investigation).where(Investigation.id == investigation_id)
        inv = (await self.session.execute(inv_stmt)).scalars().first()
        if not inv or not inv.alert_id: return []
        
        from app.models.alert import Alert
        alert_stmt = select(Alert).where(Alert.id == inv.alert_id)
        alert = (await self.session.execute(alert_stmt)).scalars().first()
        if not alert or not alert.attack_chain_id: return []
        
        # Now get events
        ev_stmt = select(Event).join(
            AttackChainEvent, Event.event_id == AttackChainEvent.event_id
        ).where(
            AttackChainEvent.attack_chain_id == alert.attack_chain_id
        ).order_by(Event.timestamp.asc())
        
        res = await self.session.execute(ev_stmt)
        return res.scalars().all()
        
    async def run(self, investigation_id: int, event_types: Set[str]) -> tuple[str, dict]:
        events = await self.get_investigation_events(investigation_id)
        
        if not events:
            return "No underlying event context could be resolved for this case.", {}
            
        evidence = {
            "total_events": len(events),
            "start_time": events[0].timestamp.isoformat() if events[0].timestamp else None,
            "end_time": events[-1].timestamp.isoformat() if events[-1].timestamp else None,
            "event_types": list(set([e.event_type for e in events])),
            "ips": list(set([e.ip_address for e in events if e.ip_address])),
            "users": list(set([e.user_id for e in events if e.user_id])),
            "amounts": [float(e.details.get('amount', 0)) for e in events if e.event_type == 'TRANSACTION'],
            "endpoints": [e.details.get('hostname') for e in events if e.event_type == 'ENDPOINT']
        }
        
        # Build template-based but highly data-driven content
        content = "**Automated Case Analysis (Template-Driven)**\n"
        content += f"I have correlated **{len(events)} events** across this attack chain, occurring between `{evidence['start_time']}` and `{evidence['end_time']}`.\n\n"
        
        # Cyber/Identity Analysis
        if any(et in evidence["event_types"] for et in ['AUTHENTICATION', 'AUTH', 'NETWORK', 'ENDPOINT', 'DNS', 'ACCOUNT', 'DEVICE']):
            content += "### 🛡️ Cyber & Identity Context\n"
            auth_failures = [e for e in events if e.event_type in ('AUTHENTICATION', 'AUTH') and not e.details.get('success')]
            auth_successes = [e for e in events if e.event_type in ('AUTHENTICATION', 'AUTH') and e.details.get('success')]
            endpoints = [e for e in events if e.event_type == 'ENDPOINT']
            
            if evidence["ips"]:
                content += f"- **Source Infrastructure:** Activity originated from `{', '.join(evidence['ips'])}`.\n"
            if evidence["users"]:
                content += f"- **Targeted Identities:** The attack targeted user(s) `{', '.join(evidence['users'])}`.\n"
            if auth_failures:
                content += f"- **Credential Attacks:** Detected {len(auth_failures)} failed login attempts.\n"
            if auth_successes:
                content += f"- **Compromise:** Followed by successful authentication at `{auth_successes[0].timestamp}`.\n"
            if endpoints:
                for ep in endpoints:
                    proc = ep.details.get('process_name', 'Unknown')
                    cmd = ep.details.get('command_line', '')
                    content += f"- **Host Activity:** Suspicious execution of `{proc}` on `{ep.details.get('hostname')}`. Command: `{cmd}`.\n"
            content += "\n"
            
        # Financial Analysis
        if any(et in evidence["event_types"] for et in ['TRANSACTION', 'BENEFICIARY']):
            content += "### 💰 Financial & Fraud Context\n"
            txs = [e for e in events if e.event_type == 'TRANSACTION']
            if txs:
                total_amt = sum(float(t.details.get('amount', 0)) for t in txs)
                dests = set([t.details.get('nameDest', 'UNKNOWN') for t in txs])
                content += f"- **Money Movement:** {len(txs)} transaction(s) executed totaling **${total_amt:,.2f}**.\n"
                content += f"- **Beneficiaries:** Funds routed to `{', '.join(dests)}`.\n"
            content += "\n"
            
        content += "### Conclusion\n"
        if 'TRANSACTION' in evidence["event_types"] and 'AUTHENTICATION' in evidence["event_types"]:
            content += "The timeline shows a clear progression from identity compromise to unauthorized asset liquidation (Account Takeover leading to Wire Fraud)."
        elif 'ENDPOINT' in evidence["event_types"]:
            content += "The presence of encoded/suspicious execution strongly indicates a malware loader or host compromise."
        else:
            content += f"The cluster of {', '.join(evidence['event_types'])} events indicates an orchestrated anomaly requiring manual review."
            
        return content, evidence

async def trigger_agents(session: AsyncSession, investigation_id: int, target_user_id: str, target_account_id: str, event_types: Set[str] = None):
    if event_types is None:
        event_types = set()
        
    agent = InvestigationContextAgent(session)
    content, evidence = await agent.run(investigation_id, event_types)
    
    insight = AgentInsight(
        investigation_id=investigation_id,
        agent_type='ORCHESTRATOR',
        content=content.strip(),
        evidence=evidence
    )
    session.add(insight)
    await session.commit()
