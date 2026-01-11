"""
Core logic for boot analysis and data formatting.

This module provides functions to aggregate boot performance data
and format it for user-friendly display.
"""

import json
from typing import Dict, List, Optional, Tuple

from bootwhy.systemd_integration import (
    is_systemd_available,
    run_systemd_analyze_blame,
    run_systemd_analyze_critical_chain,
    run_systemd_analyze_time,
)


def format_time(seconds: float) -> str:
    """
    Format time in seconds to a human-readable string.

    Args:
        seconds: Time in seconds (float)

    Returns:
        Formatted string like "1.234s" or "2m 5.123s"
    """
    if seconds < 60:
        return f"{seconds:.3f}s"
    else:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.3f}s"


def format_summary(time_data: Optional[Dict[str, float]], top_services: Optional[List[Tuple[float, str]]], top_n: int = 5) -> str:
    """
    Format a summary of boot performance data.

    Args:
        time_data: Dictionary with boot time data (from run_systemd_analyze_time)
        top_services: List of (time, service_name) tuples (from run_systemd_analyze_blame)
        top_n: Number of top services to display

    Returns:
        Formatted summary string
    """
    lines = []

    # Boot time summary
    if time_data:
        if 'total' in time_data:
            lines.append(f"Total boot time: {format_time(time_data['total'])}")
        
        if 'kernel' in time_data and 'userspace' in time_data:
            lines.append(f"  Kernel: {format_time(time_data['kernel'])}")
            lines.append(f"  Userspace: {format_time(time_data['userspace'])}")
    else:
        lines.append("Boot time data unavailable")

    lines.append("")

    # Top services
    if top_services and len(top_services) > 0:
        lines.append(f"Top {min(top_n, len(top_services))} slowest services:")
        lines.append("")
        for i, (time_sec, service) in enumerate(top_services[:top_n], 1):
            lines.append(f"  {i:2d}. {service:50s} {format_time(time_sec)}")
    else:
        lines.append("Service timing data unavailable")

    return "\n".join(lines)


def format_top_services(services: Optional[List[Tuple[float, str]]], top_n: int) -> str:
    """
    Format a list of top N slowest services.

    Args:
        services: List of (time, service_name) tuples
        top_n: Number of services to display

    Returns:
        Formatted string with service list
    """
    if not services or len(services) == 0:
        return "No service timing data available."

    lines = [f"Top {min(top_n, len(services))} slowest services:", ""]
    
    for i, (time_sec, service) in enumerate(services[:top_n], 1):
        lines.append(f"  {i:2d}. {service:50s} {format_time(time_sec)}")

    return "\n".join(lines)


def format_critical_chain(chain_output: Optional[str]) -> str:
    """
    Format critical chain output for display.

    Args:
        chain_output: Raw output from systemd-analyze critical-chain

    Returns:
        Formatted critical chain string
    """
    if not chain_output:
        return "Critical chain data unavailable."

    # Return the raw output with some basic formatting
    # The critical-chain output is already reasonably formatted by systemd
    return chain_output


def format_raw(time_data: Optional[Dict[str, float]], 
               services: Optional[List[Tuple[float, str]]],
               chain_output: Optional[str]) -> str:
    """
    Format raw data as JSON-like structured output.

    Args:
        time_data: Dictionary with boot time data
        services: List of (time, service_name) tuples
        chain_output: Raw critical chain output

    Returns:
        JSON-formatted string with raw data
    """
    raw_data: Dict = {}

    if time_data:
        raw_data['boot_time'] = {k: format_time(v) for k, v in time_data.items()}

    if services:
        raw_data['services'] = [
            {'time': format_time(time_sec), 'time_seconds': time_sec, 'unit': unit}
            for time_sec, unit in services
        ]

    if chain_output:
        raw_data['critical_chain'] = chain_output

    return json.dumps(raw_data, indent=2)


def get_boot_summary() -> Tuple[Optional[Dict[str, float]], Optional[List[Tuple[float, str]]], Optional[str]]:
    """
    Collect boot performance data from systemd-analyze.

    Returns:
        Tuple of (time_data, services, critical_chain)
        Each element may be None if unavailable
    """
    if not is_systemd_available():
        return None, None, None

    time_data = run_systemd_analyze_time()
    services = run_systemd_analyze_blame()
    chain_output = run_systemd_analyze_critical_chain()

    return time_data, services, chain_output
