import time
import random
from src.client import TSClient
from src.models import DataPoint

def main():
    # Initialize the mock client and table
    client = TSClient(project_id="my-gcp-project", instance_id="sensor-cluster")
    table = client.get_table("sensor_data_metrics")

    device_id = "sensor_alpha_1"
    metric = "voltage"

    # Seed some data first
    print("Seeding mock data...")
    start_time = int(time.time() * 1000)
    for i in range(100):
        current_time_ms = start_time + (i * 10) # 100Hz data
        val = 220.0 + random.uniform(-5.0, 5.0)
        table.write(DataPoint(metric, device_id, current_time_ms, round(val, 2)))

    print("Reading data from the last second...")

    # Query data from the last 1000ms (1 second)
    end_query_ms = start_time + 1000
    start_query_ms = start_time

    results = table.read_range(
        metric=metric,
        device_id=device_id,
        start_time_ms=start_query_ms,
        end_time_ms=end_query_ms
    )

    print(f"Found {len(results)} data points:")
    for i, r in enumerate(results[:5]):
        print(f"  {r}")

    print(f"  ... and {len(results) - 5} more.")

    latest = table.read_latest(metric, device_id)
    print(f"Latest value recorded: {latest}")

if __name__ == "__main__":
    main()
