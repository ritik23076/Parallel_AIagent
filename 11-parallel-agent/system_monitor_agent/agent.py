"""
System Monitor Root Agent - Sequential Version (Workaround)

This is an alternative version that uses SequentialAgent instead of ParallelAgent
as a workaround for OpenTelemetry serialization issues.

To use this version, rename this file to agent.py (backup the original first).
"""

from google.adk.agents import SequentialAgent

from .subagents.cpu_info_agent import cpu_info_agent
from .subagents.disk_info_agent import disk_info_agent
from .subagents.memory_info_agent import memory_info_agent
from .subagents.synthesizer_agent import system_report_synthesizer

# --- 1. Create Sequential Agent to gather information (workaround for parallel issues) ---
system_info_gatherer = SequentialAgent(
    name="system_info_gatherer",
    sub_agents=[cpu_info_agent, memory_info_agent, disk_info_agent],
)

# --- 2. Create Sequential Pipeline to gather info sequentially, then synthesize ---
root_agent = SequentialAgent(
    name="system_monitor_agent",
    sub_agents=[system_info_gatherer, system_report_synthesizer],
)

