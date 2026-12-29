import logging
from collections import defaultdict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict, Any

from app.models.entity import Entity, EntityRelationship
from app.schemas.common import EntityType

logger = logging.getLogger(__name__)

async def detect_mule_networks(session: AsyncSession) -> List[Dict[str, Any]]:
    """
    Detect likely mule networks by identifying accounts sharing devices or IP addresses.
    Returns clusters of accounts that share common attributes.
    """
    stmt = select(EntityRelationship).where(
        EntityRelationship.relationship_type.in_(['USER_OWNS_DEVICE', 'USER_OWNS_IP_ADDRESS'])
    )
    result = await session.execute(stmt)
    relationships = result.scalars().all()
    
    # device/ip ID -> list of user IDs
    attribute_to_users = defaultdict(set)
    # user ID -> list of device/ip IDs
    user_to_attributes = defaultdict(set)
    
    for rel in relationships:
        attribute_to_users[rel.target_entity_id].add(rel.source_entity_id)
        user_to_attributes[rel.source_entity_id].add(rel.target_entity_id)
        
    mule_clusters = []
    visited_users = set()
    
    for user_id, attrs in user_to_attributes.items():
        if user_id in visited_users:
            continue
            
        # Run a simple BFS to find connected components (clusters)
        cluster_users = set()
        cluster_attrs = set()
        
        queue = [user_id]
        while queue:
            current_user = queue.pop(0)
            if current_user in cluster_users:
                continue
                
            cluster_users.add(current_user)
            visited_users.add(current_user)
            
            for attr in user_to_attributes[current_user]:
                cluster_attrs.add(attr)
                for u in attribute_to_users[attr]:
                    if u not in cluster_users:
                        queue.append(u)
                        
        if len(cluster_users) > 1:
            # We found a shared attribute cluster (possible mule network)
            mule_clusters.append({
                "users": list(cluster_users),
                "shared_attributes": list(cluster_attrs),
                "cluster_size": len(cluster_users)
            })
            
    # Resolve entity strings for better readability
    resolved_clusters = []
    if mule_clusters:
        all_ids = set()
        for c in mule_clusters:
            all_ids.update(c["users"])
            all_ids.update(c["shared_attributes"])
            
        ent_stmt = select(Entity).where(Entity.id.in_(all_ids))
        ent_res = await session.execute(ent_stmt)
        entity_map = {e.id: e for e in ent_res.scalars().all()}
        
        for c in mule_clusters:
            resolved_clusters.append({
                "users": [entity_map[uid].entity_value for uid in c["users"] if uid in entity_map],
                "shared_devices_ips": [entity_map[aid].entity_value for aid in c["shared_attributes"] if aid in entity_map],
                "risk_score": min(1.0, 0.5 + (c["cluster_size"] * 0.1)) # heuristic score
            })
            
    return sorted(resolved_clusters, key=lambda x: x["risk_score"], reverse=True)
