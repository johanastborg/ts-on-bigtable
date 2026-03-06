import pandas as pd
import time
from typing import List, Optional, Union, Dict, Any, Callable
from src.models import DataPoint
from src.client import TSClient
from src.query import (
    FromNode, RangeNode, WindowNode, MeanNode,
    ThresholdNode, MapNode, EmitNode, QueryParser, ASTNode
)

class QueryEngine:
    def __init__(self, client: TSClient, table_name: str):
        self.client = client
        self.table_name = table_name
        self.table = self.client.get_table(table_name)

        # A simple registry for MAP functions
        self.map_functions: Dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {}

    def register_map_function(self, name: str, func: Callable[[pd.DataFrame], pd.DataFrame]):
        self.map_functions[name] = func

    def execute(self, query: str, end_time_ms: Optional[int] = None) -> List[DataPoint]:
        parser = QueryParser()
        ast = parser.parse(query)

        if not ast or not isinstance(ast[0], FromNode):
            raise ValueError("Query must start with a FROM clause.")

        metric = ast[0].metric

        # Determine time range
        range_node = next((node for node in ast if isinstance(node, RangeNode)), None)
        if not range_node:
            raise ValueError("Query requires a RANGE clause.")

        if end_time_ms is None:
            end_time_ms = int(time.time() * 1000)
        start_time_ms = end_time_ms - range_node.duration_ms

        # Fetch raw data
        raw_points = self.table.read_range(metric, None, start_time_ms, end_time_ms)

        if not raw_points:
            return []

        # Convert to pandas DataFrame for processing
        df = pd.DataFrame([
            {
                "timestamp_ms": p.timestamp_ms,
                "device_id": p.device_id,
                "value": p.value,
                "labels": p.labels
            }
            for p in raw_points
        ])

        # Convert timestamp to datetime for windowing
        df['datetime'] = pd.to_datetime(df['timestamp_ms'], unit='ms')
        # Keep RangeIndex to avoid "cannot reindex on an axis with duplicate labels"
        # We'll use rolling(..., on='datetime') instead

        # Sort by datetime to ensure rolling works correctly
        df = df.sort_values(by=['device_id', 'datetime']).reset_index(drop=True)

        # We need to process each node in sequence
        current_df = df
        baseline_df = None
        baseline_col = None

        for i, node in enumerate(ast[1:], start=1):
            if isinstance(node, RangeNode):
                continue # Already handled

            elif isinstance(node, WindowNode):
                window_freq = f"{node.every_ms}ms"

                # We need to compute the next node which is typically MEAN() AS X
                # Find the immediate next node
                next_node = ast[i + 1] if i + 1 < len(ast) else None

                if isinstance(next_node, MeanNode):
                    baseline_col = next_node.as_name
                    # Calculate rolling/resampled mean per device
                    # We will group by device_id and resample

                    # Compute rolling mean over the window per device
                    # The grammar says `WINDOW every 10s | MEAN() AS "baseline"`
                    # We want to add the baseline to the original data stream for comparison.
                    # We shift the value so the baseline does not include the current point
                    # but only the values in the window leading up to it.

                    # Ensure it is sorted by datetime before shifting and rolling
                    current_df = current_df.sort_values(by=['device_id', 'datetime']).reset_index(drop=True)

                    # To shift within groups without losing the sequential index:
                    current_df['_shifted_value'] = current_df.groupby('device_id')['value'].shift(1)

                    # Rolling on datetime column
                    baseline = current_df.groupby('device_id').rolling(window_freq, on='datetime')['_shifted_value'].mean()

                    # Realign with original dataframe using the index
                    current_df[baseline_col] = baseline.reset_index(level=0, drop=True).values
                    current_df.drop(columns=['_shifted_value'], inplace=True)
                else:
                    raise ValueError(f"WINDOW clause must be followed by an aggregation like MEAN() AS. Got {type(next_node)}")

            elif isinstance(node, MeanNode):
                continue # Handled by WINDOW

            elif isinstance(node, ThresholdNode):
                # Filter rows based on threshold
                if node.reference:
                    ref_col = node.reference
                    if ref_col not in current_df.columns:
                        raise ValueError(f"Reference column '{ref_col}' not found.")

                    if node.is_percentage:
                        factor = node.value / 100.0
                        threshold_series = current_df[ref_col] * factor
                    else:
                        threshold_series = current_df[ref_col] + node.value

                else:
                    threshold_series = node.value

                if node.operator == '>':
                    mask = current_df['value'] > threshold_series
                elif node.operator == '>=':
                    mask = current_df['value'] >= threshold_series
                elif node.operator == '<':
                    mask = current_df['value'] < threshold_series
                elif node.operator == '<=':
                    mask = current_df['value'] <= threshold_series
                elif node.operator == '==':
                    mask = current_df['value'] == threshold_series
                else:
                    raise ValueError(f"Unsupported operator: {node.operator}")

                current_df = current_df[mask]

            elif isinstance(node, MapNode):
                func_name = node.function_name
                if func_name in self.map_functions:
                    current_df = self.map_functions[func_name](current_df)
                else:
                    # If not registered, we can assume it's a simple label mapping/extraction
                    # For demonstration, we'll leave it as a no-op if not found,
                    # but typically this would enrich the row or add labels
                    pass

            elif isinstance(node, EmitNode):
                event_name = node.event_name

                # Convert back to DataPoints
                results = []
                for _, row in current_df.iterrows():
                    labels = row['labels'] if 'labels' in row and pd.notna(row['labels']) else {}
                    # If MAP modified labels, ensure it's a dict
                    if not isinstance(labels, dict):
                        labels = {}

                    results.append(DataPoint(
                        metric=event_name,
                        device_id=row['device_id'],
                        timestamp_ms=row['timestamp_ms'],
                        value=row['value'],
                        labels=labels
                    ))
                return results

        return []
