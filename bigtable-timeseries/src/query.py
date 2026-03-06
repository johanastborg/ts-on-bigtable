import re
from typing import List, Optional, Union, Dict, Any
from dataclasses import dataclass

@dataclass
class FromNode:
    metric: str

@dataclass
class RangeNode:
    duration_str: str
    duration_ms: int

@dataclass
class WindowNode:
    every_str: str
    every_ms: int

@dataclass
class MeanNode:
    as_name: str

@dataclass
class ThresholdNode:
    operator: str
    value: float
    is_percentage: bool
    reference: Optional[str]

@dataclass
class MapNode:
    function_name: str

@dataclass
class EmitNode:
    event_name: str

ASTNode = Union[FromNode, RangeNode, WindowNode, MeanNode, ThresholdNode, MapNode, EmitNode]

class QueryParser:
    def parse_duration(self, duration_str: str) -> int:
        match = re.match(r'^(\d+)([smhdw])$', duration_str)
        if not match:
            raise ValueError(f"Invalid duration string: {duration_str}")
        val = int(match.group(1))
        unit = match.group(2)
        if unit == 's':
            return val * 1000
        elif unit == 'm':
            return val * 60 * 1000
        elif unit == 'h':
            return val * 60 * 60 * 1000
        elif unit == 'd':
            return val * 24 * 60 * 60 * 1000
        elif unit == 'w':
            return val * 7 * 24 * 60 * 60 * 1000
        return 0

    def parse(self, query: str) -> List[ASTNode]:
        lines = [line.strip() for line in query.split('|')]
        ast = []
        for line in lines:
            if not line:
                continue
            if line.startswith('FROM'):
                match = re.match(r'FROM\s+"([^"]+)"', line)
                if match:
                    ast.append(FromNode(metric=match.group(1)))
            elif line.startswith('RANGE'):
                match = re.match(r'RANGE\s+last\s+(\w+)', line)
                if match:
                    dur_str = match.group(1)
                    ast.append(RangeNode(duration_str=dur_str, duration_ms=self.parse_duration(dur_str)))
            elif line.startswith('WINDOW'):
                match = re.match(r'WINDOW\s+every\s+(\w+)', line)
                if match:
                    dur_str = match.group(1)
                    ast.append(WindowNode(every_str=dur_str, every_ms=self.parse_duration(dur_str)))
            elif line.startswith('MEAN()'):
                match = re.match(r'MEAN\(\)\s+AS\s+"([^"]+)"', line)
                if match:
                    ast.append(MeanNode(as_name=match.group(1)))
            elif line.startswith('THRESHOLD'):
                match = re.match(r'THRESHOLD\s+([<>=]+)\s+(\d+(?:\.\d+)?)(%?)\s*(.*)', line)
                if match:
                    operator = match.group(1)
                    value = float(match.group(2))
                    is_percentage = bool(match.group(3))
                    reference = match.group(4).strip() if match.group(4) else None
                    ast.append(ThresholdNode(operator=operator, value=value, is_percentage=is_percentage, reference=reference))
            elif line.startswith('MAP'):
                match = re.match(r'MAP\(([^)]+)\)', line)
                if match:
                    ast.append(MapNode(function_name=match.group(1)))
            elif line.startswith('EMIT'):
                match = re.match(r'EMIT\s+"([^"]+)"', line)
                if match:
                    ast.append(EmitNode(event_name=match.group(1)))
        return ast
