"""
Disk Information Tool

This module provides a tool for gathering disk information.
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


def _get_partition_usage_safe(mountpoint: str) -> tuple:
    """
    Safely get partition usage without leaving psutil objects in scope.
    Returns tuple of (total, used, free, percent) or None if error.
    """
    try:
        usage = psutil.disk_usage(mountpoint)
        result = (
            int(usage.total),
            int(usage.used),
            int(usage.free),
            float(usage.percent)
        )
        del usage
        return result
    except Exception:
        return None


def _get_disk_info_internal() -> dict:
    """
    Internal function that does the actual work.
    Returns a dict that will be converted to JSON string.
    This separation ensures no psutil objects escape.
    """
    # Get disk information
    # CRITICAL: Convert psutil.disk_partitions() to a list of dicts immediately
    # to avoid keeping psutil objects in scope
    partitions_list = []
    try:
        for partition in psutil.disk_partitions():
            partitions_list.append({
                'device': str(_convert_bytes_to_str(partition.device)),
                'mountpoint': str(_convert_bytes_to_str(partition.mountpoint)),
                'fstype': str(_convert_bytes_to_str(partition.fstype)),
                'opts': str(_convert_bytes_to_str(partition.opts)) if hasattr(partition, 'opts') else ''
            })
    except Exception as e:
        # If we can't get partitions, return error
        return {
            "result": {"error": f"Failed to get partitions: {str(e)}"},
            "stats": {"success": False},
            "additional_info": {"error_type": str(type(e).__name__)}
        }
    
    # Now work only with the converted list, no psutil objects
    disk_info = {"partitions": []}
    partitions_over_threshold = []
    total_space = 0
    used_space = 0

    for partition_dict in partitions_list:
        try:
            # Extract values from dict (already converted to strings)
            device = partition_dict['device']
            mountpoint = partition_dict['mountpoint']
            fstype = partition_dict['fstype']
            
            # Use isolated function to get usage - ensures no psutil objects in scope
            usage_result = _get_partition_usage_safe(mountpoint)
            if usage_result is None:
                continue
            usage_total, usage_used, usage_free, usage_percent = usage_result

            # Track high usage partitions
            if usage_percent > 85:
                partitions_over_threshold.append(
                    f"{mountpoint} ({usage_percent:.1f}%)"
                )

            # Add to totals (using extracted integer values)
            total_space += usage_total
            used_space += usage_used
            
            # Build partition info using only primitive types
            disk_info["partitions"].append(
                {
                    "device": device,
                    "mountpoint": mountpoint,
                    "filesystem_type": fstype,
                    "total_size": f"{usage_total / (1024 ** 3):.2f} GB",
                    "used": f"{usage_used / (1024 ** 3):.2f} GB",
                    "free": f"{usage_free / (1024 ** 3):.2f} GB",
                    "percentage": f"{usage_percent:.1f}%",
                }
            )
        except Exception:
            # Skip this partition on any error
            continue

    # Calculate overall disk stats
    overall_usage_percent = (
        (used_space / total_space * 100) if total_space > 0 else 0
    )

    # Format for ADK tool return structure - ensure all values are JSON serializable
    result = {
        "result": disk_info,
        "stats": {
            "partition_count": len(disk_info["partitions"]),
            "total_space_gb": float(total_space / (1024**3)),
            "used_space_gb": float(used_space / (1024**3)),
            "overall_usage_percent": float(overall_usage_percent),
            "partitions_with_high_usage": len(partitions_over_threshold),
        },
        "additional_info": {
            "data_format": "dictionary",
            "collection_timestamp": float(time.time()),
            "high_usage_partitions": (
                partitions_over_threshold if partitions_over_threshold else None
            ),
        },
    }
    
    return result


def get_disk_info() -> str:
    """
    Gather disk information including partitions and usage.
    
    This function is a wrapper that ensures only clean JSON strings are returned,
    with all psutil objects isolated in internal functions.

    Returns:
        str: JSON string with disk information structured for ADK
    """
    try:
        # Call internal function that does the work
        result = _get_disk_info_internal()
        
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
                "result": {"error": "Serialization error in disk info"},
                "stats": {"success": False},
                "additional_info": {"error_type": str(type(e).__name__)}
            }, cls=SafeJSONEncoder, ensure_ascii=False)
        
    except Exception as e:
        # Ensure error message is also clean
        error_msg = str(e)
        error_result = {
            "result": {"error": f"Failed to gather disk information: {error_msg}"},
            "stats": {"success": False},
            "additional_info": {"error_type": str(type(e).__name__)},
        }
        error_result = _convert_bytes_to_str(error_result)
        return json.dumps(error_result, cls=SafeJSONEncoder, ensure_ascii=False)

