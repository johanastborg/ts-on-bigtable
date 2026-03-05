import pytest
from src.client import TSClient
from src.models import DataPoint

def test_write_and_read_single_point():
    client = TSClient("test_project", "test_instance")
    table = client.get_table("test_table")

    point = DataPoint(
        metric="test_metric",
        device_id="device1",
        timestamp_ms=1000,
        value=42.0
    )

    table.write(point)

    results = table.read_range("test_metric", "device1", 500, 1500)
    assert len(results) == 1
    assert results[0].value == 42.0

def test_read_latest():
    client = TSClient("test_project", "test_instance")
    table = client.get_table("test_table")

    points = [
        DataPoint("metric1", "device1", 1000, 10.0),
        DataPoint("metric1", "device1", 2000, 20.0),
        DataPoint("metric1", "device1", 3000, 30.0),
    ]

    table.write_batch(points)

    latest = table.read_latest("metric1", "device1")
    assert latest is not None
    assert latest.value == 30.0
    assert latest.timestamp_ms == 3000

def test_read_range_filters_correctly():
    client = TSClient("test_project", "test_instance")
    table = client.get_table("test_table")

    # Time series over 5 seconds (every 1 second)
    for i in range(5):
        table.write(DataPoint("metricA", "deviceA", i * 1000, float(i)))

    # Read from 1.5 seconds to 3.5 seconds
    results = table.read_range("metricA", "deviceA", 1500, 3500)

    assert len(results) == 2
    assert results[0].value == 2.0  # Timestamp 2000
    assert results[1].value == 3.0  # Timestamp 3000
