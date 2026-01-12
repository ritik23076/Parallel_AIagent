"""
CPU Information Tool

This module provides a tool for gathering CPU information.
"""

import json
import time
from typing import Any, Dict

import psutil


class SafeJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles bytes and other non-serializable types."""
    def default(self, obj):
        if isinstance(obj, bytes):
            try:
                return obj.decode('utf-8')
            except (UnicodeDecodeError, AttributeError):
                return str(obj)
        return super().default(obj)


def _convert_bytes_to_str(obj):
    """
    Recursively convert bytes objects to strings for JSON serialization.
    Also handles other non-serializable types.
    
    Args:
        obj: Object that may contain bytes or other non-serializable types
        
    Returns:
        Object with all bytes converted to strings
    """
    if isinstance(obj, bytes):
        try:
            return obj.decode('utf-8')
        except (UnicodeDecodeError, AttributeError):
            return str(obj)
    elif isinstance(obj, dict):
        return {str(k) if isinstance(k, bytes) else k: _convert_bytes_to_str(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        converted = [_convert_bytes_to_str(item) for item in obj]
        return tuple(converted) if isinstance(obj, tuple) else converted
    elif isinstance(obj, (int, float, bool, type(None))):
        return obj
    elif isinstance(obj, str):
        return obj
    else:
        # For any other type, try to convert to string
        # This handles psutil objects and other complex types
        try:
            # If it's an object with __dict__, convert its attributes
            if hasattr(obj, '__dict__'):
                return str(obj)
            return str(obj)
        except Exception:
            return str(type(obj).__name__)


def get_cpu_info() -> str:
    """
    Gather CPU information including core count and usage.

    Returns:
        str: JSON string with CPU information structured for ADK
    """
    try:
        # Get CPU information
        cpu_percentages = psutil.cpu_percent(interval=1, percpu=True)
        
        cpu_info = {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "cpu_usage_per_core": [
                f"Core {i}: {percentage:.1f}%"
                for i, percentage in enumerate(cpu_percentages)
            ],
            "avg_cpu_usage": f"{psutil.cpu_percent(interval=1):.1f}%",
        }

        # Calculate some stats for the result summary
        avg_usage = float(cpu_info["avg_cpu_usage"].strip("%"))
        high_usage = avg_usage > 80

        # Format for ADK tool return structure - ensure all values are JSON serializable
        result = {
            "result": cpu_info,
            "stats": {
                "physical_cores": int(cpu_info["physical_cores"]),
                "logical_cores": int(cpu_info["logical_cores"]),
                "avg_usage_percentage": float(avg_usage),
                "high_usage_alert": bool(high_usage),
            },
            "additional_info": {
                "data_format": "dictionary",
                "collection_timestamp": float(time.time()),
                "performance_concern": (
                    "High CPU usage detected" if high_usage else None
                ),
            },
        }
        
        # Convert any remaining bytes objects to strings before JSON serialization
        result = _convert_bytes_to_str(result)
        
        # Double-check: parse and re-encode to ensure clean JSON string
        try:
            json_str = json.dumps(result, cls=SafeJSONEncoder, ensure_ascii=False)
            # Verify it's a valid JSON string by parsing it back
            json.loads(json_str)
            return json_str
        except (TypeError, ValueError) as e:
            # If serialization fails, return a safe error message
            return json.dumps({
                "result": {"error": "Serialization error in CPU info"},
                "stats": {"success": False},
                "additional_info": {"error_type": str(type(e).__name__)}
            }, cls=SafeJSONEncoder, ensure_ascii=False)
        
    except Exception as e:
        error_result = {
            "result": {"error": f"Failed to gather CPU information: {str(e)}"},
            "stats": {"success": False},
            "additional_info": {"error_type": str(type(e).__name__)},
        }
        error_result = _convert_bytes_to_str(error_result)
        return json.dumps(error_result, cls=SafeJSONEncoder, ensure_ascii=False)

