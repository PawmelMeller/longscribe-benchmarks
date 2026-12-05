"""Checks added in 1.4.5: no blanket "every limit from a vendor page" claim, blind AI re-implementation not called
independent replication, and every key finding carries its own citation context."""
import html
import re
from pathlib import Path

PAGE = html.unescape((Path(__file__).resolve().parents[1] / "report" / "index.html").read_text(encoding="utf-8"))
BODY = PAGE.split('id="changes"', 1)[0]


def test_introduction_states_the_own_code_exception():
    assert "Every price and limit comes from the vendor's own public page" not in BODY
    assert "known only from LongScribe's own code" in BODY


def test_blind_reimplementation_is_not_called_independent_replication():
    assert "independently replicated" not in BODY
    assert "Technically, yes" not in BODY
    assert "No independent external replication" in BODY


def test_every_key_finding_has_sample_limitation_and_data_file():
    findings = re.findall(r'<li id="(finding-[a-z0-9-]+)">(.*?)</li>', BODY, re.S)
    assert len(findings) >= 10
    for fid, text in findings:
        assert "Main limitation:" in text and "plan × workload results" in text, fid
        assert re.search(r'Data: <a href="[a-z_]+\.csv(\?v=[0-9.]+)?">', text), fid
