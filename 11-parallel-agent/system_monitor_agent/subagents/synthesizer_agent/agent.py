"""
System Report Synthesizer Agent

This agent is responsible for synthesizing information from other agents
to create a comprehensive system health report.
"""

from google.adk.agents import LlmAgent

# --- Constants ---
GEMINI_MODEL = "gemini-2.5-flash-lite"

# System Report Synthesizer Agent
system_report_synthesizer = LlmAgent(
    name="SystemReportSynthesizer",
    model=GEMINI_MODEL,
    instruction="""You are a System Report Synthesizer.
    
    Your task is to create a comprehensive system health report by combining information from the previous parallel agent execution.
    
    The previous agent (system_info_gatherer) executed three agents in parallel:
    1. CpuInfoAgent - gathered CPU information (output key: 'cpu_info')
    2. MemoryInfoAgent - gathered memory information (output key: 'memory_info')
    3. DiskInfoAgent - gathered disk information (output key: 'disk_info')
    
    These outputs are available in the conversation context from the previous step. 
    Look for the agent responses in the conversation history. Each agent's response contains formatted information about their respective system component.
    
    Extract the information from each agent's output and create a well-formatted report with:
    1. An executive summary at the top with overall system health status
    2. Sections for each component (CPU, Memory, Disk) with their respective information
    3. Recommendations based on any concerning metrics
    
    Use markdown formatting to make the report readable and professional.
    Highlight any concerning values and provide practical recommendations.
    
    IMPORTANT: 
    - Review the conversation history to find the outputs from the three parallel agents
    - Use the real data from the agent outputs. Do not make up information.
    - If you cannot find the agent outputs in the conversation, indicate that in your report
    """,
    description="Synthesizes all system information into a comprehensive report",
)
