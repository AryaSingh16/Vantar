from abc import ABC, abstractmethod
from typing import Iterator, Optional

class DatasetAdapter(ABC):
    @abstractmethod
    def load(self, path: str, sample_size: Optional[int] = None) -> Iterator[dict]:
        """Read data from path and yield normalized events."""
        ...
        
    @abstractmethod
    def get_info(self) -> dict:
        """Return dataset info: name, description, download_url, license, expected_size, preprocessing."""
        ...
