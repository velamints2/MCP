from dataclasses import dataclass
from datetime import datetime

@dataclass
class CognitiveFragment:
    source: str        # chatgpt / terminal / vault / web
    datetime: datetime
    topic: str
    summary: str
    content: str
