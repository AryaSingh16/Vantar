import random
from typing import Iterator

from .base import DataSource, GeneratorConfig
from .profiles import generate_profiles
from .normal_activity import generate_normal_activity
from .attack_scenarios import generate_attack_scenarios

class SyntheticSource(DataSource):
    def __init__(self):
        self.profiles = None
        self.scenarios_run = []
        self.ground_truth = {}
    
    def generate(self, config: GeneratorConfig) -> Iterator[dict]:
        rng = random.Random(config.seed)
        
        # 1. Create entity profiles
        self.profiles = generate_profiles(rng, config)
        
        # 2. Generate normal activity
        normal_events = generate_normal_activity(rng, self.profiles, config)
        
        # 3. Inject attack scenarios
        attack_events = generate_attack_scenarios(rng, self.profiles, config)
        
        # 4. Merge and sort by timestamp
        all_events = sorted(normal_events + attack_events, key=lambda e: e['timestamp'])
        
        # 5. Assign ground truth
        for event in all_events:
            self.ground_truth[event['event_id']] = event.get('is_attack', False)
            yield event
    
    def get_ground_truth(self) -> dict:
        return self.ground_truth
    
    def get_scenarios(self) -> list[dict]:
        return self.scenarios_run
