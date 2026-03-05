from typing import List, Optional
from src.models import DataPoint
import logging

class TSTableWriter:
    """Handles mocking write operations for high frequency time-series to Bigtable.
    Uses reversed timestamps or bucketed row keys to prevent hotspotting.
    """

    def __init__(self, table_name: str):
        self.table_name = table_name
        # Mock storage: A dict of row_key -> list of DataPoints
        self._mock_storage = {}
        logging.info(f"Initialized mock TS Writer for table: {table_name}")

    def _generate_row_key(self, metric: str, device_id: str, timestamp_ms: int) -> str:
        """Generates a composite row key to prevent Bigtable hotspotting.
        Using a bucketed approach (e.g., hourly buckets).
        """
        # Bucket by hour
        bucket = timestamp_ms // (1000 * 60 * 60)
        # Simple shard based on device ID
        shard = hash(device_id) % 10
        # Reverse bucket time to store most recent first
        reversed_bucket = 9999999999999 - bucket

        return f"{metric}#{shard}#{reversed_bucket}#{device_id}"

    def write(self, point: DataPoint) -> None:
        """Mock write a single data point."""
        row_key = self._generate_row_key(point.metric, point.device_id, point.timestamp_ms)

        if row_key not in self._mock_storage:
            self._mock_storage[row_key] = []

        self._mock_storage[row_key].append(point)
        logging.debug(f"Wrote to Bigtable mock -> Row Key: {row_key}, Data: {point}")

    def write_batch(self, points: List[DataPoint]) -> None:
        """Mock batch write operations."""
        for point in points:
            self.write(point)
        logging.info(f"Mock batch wrote {len(points)} items to table {self.table_name}.")
