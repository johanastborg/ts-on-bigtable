from typing import List, Optional
from src.models import DataPoint
from src.writer import TSTableWriter
import logging

class TSTableReader:
    """Handles mocking read operations for time-series data from Bigtable.
    Reads via range scans across buckets for high-frequency data.
    """

    def __init__(self, table_name: str, writer: TSTableWriter):
        self.table_name = table_name
        self._writer = writer # Reader needs access to writer's state for mock purposes
        logging.info(f"Initialized mock TS Reader for table: {table_name}")

    def read_range(self, metric: str, device_id: Optional[str], start_time_ms: int, end_time_ms: int) -> List[DataPoint]:
        """Mock range query by simulating a Bigtable range scan."""
        results = []
        logging.info(f"Reading range [{start_time_ms}, {end_time_ms}] for {metric} from device {device_id}")

        for row_key, points in self._writer._mock_storage.items():
            # A real implementation would parse the row key to filter
            # and only scan the relevant buckets/shards.

            # Simple mock filtering:
            for point in points:
                if point.metric == metric and start_time_ms <= point.timestamp_ms <= end_time_ms:
                    if device_id is None or point.device_id == device_id:
                        results.append(point)

        # Real Bigtable results are ordered by row key then by timestamp within column.
        results.sort(key=lambda x: x.timestamp_ms)
        return results

    def read_latest(self, metric: str, device_id: Optional[str] = None) -> Optional[DataPoint]:
        """Mocks reading the most recent data point."""
        all_points = self.read_range(metric, device_id, 0, 9999999999999)
        if not all_points:
            return None
        return all_points[-1]
