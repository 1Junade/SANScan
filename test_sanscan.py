import unittest # test tool
from unittest.mock import patch # swap real functions for fakes
import SANScan # load script to test functions

class TestKeyTime(unittest.TestCase):
    def test_zero_time_is_unknown(self):
        # fake registry so the last written time is 0
        with patch("SANScan.winreg.QueryInfoKey") as fakeInfo:
            fakeInfo.return_value = (0, 0, 0)
            self.assertEqual(SANScan.KeyTime("anything"), "Unknown")
            
class TestRunKeys(unittest.TestCase):
    def test_missing_run_key_is_none(self):
        # fake OpenKey to act like key does not exist
        with patch("SANScan.winreg.OpenKey") as fakeOpen:
            fakeOpen.side_effect = FileNotFoundError
            self.assertEqual(SANScan.RunKeys("random", "meow"), (None, None))
            
if __name__ == "__main__":
    unittest.main()