from typing import Iterator, Optional
from .base import DatasetAdapter

class CICIDSAdapter(DatasetAdapter):
    """
    CIC-IDS-2017 Dataset.
    Download: https://www.unb.ca/cic/datasets/ids-2017.html
    License: Custom/UNB
    """
    def load(self, path: str, sample_size: Optional[int] = None) -> Iterator[dict]:
        yield {}
        
    def get_info(self) -> dict:
        return {
            "name": "CIC-IDS-2017",
            "license": "UNB",
            "download_url": "https://www.unb.ca/cic/datasets/ids-2017.html"
        }
