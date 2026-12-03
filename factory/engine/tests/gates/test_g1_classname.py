"""G1 (feature-openspec.md section 4B.4.a): a failed test keeps its JUnit classname, so the router can map it to a test file.
The test-report file keeps the schema's three fields; the classname stays in memory on TestReport."""

import json

from factory_engine import gates

JUNIT = """<?xml version="1.0"?>
<testsuite>
  <testcase classname="tests.billing.test_invoice" name="test_total_rounds"><failure message="off by one"/></testcase>
  <testcase classname="tests.billing.test_invoice" name="test_tax_ok"/>
  <testcase classname="tests.web.test_page" name="test_renders"><error message="boom"/></testcase>
</testsuite>
"""


def test_a_failed_test_keeps_its_classname_and_a_passing_one_is_not_listed(tmp_path):
    f = tmp_path / "junit.xml"
    f.write_text(JUNIT)
    report = gates.parse_junit([f])
    assert report.failed == ["test_total_rounds", "test_renders"]
    assert report.classnames == {"test_total_rounds": "tests.billing.test_invoice",
                                 "test_renders": "tests.web.test_page"}
    assert "test_tax_ok" not in report.classnames


def test_the_test_report_file_keeps_only_the_schema_fields(tmp_path):
    f = tmp_path / "junit.xml"
    f.write_text(JUNIT)
    out = gates.write_test_report([f], tmp_path / "test-report.json")
    doc = json.loads(out.read_text())
    assert set(doc.keys()) == {"schema_version", "total", "failed"}, doc
    assert "classnames" not in json.dumps(doc)
