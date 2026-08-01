import unittest

from src.procfs import parse_signal_mask, parse_status_text, parse_stat_line


class ProcfsParserTests(unittest.TestCase):
    def test_parse_status_text_reads_common_fields(self):
        sample = """Name:\tpython3\nState:\tS (sleeping)\nUid:\t1000\t1000\t1000\t1000\nGid:\t1000\t1000\t1000\t1000\nPPid:\t123\nThreads:\t3\nVmRSS:\t1024 kB\n"""
        parsed = parse_status_text(sample)
        self.assertEqual(parsed["Name"], "python3")
        self.assertEqual(parsed["State"], "S")
        self.assertEqual(parsed["Uid"], "1000")
        self.assertEqual(parsed["PPid"], "123")
        self.assertEqual(parsed["Threads"], "3")
        self.assertEqual(parsed["VmRSS"], "1024")

    def test_parse_stat_line_reads_core_fields(self):
        line = "1234 (python3) S 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41"
        parsed = parse_stat_line(line)
        self.assertEqual(parsed["pid"], 1234)
        self.assertEqual(parsed["comm"], "python3")
        self.assertEqual(parsed["state"], "S")
        self.assertEqual(parsed["ppid"], 1)
        self.assertEqual(parsed["priority"], 15)
        self.assertEqual(parsed["policy"], 38)

    def test_parse_signal_mask_decodes_known_names(self):
        names = parse_signal_mask("0x1")
        self.assertIn("SIGHUP", names)


if __name__ == "__main__":
    unittest.main()
