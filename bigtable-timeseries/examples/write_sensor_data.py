import time
import random
from src.client import TSClient
from src.models import DataPoint

def main():
    # Initialize the mock client
    client = TSClient(project_id="my-gcp-project", instance_id="sensor-cluster")
    table = client.get_table("sensor_data_metrics")

    device_id = "sensor_alpha_1"
    metric = "temperature"

    print(f"Starting to write mock intra-second data for {device_id}...")

    # Simulate writing 50 data points, 20ms apart (50Hz)
    start_time = int(time.time() * 1000)

    batch = []
    for i in range(50):
        # Time increases by 20ms each step
        current_time_ms = start_time + (i * 20)

        # Simulate slight random variations in temperature
        base_temp = 22.0
        temp_val = base_temp + random.uniform(-0.5, 0.5)

        point = DataPoint(
            metric=metric,
            device_id=device_id,
            timestamp_ms=current_time_ms,
            value=round(temp_val, 2)
        )
        batch.append(point)

    # Write batch to our mocked Bigtable layer
    table.write_batch(batch)

    print(f"Successfully wrote {len(batch)} data points to {table.name}.")

if __name__ == "__main__":
    main()
