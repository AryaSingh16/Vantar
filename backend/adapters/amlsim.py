from typing import Iterator, Optional
from .base import DatasetAdapter

class AMLSimAdapter(DatasetAdapter):
    """
    IBM AMLSim Dataset Adapter.
    Download: https://github.com/IBM/AMLSim
    License: Apache 2.0
    """
    def load(self, path: str, sample_size: Optional[int] = None) -> Iterator[dict]:
        yield {}
        
    def get_info(self) -> dict:
        return {
            "name": "AMLSim",
            "license": "Apache 2.0",
            "download_url": "https://github.com/IBM/AMLSim"
        }
