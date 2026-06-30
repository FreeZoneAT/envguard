import unittest
from envguard import parse_env, compare


class TestParseEnv(unittest.TestCase):
    def test_basic_key_value(self):
        self.assertEqual(parse_env("KEY=value"), {"KEY": "value"})

    def test_blank_and_comment_lines_ignored(self):
        text = "\n# comment\n   \n  # another\n"
        self.assertEqual(parse_env(text), {})

    def test_export_prefix_stripped(self):
        self.assertEqual(parse_env("export KEY=value"), {"KEY": "value"})

    def test_no_equals_line_skipped(self):
        self.assertEqual(parse_env("NOEQUALS"), {})

    def test_key_and_value_stripped(self):
        self.assertEqual(parse_env("  KEY  =  value  "), {"KEY": "value"})

    def test_quoted_values_preserve_spaces_and_hash(self):
        self.assertEqual(parse_env("KEY='hello world # comment'"), {"KEY": "hello world # comment"})
        self.assertEqual(parse_env('KEY="hello world # comment"'), {"KEY": "hello world # comment"})

    def test_unquoted_inline_comment_stripped(self):
        self.assertEqual(parse_env("KEY=value # comment"), {"KEY": "value"})
        self.assertEqual(parse_env("KEY=value#no_space"), {"KEY": "value#no_space"})
        self.assertEqual(parse_env("KEY=  val  # cmt  "), {"KEY": "val"})

    def test_equals_inside_value_preserved(self):
        self.assertEqual(parse_env("KEY=val=ue"), {"KEY": "val=ue"})

    def test_last_wins_duplicate_keys(self):
        text = "KEY=first\nKEY=second"
        self.assertEqual(parse_env(text), {"KEY": "second"})

    def test_empty_key_line_skipped(self):
        self.assertEqual(parse_env("=foo"), {})

    def test_empty_value_becomes_empty_string(self):
        self.assertEqual(parse_env("KEY="), {"KEY": ""})
        self.assertEqual(parse_env('KEY=""'), {"KEY": ""})

    def test_comprehensive_parse(self):
        text = """# Header comment
export DB_HOST=localhost
DB_PORT=5432 # default port
API_KEY='secret#123'
EMPTY_VAL=
INVALID_LINE
=bad_key
MULTI_EQUALS=a=b=c
"""
        expected = {
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "API_KEY": "secret#123",
            "EMPTY_VAL": "",
            "MULTI_EQUALS": "a=b=c",
        }
        self.assertEqual(parse_env(text), expected)


class TestCompare(unittest.TestCase):
    def test_missing_keys(self):
        res = compare({"A": "1", "B": "2"}, {"B": "2"})
        self.assertEqual(res["missing"], ["A"])
        self.assertEqual(res["extra"], [])
        self.assertEqual(res["empty"], [])
        self.assertEqual(res["ok"], ["B"])

    def test_extra_keys(self):
        res = compare({"A": "1"}, {"A": "1", "B": "2"})
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["extra"], ["B"])
        self.assertEqual(res["empty"], [])
        self.assertEqual(res["ok"], ["A"])

    def test_empty_values(self):
        res = compare({"A": "1", "B": "2"}, {"A": "", "B": "2"})
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["extra"], [])
        self.assertEqual(res["empty"], ["A"])
        self.assertEqual(res["ok"], ["B"])

    def test_clean_no_drift(self):
        res = compare({"X": "10", "Y": "20"}, {"X": "10", "Y": "20"})
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["extra"], [])
        self.assertEqual(res["empty"], [])
        self.assertEqual(res["ok"], ["X", "Y"])

    def test_all_categories_combined(self):
        example = {"A": "1", "B": "2", "C": "3", "D": "4"}
        actual = {"B": "", "C": "3", "E": "5"}
        res = compare(example, actual)
        self.assertEqual(res["missing"], ["A", "D"])
        self.assertEqual(res["extra"], ["E"])
        self.assertEqual(res["empty"], ["B"])
        self.assertEqual(res["ok"], ["C"])

    def test_results_are_sorted(self):
        example = {"Z": "1", "A": "2", "M": "3"}
        actual = {"Z": "", "A": "2", "M": "3", "B": "4"}
        res = compare(example, actual)
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["extra"], ["B"])
        self.assertEqual(res["empty"], ["Z"])
        self.assertEqual(res["ok"], ["A", "M"])


if __name__ == "__main__":
    unittest.main()
