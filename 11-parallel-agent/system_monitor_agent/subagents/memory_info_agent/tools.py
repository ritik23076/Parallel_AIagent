"""
Memory Information Tool

This module provides a tool for gathering memory information.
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


def get_memory_info() -> str:
    """
    Gather memory information including RAM and swap usage.

    Returns:
        str: JSON string with memory information structured for ADK
    """
    try:
        # Get memory information
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        memory_info = {
            "total_memory": f"{memory.total / (1024 ** 3):.2f} GB",
            "available_memory": f"{memory.available / (1024 ** 3):.2f} GB",
            "used_memory": f"{memory.used / (1024 ** 3):.2f} GB",
            "memory_percentage": f"{memory.percent:.1f}%",
            "swap_total": f"{swap.total / (1024 ** 3):.2f} GB",
            "swap_used": f"{swap.used / (1024 ** 3):.2f} GB",
            "swap_percentage": f"{swap.percent:.1f}%",
        }

        # Calculate stats
        memory_usage = memory.percent
        swap_usage = swap.percent
        high_memory_usage = memory_usage > 80
        high_swap_usage = swap_usage > 80

        # Format for ADK tool return structure - ensure all values are JSON serializable
        result = {
            "result": memory_info,
            "stats": {
                "memory_usage_percentage": float(memory_usage),
                "swap_usage_percentage": float(swap_usage),
                "total_memory_gb": float(memory.total / (1024**3)),
                "available_memory_gb": float(memory.available / (1024**3)),
            },
            "additional_info": {
                "data_format": "dictionary",
                "collection_timestamp": float(time.time()),
                "performance_concern": (
                    "High memory usage detected" if high_memory_usage else None
                ),
                "swap_concern": "High swap usage detected" if high_swap_usage else None,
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
                "result": {"error": "Serialization error in memory info"},
                "stats": {"success": False},
                "additional_info": {"error_type": str(type(e).__name__)}
            }, cls=SafeJSONEncoder, ensure_ascii=False)
        
    except Exception as e:
        error_result = {
            "result": {"error": f"Failed to gather memory information: {str(e)}"},
            "stats": {"success": False},
            "additional_info": {"error_type": str(type(e).__name__)},
        }
        error_result = _convert_bytes_to_str(error_result)
        return json.dumps(error_result, cls=SafeJSONEncoder, ensure_ascii=False)

