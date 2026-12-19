import unittest # test tool
from unittest.mock import patch # swap real functions for fakes
import SANScan # load script to test functions

class TestKeyTime(unittest.TestCase):
    def test_zero_time_is_unknown(self):
        # fake registry so the last written time is 0
        with patch("SANScan.winreg.QueryInfoKey") as fakeInfo:
            fakeInfo.return_value = (0, 0, 0)
            self.assertEqual(SANScan.KeyTime("anything"), "Unknown")

if __name__ == "__main__":
    unittest.main()