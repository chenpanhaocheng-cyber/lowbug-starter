import unittest
from pathlib import Path
from check_report import lint, sections

ROOT = Path(__file__).resolve().parent


class LintTests(unittest.TestCase):
    def test_complete_demo(self):
        self.assertTrue(lint((ROOT / "examples/report.md").read_text())["valid"])

    def test_incomplete_and_contradictory(self):
        result = lint((ROOT / "examples/bad-report.md").read_text())
        self.assertFalse(result["valid"])
        self.assertTrue(any("冲突" in issue for issue in result["issues"]))
        self.assertTrue(any("复现步骤" in issue for issue in result["issues"]))

    def test_unknown_field(self):
        # Replace known content without changing the other sections.
        sample = (ROOT / "examples/report.md").read_text()
        sample = sample.replace("示例网站，开发浏览器，未接入真实系统。", "未知")
        self.assertFalse(lint(sample)["valid"])

    def test_fenced_heading_is_not_real_section(self):
        fence = chr(96)*3
        text = f"## 环境\n实际环境\n{fence}\n## 复现步骤\n示例\n{fence}"
        self.assertNotIn("复现步骤", sections(text))
        self.assertIn("环境", sections(text))

    def test_invalid_status(self):
        report = (ROOT / "examples/report.md").read_text().replace("NOT_RUN", "DONE")
        self.assertFalse(lint(report)["valid"])


if __name__ == "__main__":
    unittest.main()
