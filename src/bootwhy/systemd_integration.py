"""
Integration with systemd-analyze commands.

This module provides functions to execute systemd-analyze commands
and parse their outputs into structured data.
"""

import re
import shutil
import subprocess
from typing import Dict, List, Optional, Tuple


# Timeout for subprocess calls (in seconds)
SUBPROCESS_TIMEOUT = 10


def _check_systemd_analyze() -> bool:
    """Check if systemd-analyze command is available."""
    return shutil.which("systemd-analyze") is not None


def _parse_time_value(time_str: str) -> float:
    """
    Parse time string from systemd-analyze output to seconds (float).

    Handles formats like:
    - "5.234s" -> 5.234
    - "1min 30.123s" -> 90.123
    - "30.123s" -> 30.123
    """
    time_str = time_str.strip()
    total_seconds = 0.0

    # Match minutes: "1min" or "1 min"
    minute_match = re.search(r'(\d+(?:\.\d+)?)\s*min', time_str, re.IGNORECASE)
    if minute_match:
        total_seconds += float(minute_match.group(1)) * 60

    # Match seconds: "30.123s" or "30.123 s"
    second_match = re.search(r'(\d+(?:\.\d+)?)\s*s(?!\w)', time_str, re.IGNORECASE)
    if second_match:
        total_seconds += float(second_match.group(1))

    return total_seconds


def run_systemd_analyze_time() -> Optional[Dict[str, float]]:
    """
    Execute 'systemd-analyze time' and parse the output.

    Returns:
        Dictionary with keys: 'total', 'kernel', 'userspace'
        Returns None if command fails or systemd-analyze is unavailable.
    """
    if not _check_systemd_analyze():
        return None

    try:
        result = subprocess.run(
            ["systemd-analyze", "time"],
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT,
            check=False
        )

        if result.returncode != 0:
            return None

        output = result.stdout
        data: Dict[str, float] = {}

        # Parse kernel time (format: "Xs (kernel)" or "(kernel) + Xs")
        kernel_match = re.search(r'([\d.]+(?:min\s+)?[\d.]*s)\s*\(kernel\)', output, re.IGNORECASE)
        if not kernel_match:
            # Try alternative format: "(kernel) + Xs"
            kernel_match = re.search(r'\(kernel\)\s*\+\s*([\d.]+(?:min\s+)?[\d.]*s)', output, re.IGNORECASE)
        if kernel_match:
            data['kernel'] = _parse_time_value(kernel_match.group(1))

        # Parse userspace time (format: "Xs (userspace)" or "(kernel) + Xs (userspace)")
        userspace_match = re.search(r'([\d.]+(?:min\s+)?[\d.]*s)\s*\(userspace\)', output, re.IGNORECASE)
        if userspace_match:
            data['userspace'] = _parse_time_value(userspace_match.group(1))

        # Parse total boot time (after "=" sign, or calculate from components)
        total_match = re.search(r'=\s*([\d.]+(?:min\s+)?[\d.]*s)', output)
        if total_match:
            data['total'] = _parse_time_value(total_match.group(1))
        elif 'kernel' in data and 'userspace' in data:
            # Calculate total if not explicitly given
            data['total'] = data['kernel'] + data['userspace']
        else:
            # Fallback: try to parse from "Startup finished in X.XXXs"
            fallback_match = re.search(r'Startup finished in ([\d.]+(?:min\s+)?[\d.]*s)', output)
            if fallback_match:
                data['total'] = _parse_time_value(fallback_match.group(1))

        return data if data else None

    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return None


def run_systemd_analyze_blame() -> Optional[List[Tuple[float, str]]]:
    """
    Execute 'systemd-analyze blame' and parse the output.

    Returns:
        List of tuples (time_seconds, unit_name), sorted by time (descending).
        Returns None if command fails or systemd-analyze is unavailable.
    """
    if not _check_systemd_analyze():
        return None

    try:
        result = subprocess.run(
            ["systemd-analyze", "blame"],
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT,
            check=False
        )

        if result.returncode != 0:
            return None

        services: List[Tuple[float, str]] = []

        # Parse each line: "TIME UNIT" format
        for line in result.stdout.split('\n'):
            line = line.strip()
            if not line:
                continue

            # Match time and unit name (unit name may contain spaces, but typically doesn't)
            # Format is typically: "TIME UNIT" where TIME is like "5.234s" or "1min 30s"
            match = re.match(r'^([\d.]+(?:min\s+)?[\d.]*s)\s+(.+)$', line)
            if match:
                time_str = match.group(1)
                unit_name = match.group(2).strip()
                time_seconds = _parse_time_value(time_str)
                services.append((time_seconds, unit_name))

        # Sort by time (descending)
        services.sort(key=lambda x: x[0], reverse=True)
        return services

    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return None


def run_systemd_analyze_critical_chain() -> Optional[str]:
    """
    Execute 'systemd-analyze critical-chain' and return the output.

    Returns:
        Raw output string from critical-chain command.
        Returns None if command fails or systemd-analyze is unavailable.
    """
    if not _check_systemd_analyze():
        return None

    try:
        result = subprocess.run(
            ["systemd-analyze", "critical-chain"],
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT,
            check=False
        )

        if result.returncode != 0:
            return None

        output = result.stdout.strip()
        return output if output else None

    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return None


def is_systemd_available() -> bool:
    """
    Check if systemd-analyze is available on the system.

    Returns:
        True if systemd-analyze command is available, False otherwise.
    """
    return _check_systemd_analyze()
