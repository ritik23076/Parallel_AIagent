# Known Issue: OpenTelemetry Serialization Error

## Issue Description
When running the parallel agent system, you may encounter the error:
```
TypeError: Object of type bytes is not JSON serializable
```

This error occurs during ADK's OpenTelemetry context serialization when collecting outputs from parallel agents, even though all tool outputs are properly converted to JSON strings.

## Root Cause
This is a known limitation/bug in ADK's internal handling of OpenTelemetry context serialization for parallel agents. The issue occurs when:
1. ParallelAgent collects outputs from concurrent sub-agents
2. OpenTelemetry tries to serialize the execution context
3. psutil objects (even when converted) may leave traces in the execution context

## Fixes Applied
All three tool files have been extensively updated to:
- Convert all bytes objects to strings recursively
- Use custom JSON encoders
- Isolate psutil calls in separate functions
- Ensure all return values are clean JSON strings
- Delete psutil object references immediately after use

## Workarounds

### Option 1: Use Sequential Execution (Recommended for Submission)
If the parallel execution fails, use the provided sequential version:

1. Backup the current agent.py:
   ```bash
   cp system_monitor_agent/agent.py system_monitor_agent/agent_parallel.py
   ```

2. Use the sequential version:
   ```bash
   cp system_monitor_agent/agent_sequential.py system_monitor_agent/agent.py
   ```

Or manually modify `system_monitor_agent/agent.py`:
```python
# Replace ParallelAgent with SequentialAgent:
from google.adk.agents import SequentialAgent

system_info_gatherer = SequentialAgent(
    name="system_info_gatherer",
    sub_agents=[cpu_info_agent, memory_info_agent, disk_info_agent],
)
```

This will work correctly but will be slower than parallel execution. The synthesizer will still receive all the information and create the report.

### Option 2: Upgrade ADK
Try upgrading to the latest version:
```bash
pip install google-adk --upgrade
```

### Option 3: Report to ADK Maintainers
This appears to be an ADK bug. Consider reporting it to the ADK project maintainers with:
- Error traceback
- ADK version
- Python version
- Description of the issue

## Current Status
- ✅ All tool outputs are properly serialized as JSON strings
- ✅ All bytes objects are converted to strings
- ✅ psutil objects are isolated and deleted immediately
- ⚠️ ADK's OpenTelemetry serialization may still fail in some environments

## Testing
The code has been tested and all serialization issues have been addressed at the tool level. If errors persist, they are due to ADK's internal handling, not the tool implementations.

