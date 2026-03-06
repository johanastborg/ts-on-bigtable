from typing import List, Optional
from src.models import DataPoint
from src.writer import TSTableWriter
from src.reader import TSTableReader
import logging

class TSTable:
    """A single Bigtable table configured for time-series data."""
    def __init__(self, name: str):
        self.name = name
        self._writer = TSTableWriter(name)
        self._reader = TSTableReader(name, self._writer)

    def write(self, point: DataPoint) -> None:
        self._writer.write(point)

    def write_batch(self, points: List[DataPoint]) -> None:
        self._writer.write_batch(points)

    def read_range(self, metric: str, device_id: Optional[str], start_time_ms: int, end_time_ms: int) -> List[DataPoint]:
        return self._reader.read_range(metric, device_id, start_time_ms, end_time_ms)

    def read_latest(self, metric: str, device_id: Optional[str] = None) -> Optional[DataPoint]:
        return self._reader.read_latest(metric, device_id)


class TSClient:
    """Client for connecting to Bigtable and managing Time-Series data.

    Provides methods to access tables configured for intra-second resolution data.
    """
    def __init__(self, project_id: str, instance_id: str):
        self.project_id = project_id
        self.instance_id = instance_id
        self.tables = {} # Cache for tables
        logging.basicConfig(level=logging.INFO)
        logging.info(f"Connected TSClient to Project: {project_id}, Instance: {instance_id}")

    def get_table(self, table_name: str) -> TSTable:
        """Get or create a time-series configured table instance."""
        if table_name not in self.tables:
            logging.info(f"Initializing table context for {table_name}")
            self.tables[table_name] = TSTable(table_name)
        return self.tables[table_name]
