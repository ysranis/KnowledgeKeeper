from dataclasses import dataclass
from datetime import datetime


@dataclass
class RawItem:
    id: str
    platform: str
    channel: str
    author: str
    text: str
    url: str
    timestamp: datetime
