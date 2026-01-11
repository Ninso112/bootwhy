"""
Tests for systemd_integration module.

This module tests the parsing and integration functions using mocked subprocess outputs.
"""

import unittest
from unittest.mock import MagicMock, patch

from bootwhy.systemd_integration import (
    is_systemd_available,
    run_systemd_analyze_blame,
    run_systemd_analyze_critical_chain,
    run_systemd_analyze_time,
)


class TestSystemdIntegration(unittest.TestCase):
    """Test cases for systemd_integration module."""

    @patch('bootwhy.systemd_integration.shutil.which')
    def test_is_systemd_available_true(self, mock_which):
        """Test is_systemd_available returns True when systemd-analyze exists."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        self.assertTrue(is_systemd_available())

    @patch('bootwhy.systemd_integration.shutil.which')
    def test_is_systemd_available_false(self, mock_which):
        """Test is_systemd_available returns False when systemd-analyze doesn't exist."""
        mock_which.return_value = None
        self.assertFalse(is_systemd_available())

    @patch('bootwhy.systemd_integration.shutil.which')
    @patch('bootwhy.systemd_integration.subprocess.run')
    def test_run_systemd_analyze_time_success(self, mock_run, mock_which):
        """Test parsing systemd-analyze time output."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = """Startup finished in 12.345s (kernel) + 10.234s (userspace) = 22.579s
graphical.target reached after 10.234s in userspace
"""
        mock_run.return_value = mock_result

        data = run_systemd_analyze_time()
        self.assertIsNotNone(data)
        self.assertIn('total', data)
        self.assertIn('kernel', data)
        self.assertIn('userspace', data)
        self.assertAlmostEqual(data['total'], 22.579, places=2)
        self.assertAlmostEqual(data['kernel'], 12.345, places=2)
        self.assertAlmostEqual(data['userspace'], 10.234, places=2)

    @patch('bootwhy.systemd_integration.shutil.which')
    @patch('bootwhy.systemd_integration.subprocess.run')
    def test_run_systemd_analyze_time_with_minutes(self, mock_run, mock_which):
        """Test parsing systemd-analyze time output with minutes."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = """Startup finished in 1min 30.123s (kernel) + 45.678s (userspace) = 2min 15.801s
"""
        mock_run.return_value = mock_result

        data = run_systemd_analyze_time()
        self.assertIsNotNone(data)
        self.assertAlmostEqual(data['kernel'], 90.123, places=2)
        self.assertAlmostEqual(data['userspace'], 45.678, places=2)
        self.assertAlmostEqual(data['total'], 135.801, places=2)

    @patch('bootwhy.systemd_integration.shutil.which')
    def test_run_systemd_analyze_time_no_systemd(self, mock_which):
        """Test run_systemd_analyze_time returns None when systemd-analyze unavailable."""
        mock_which.return_value = None
        data = run_systemd_analyze_time()
        self.assertIsNone(data)

    @patch('bootwhy.systemd_integration.shutil.which')
    @patch('bootwhy.systemd_integration.subprocess.run')
    def test_run_systemd_analyze_time_failure(self, mock_run, mock_which):
        """Test run_systemd_analyze_time returns None on subprocess failure."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_run.return_value = mock_result

        data = run_systemd_analyze_time()
        self.assertIsNone(data)

    @patch('bootwhy.systemd_integration.shutil.which')
    @patch('bootwhy.systemd_integration.subprocess.run')
    def test_run_systemd_analyze_blame_success(self, mock_run, mock_which):
        """Test parsing systemd-analyze blame output."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = """5.123s NetworkManager-wait-online.service
2.456s systemd-udev-settle.service
1.234s plymouth-quit-wait.service
0.890s systemd-journal-flush.service
0.567s systemd-tmpfiles-setup.service
"""
        mock_run.return_value = mock_result

        services = run_systemd_analyze_blame()
        self.assertIsNotNone(services)
        self.assertEqual(len(services), 5)
        # Check that services are sorted by time (descending)
        self.assertEqual(services[0][1], "NetworkManager-wait-online.service")
        self.assertAlmostEqual(services[0][0], 5.123, places=2)
        self.assertEqual(services[-1][1], "systemd-tmpfiles-setup.service")
        self.assertAlmostEqual(services[-1][0], 0.567, places=2)

    @patch('bootwhy.systemd_integration.shutil.which')
    @patch('bootwhy.systemd_integration.subprocess.run')
    def test_run_systemd_analyze_blame_with_minutes(self, mock_run, mock_which):
        """Test parsing systemd-analyze blame output with minutes."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = """1min 30.123s slow-service.service
45.678s fast-service.service
"""
        mock_run.return_value = mock_result

        services = run_systemd_analyze_blame()
        self.assertIsNotNone(services)
        self.assertEqual(len(services), 2)
        self.assertAlmostEqual(services[0][0], 90.123, places=2)
        self.assertEqual(services[0][1], "slow-service.service")
        self.assertAlmostEqual(services[1][0], 45.678, places=2)

    @patch('bootwhy.systemd_integration.shutil.which')
    def test_run_systemd_analyze_blame_no_systemd(self, mock_which):
        """Test run_systemd_analyze_blame returns None when systemd-analyze unavailable."""
        mock_which.return_value = None
        services = run_systemd_analyze_blame()
        self.assertIsNone(services)

    @patch('bootwhy.systemd_integration.shutil.which')
    @patch('bootwhy.systemd_integration.subprocess.run')
    def test_run_systemd_analyze_critical_chain_success(self, mock_run, mock_which):
        """Test run_systemd_analyze_critical_chain returns output."""
        mock_which.return_value = "/usr/bin/systemd-analyze"
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = """The time after the unit is active or started is printed after the "@" character.
The time the unit takes to start is printed after the "+" character.

graphical.target @10.234s
└─multi-user.target @10.234s
  └─NetworkManager-wait-online.service @5.123s +5.111s
"""
        mock_run.return_value = mock_result

        output = run_systemd_analyze_critical_chain()
        self.assertIsNotNone(output)
        self.assertIn("graphical.target", output)
        self.assertIn("NetworkManager-wait-online.service", output)

    @patch('bootwhy.systemd_integration.shutil.which')
    def test_run_systemd_analyze_critical_chain_no_systemd(self, mock_which):
        """Test run_systemd_analyze_critical_chain returns None when systemd-analyze unavailable."""
        mock_which.return_value = None
        output = run_systemd_analyze_critical_chain()
        self.assertIsNone(output)


if __name__ == '__main__':
    unittest.main()
