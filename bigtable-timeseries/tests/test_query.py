import pytest
import pandas as pd
from src.client import TSClient
from src.models import DataPoint
from src.query import QueryParser
from src.engine import QueryEngine

def test_query_parser():
    parser = QueryParser()
    query = '''FROM "tpu_power_draw"
| RANGE last 1h
| WINDOW every 10s
| MEAN() AS "baseline"
| THRESHOLD > 200% baseline
| MAP(subject_c_position)
| EMIT "glitch_event"'''

    ast = parser.parse(query)
    assert len(ast) == 7
    assert ast[0].metric == "tpu_power_draw"
    assert ast[1].duration_str == "1h"
    assert ast[1].duration_ms == 3600000
    assert ast[2].every_str == "10s"
    assert ast[2].every_ms == 10000
    assert ast[3].as_name == "baseline"
    assert ast[4].operator == ">"
    assert ast[4].value == 200.0
    assert ast[4].is_percentage is True
    assert ast[4].reference == "baseline"
    assert ast[5].function_name == "subject_c_position"
    assert ast[6].event_name == "glitch_event"

def test_query_engine_execution():
    client = TSClient("test_project", "test_instance")
    table = client.get_table("test_table")

    # Write some mock data
    points = [
        DataPoint("tpu_power_draw", "dev1", 1000, 100.0), # Baseline 1: NaN
        DataPoint("tpu_power_draw", "dev1", 5000, 110.0), # Baseline 2: 100.0. Current 110
        DataPoint("tpu_power_draw", "dev1", 11000, 150.0), # Baseline 3: avg(100, 110) in 10s window -> 105.0. Current 150. Not > 200% (210)
        DataPoint("tpu_power_draw", "dev1", 15000, 260.1), # Baseline 4: avg(110, 150) in 10s window -> 130.0. Current 260.1. > 200% (260) -> Anomaly!
    ]
    table.write_batch(points)

    engine = QueryEngine(client, "test_table")

    # Let's register a mock MAP function
    def mock_map_func(df: pd.DataFrame) -> pd.DataFrame:
        df['labels'] = df['labels'].apply(lambda x: {"position": "c"} if pd.isna(x) or not x else {**x, "position": "c"})
        return df

    engine.register_map_function("subject_c_position", mock_map_func)

    query = '''FROM "tpu_power_draw"
| RANGE last 1h
| WINDOW every 10s
| MEAN() AS "baseline"
| THRESHOLD > 200% baseline
| MAP(subject_c_position)
| EMIT "glitch_event"'''

    results = engine.execute(query, end_time_ms=20000)

    assert len(results) == 1
    assert results[0].metric == "glitch_event"
    assert results[0].device_id == "dev1"
    assert results[0].timestamp_ms == 15000
    assert results[0].value == 260.1
    assert results[0].labels == {"position": "c"}

def test_query_engine_multiple_devices_same_timestamp():
    client = TSClient("test_project_2", "test_instance_2")
    table = client.get_table("test_table_2")

    # Write mock data where multiple devices emit metrics at the exact same timestamp
    points = [
        DataPoint("tpu_power_draw", "dev1", 1000, 100.0),
        DataPoint("tpu_power_draw", "dev2", 1000, 100.0),
        DataPoint("tpu_power_draw", "dev1", 5000, 110.0),
        DataPoint("tpu_power_draw", "dev2", 5000, 120.0),
        DataPoint("tpu_power_draw", "dev1", 11000, 150.0),
        DataPoint("tpu_power_draw", "dev2", 11000, 160.0),
        DataPoint("tpu_power_draw", "dev1", 15000, 260.1), # Baseline 130 -> > 200% (260.0) -> Anomaly
        DataPoint("tpu_power_draw", "dev2", 15000, 100.0), # Normal
    ]
    table.write_batch(points)

    engine = QueryEngine(client, "test_table_2")

    query = '''FROM "tpu_power_draw"
| RANGE last 1h
| WINDOW every 10s
| MEAN() AS "baseline"
| THRESHOLD > 200% baseline
| EMIT "glitch_event"'''

    results = engine.execute(query, end_time_ms=20000)

    assert len(results) == 1
    assert results[0].metric == "glitch_event"
    assert results[0].device_id == "dev1"
    assert results[0].timestamp_ms == 15000
    assert results[0].value == 260.1
