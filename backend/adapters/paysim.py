from typing import Iterator, Optional
from .base import DatasetAdapter

class PaySimAdapter(DatasetAdapter):
    """
    PaySim Synthetic Dataset Adapter.
    Download: https://www.kaggle.com/datasets/ealaxi/paysim1
    License: CC BY-SA 4.0
    """
    def load(self, path: str, sample_size: Optional[int] = None) -> Iterator[dict]:
        # Basic implementation stub
        yield {}
        
    def get_info(self) -> dict:
        return {
            "name": "PaySim",
            "license": "CC BY-SA 4.0",
            "download_url": "https://www.kaggle.com/datasets/ealaxi/paysim1"
        }
