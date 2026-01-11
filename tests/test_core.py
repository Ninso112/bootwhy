"""
Tests for core module.

This module tests the formatting and data aggregation functions.
"""

import unittest

from bootwhy.core import (
    format_critical_chain,
    format_raw,
    format_summary,
    format_time,
    format_top_services,
)


class TestCore(unittest.TestCase):
    """Test cases for core module."""

    def test_format_time_seconds(self):
        """Test formatting time less than 60 seconds."""
        self.assertEqual(format_time(5.234), "5.234s")
        self.assertEqual(format_time(0.123), "0.123s")
        self.assertEqual(format_time(59.999), "59.999s")

    def test_format_time_minutes(self):
        """Test formatting time greater than or equal to 60 seconds."""
        self.assertEqual(format_time(60), "1m 0.000s")
        self.assertEqual(format_time(90.123), "1m 30.123s")
        self.assertEqual(format_time(125.456), "2m 5.456s")
        self.assertEqual(format_time(3661.789), "61m 1.789s")

    def test_format_summary_with_data(self):
        """Test format_summary with complete data."""
        time_data = {
            'total': 22.579,
            'kernel': 12.345,
            'userspace': 10.234
        }
        services = [
            (5.123, "NetworkManager-wait-online.service"),
            (2.456, "systemd-udev-settle.service"),
            (1.234, "plymouth-quit-wait.service"),
        ]

        output = format_summary(time_data, services, top_n=3)
        self.assertIn("Total boot time", output)
        self.assertIn("22.579s", output)
        self.assertIn("Kernel", output)
        self.assertIn("Userspace", output)
        self.assertIn("NetworkManager-wait-online.service", output)
        self.assertIn("Top 3 slowest services", output)

    def test_format_summary_no_time_data(self):
        """Test format_summary without time data."""
        services = [
            (5.123, "test.service"),
        ]

        output = format_summary(None, services, top_n=5)
        self.assertIn("Boot time data unavailable", output)
        self.assertIn("test.service", output)

    def test_format_summary_no_services(self):
        """Test format_summary without service data."""
        time_data = {
            'total': 22.579,
        }

        output = format_summary(time_data, None, top_n=5)
        self.assertIn("Total boot time", output)
        self.assertIn("Service timing data unavailable", output)

    def test_format_top_services(self):
        """Test format_top_services."""
        services = [
            (5.123, "service1.service"),
            (2.456, "service2.service"),
            (1.234, "service3.service"),
        ]

        output = format_top_services(services, top_n=3)
        self.assertIn("Top 3 slowest services", output)
        self.assertIn("service1.service", output)
        self.assertIn("service2.service", output)
        self.assertIn("service3.service", output)
        self.assertIn("5.123s", output)

    def test_format_top_services_empty(self):
        """Test format_top_services with empty list."""
        output = format_top_services(None, top_n=5)
        self.assertIn("No service timing data available", output)

        output = format_top_services([], top_n=5)
        self.assertIn("No service timing data available", output)

    def test_format_top_services_less_than_top_n(self):
        """Test format_top_services when fewer services than top_n."""
        services = [
            (5.123, "service1.service"),
            (2.456, "service2.service"),
        ]

        output = format_top_services(services, top_n=10)
        self.assertIn("Top 2 slowest services", output)
        self.assertIn("service1.service", output)
        self.assertIn("service2.service", output)

    def test_format_critical_chain(self):
        """Test format_critical_chain."""
        chain_output = """graphical.target @10.234s
└─multi-user.target @10.234s
  └─NetworkManager-wait-online.service @5.123s +5.111s
"""

        output = format_critical_chain(chain_output)
        self.assertEqual(output, chain_output)
        self.assertIn("graphical.target", output)

    def test_format_critical_chain_none(self):
        """Test format_critical_chain with None input."""
        output = format_critical_chain(None)
        self.assertIn("Critical chain data unavailable", output)

    def test_format_raw(self):
        """Test format_raw output."""
        time_data = {
            'total': 22.579,
            'kernel': 12.345,
            'userspace': 10.234
        }
        services = [
            (5.123, "service1.service"),
            (2.456, "service2.service"),
        ]
        chain_output = "test chain output"

        output = format_raw(time_data, services, chain_output)
        self.assertIn("boot_time", output)
        self.assertIn("services", output)
        self.assertIn("critical_chain", output)
        self.assertIn("service1.service", output)
        self.assertIn("22.579s", output)

    def test_format_raw_partial_data(self):
        """Test format_raw with partial data."""
        time_data = {'total': 22.579}
        services = None
        chain_output = None

        output = format_raw(time_data, services, chain_output)
        self.assertIn("boot_time", output)
        self.assertNotIn("services", output)
        self.assertNotIn("critical_chain", output)


if __name__ == '__main__':
    unittest.main()
