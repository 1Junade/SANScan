import unittest # test tool
from unittest.mock import patch # swap real functions for fakes
import SANScan # load script to test functions

class TestKeyTime(unittest.TestCase):
    def test_zero_time_is_unknown(self):
        # fake registry so the last written time is 0
        with patch("SANScan.winreg.QueryInfoKey") as fakeInfo:
            fakeInfo.return_value = (0, 0, 0)
            self.assertEqual(SANScan.KeyTime("anything"), "Unknown")

    def test_keytime_real_date(self):
        # fake a real FILETIME, ticks since Jan 1 1601
        with patch("SANScan.winreg.QueryInfoKey") as fakeInfo:
            fakeInfo.return_value = (0, 0, 134419286730000000)
            self.assertEqual(SANScan.KeyTime("anything"), "2026-12-16 21:04:33 UTC")

class TestRunKeys(unittest.TestCase):
    def test_missing_run_key_is_none(self):
        # fake OpenKey to act like key does not exist
        with patch("SANScan.winreg.OpenKey") as fakeOpen:
            fakeOpen.side_effect = FileNotFoundError
            self.assertEqual(SANScan.RunKeys("random", "meow"), (None, None))

    def test_empty_run_key_is_empty_dict(self):
        # fake empty key, opens fine with 0 values
        with patch("SANScan.winreg.OpenKey"), patch("SANScan.winreg.QueryInfoKey") as fakeInfo:
            fakeInfo.return_value = (0, 0, 0) # set fake values to 0
            self.assertEqual(SANScan.RunKeys("fake", "fake"), ({}, "Unknown"))
            
    def test_non_text_value_is_kept(self):
        # fake a key with one value that is bytes, not text
        with patch("SANScan.winreg.OpenKey"), patch("SANScan.winreg.QueryInfoKey") as fakeInfo, patch("SANScan.winreg.EnumValue") as fakeEnum:
            fakeInfo.return_value = (0, 1, 0) # 1 value, time 0
            fakeEnum.return_value = ("Bad", b"\xff", 3) # name, raw bytes not text, type
            self.assertEqual(SANScan.RunKeys("fake", "fake"), ({"Bad": "Not text: b'\\xff'"}, "Unknown"))

    def test_locked_run_key_is_denied(self):
        # fake locked key
        with patch("SANScan.winreg.OpenKey") as fakeOpen:
            fakeOpen.side_effect = PermissionError
            self.assertEqual(SANScan.RunKeys("random", "randy"), ("denied", None))

class TestRunMRU(unittest.TestCase):
    def test_mru_strips_slash_one(self):
        # fake a RunMRU key with one entry that ends in \1
        with patch("SANScan.winreg.OpenKey"), patch("SANScan.winreg.QueryInfoKey") as fakeInfo, patch("SANScan.winreg.EnumValue") as fakeEnum:
            fakeInfo.return_value = (0, 1, 0) # 1 value 0 time
            fakeEnum.return_value = ("a", r"cmd\1", 1) # letter, what was typed, type
            self.assertEqual(SANScan.RunMRU(), ({"a": "cmd"}, "", "Unknown"))

if __name__ == "__main__":
    unittest.main()