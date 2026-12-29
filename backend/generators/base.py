from abc import ABC, abstractmethod
from typing import Iterator
from dataclasses import dataclass

@dataclass
class GeneratorConfig:
    seed: int = 42
    num_events: int = 50000
    num_users: int = 200
    num_devices: int = 300
    num_accounts: int = 250
    attack_ratio: float = 0.05  # 5% of activity is attack-related
    start_time: str = "2024-01-15T08:00:00Z"
    duration_hours: int = 72  # 3 days of activity

class DataSource(ABC):
    """Abstract base class for event data sources."""
    
    @abstractmethod
    def generate(self, config: GeneratorConfig) -> Iterator[dict]:
        """Generate events as dictionaries matching NormalizedEvent schema."""
        ...
    
    @abstractmethod
    def get_ground_truth(self) -> dict:
        """Return ground truth labels for generated events."""
        ...
    
    @abstractmethod  
    def get_scenarios(self) -> list[dict]:
        """Return descriptions of scenarios in the generated data."""
        ...
