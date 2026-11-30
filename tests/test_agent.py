"""Unit tests for sie_agent against a temp fixture data dir -- no real
pipeline re-run needed. The real-TEP investigation (NB06) lives in the
notebook, same split as every other phase's tests."""

import json

import pytest

from sie_agent.evaluation import grounded
from sie_agent.graph import build_graph
from sie_agent.narrate import narrate, render_prompt
from sie_agent.tools import Evidence, gather_evidence


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "health_check_eval.json").write_text(
        json.dumps(
            {
                "real_tep": {
                    "bias": {"detect_rate": 1.0, "fp_rate": 0.0, "n": 1},
                    "drift": {"detect_rate": 1.0, "fp_rate": 0.8, "n": 5},
                },
                "known_limitation_detectors": ["drift", "noise_increase"],
            }
        )
    )
    (tmp_path / "disambiguation_eval.json").write_text(
        json.dumps(
            {
                "instrument": {
                    "bias/xmeas_13": {"count": 1, "class": "instrument"},
                    "noise_increase/xmeas_9": {"count": 0, "class": "none"},
                },
                "process": {"IDV1": {"count": 4, "class": "process"}},
            }
        )
    )
    (tmp_path / "contamination_eval.json").write_text(
        json.dumps(
            {
                "false_alarm": {
                    "bias/xmeas_13": {
                        "prob_clean": 0.2,
                        "prob_faulted": 0.8,
                        "delta": 0.6,
                        "direction": "false_alarm",
                    }
                },
                "masking": {
                    "IDV1/stuck_at/xmeas_1": {"direction": "masked"},
                    "IDV1/stuck_at/xmeas_7": {"direction": "unchanged"},
                    "IDV1/bias/xmeas_1": {"direction": "unchanged"},
                },
            }
        )
    )
    return tmp_path


def test_gather_evidence_robust_case(data_dir):
    ev = gather_evidence("xmeas_13", "bias", data_dir=data_dir)
    assert ev.health_check == {"detect_rate": 1.0, "fp_rate": 0.0, "n": 1}
    assert ev.disambiguation == {"count": 1, "class": "instrument"}
    assert ev.contamination["direction"] == "false_alarm"
    assert ev.caveats == []


def test_gather_evidence_known_limitation_caveat(data_dir):
    ev = gather_evidence("xmeas_9", "noise_increase", data_dir=data_dir)
    assert any("known real-data limitation" in c for c in ev.caveats)


def test_gather_evidence_disambiguation_mismatch_caveat(data_dir):
    ev = gather_evidence("xmeas_9", "noise_increase", data_dir=data_dir)
    assert any("classified this case as 'none'" in c for c in ev.caveats)


def test_gather_evidence_masking_caveat(data_dir):
    ev = gather_evidence(fault_type="stuck_at", data_dir=data_dir)
    assert any("masked a real" in c and "1/2" in c for c in ev.caveats)


def test_gather_evidence_no_masking_caveat_for_clean_fault_type(data_dir):
    ev = gather_evidence("xmeas_1", "bias", data_dir=data_dir)
    assert not any("masked a real" in c for c in ev.caveats)


def test_gather_evidence_missing_files_degrades_gracefully(tmp_path):
    ev = gather_evidence("xmeas_1", "bias", data_dir=tmp_path)
    assert ev.health_check is None
    assert ev.disambiguation is None
    assert ev.contamination is None
    assert ev.caveats == []


def test_render_prompt_contains_evidence():
    ev = Evidence(channel="xmeas_13", fault_type="bias", caveats=["a caveat"])
    prompt = render_prompt(ev)
    assert "xmeas_13" in prompt
    assert "bias" in prompt
    assert "a caveat" in prompt


def test_narrate_dry_run_returns_rendered_prompt():
    ev = Evidence(channel="xmeas_13", fault_type="bias")
    result = narrate(ev, dry_run=True)
    assert result["source"] == "dry_run"
    assert result["text"] == render_prompt(ev)


def test_narrate_falls_back_when_unreachable():
    ev = Evidence(channel="xmeas_13", fault_type="bias")
    result = narrate(ev, timeout=1)
    assert result["source"] == "fallback"
    assert result["text"] == render_prompt(ev)


def test_grounded_true_when_channel_and_fault_type_present():
    ev = Evidence(channel="xmeas_13", fault_type="bias")
    assert grounded("the xmeas_13 channel shows a bias fault", ev)


def test_grounded_false_when_channel_missing():
    ev = Evidence(channel="xmeas_13", fault_type="bias")
    assert not grounded("this channel shows a bias fault", ev)


def test_graph_runs_end_to_end(data_dir):
    def gatherer(channel, fault_type, fault_number):
        return gather_evidence(channel, fault_type, fault_number, data_dir=data_dir)

    graph = build_graph(gatherer=gatherer)
    out = graph.invoke(
        {"channel": "xmeas_13", "fault_type": "bias", "dry_run": True},
        {"configurable": {"thread_id": "t1"}},
    )
    assert out["narrative"]["source"] == "dry_run"
    assert grounded(out["narrative"]["text"], Evidence(**out["evidence"]))
