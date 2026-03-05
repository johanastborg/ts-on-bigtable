from dataclasses import dataclass
from typing import Optional

@dataclass
class DataPoint:
    """Represents a single time-series data point. Useful for intra-second resolution sensor data."""
    metric: str
    device_id: str
    timestamp_ms: int
    value: float
    labels: Optional[dict] = None

    def __repr__(self):
        return f"DataPoint(metric={self.metric}, device_id={self.device_id}, timestamp_ms={self.timestamp_ms}, value={self.value})"
