import json
import re
import subprocess
import sys

import pytest

from tools.evaluate_local_asr import evaluate_manifest


def write_manifest(tmp_path, rows):
    manifest = tmp_path / "cases.json"
    manifest.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return manifest


def test_reports_weighted_cohorts_and_never_reports_original_text(tmp_path):
    manifest = write_manifest(tmp_path, [
        {"wav": "first.wav", "reference": "打开 Safari！", "cohort": "mixed"},
        {"wav": "second.wav", "reference": "这个音乐", "cohort": "mixed"},
        {"wav": "other.wav", "reference": "音量", "cohort": "quiet"},
    ])
    hypotheses = {"first.wav": "打開 ＳＡＦＡＲＩ", "second.wav": "这个",
                  "other.wav": "音量呀"}
    result = evaluate_manifest(manifest, lambda path: hypotheses[path.relative_to(tmp_path).name])
    assert result["cohorts"] == {
        "mixed": {"samples": 2, "failed": 0, "tokens": 7, "errors": 2, "error_rate": 2 / 7},
        "quiet": {"samples": 1, "failed": 0, "tokens": 2, "errors": 1, "error_rate": 0.5},
    }
    assert "Safari" not in str(result) and "first.wav" not in str(result)


def test_failed_transcription_invalidates_group_rate(tmp_path):
    manifest = write_manifest(tmp_path, [
        {"wav": "quiet.wav", "reference": "现在几点", "cohort": "quiet"},
    ])

    def failed(_):
        raise RuntimeError("隐私正文不得写入报告")

    result = evaluate_manifest(manifest, failed)
    assert result["cohorts"]["quiet"] == {
        "samples": 1, "failed": 1, "tokens": 0, "errors": 0, "error_rate": None,
    }
    assert "隐私正文" not in str(result)


def test_invalid_manifest_rejected_before_processing_first_clip(tmp_path):
    manifest = write_manifest(tmp_path, [
        {"wav": "ok.wav", "reference": "音乐", "cohort": "quiet"},
        {"wav": "invalid.wav", "reference": "？", "cohort": "office55"},
    ])
    with pytest.raises(ValueError, match=re.escape("第 2 项")):
        evaluate_manifest(manifest, lambda _: pytest.fail("无效清单不应触发转写"))


def test_cli_uses_nonzero_for_failed_clip_and_does_not_echo_path(tmp_path):
    manifest = write_manifest(tmp_path, [
        {"wav": "private-do-not-print.wav", "reference": "音乐", "cohort": "quiet"},
    ])
    result = subprocess.run([sys.executable, "-m", "tools.evaluate_local_asr", str(manifest)],
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 1
    assert json.loads(result.stdout)["cohorts"]["quiet"]["failed"] == 1
    assert "private-do-not-print.wav" not in result.stdout + result.stderr


@pytest.mark.parametrize("office_failed", [False, True])
def test_office55_keeps_weighted_counts_separate_from_other_conditions(tmp_path, office_failed):
    manifest = write_manifest(tmp_path, [
        {"wav": "office-a.wav", "reference": "音量", "cohort": "office55"},
        {"wav": "quiet.wav", "reference": "时间", "cohort": "quiet"},
        {"wav": "office-b.wav", "reference": "打开屏幕护眼", "cohort": "office55"},
        {"wav": "cafe.wav", "reference": "静音", "cohort": "cafe65"},
    ])

    def transcribe(path):
        if office_failed and path.name == "office-b.wav":
            raise RuntimeError("fixture unreadable")
        return {"office-a.wav": "电量", "office-b.wav": "打开屏幕护眼",
                "quiet.wav": "时间", "cafe.wav": ""}[path.name]

    cohorts = evaluate_manifest(manifest, transcribe)["cohorts"]
    assert cohorts["office55"] == {
        "samples": 2, "failed": int(office_failed), "tokens": 2 if office_failed else 8,
        "errors": 1, "error_rate": None if office_failed else 1 / 8,
    }
    assert cohorts["quiet"] == {"samples": 1, "failed": 0, "tokens": 2, "errors": 0,
                                 "error_rate": 0.0}
    assert cohorts["cafe65"] == {"samples": 1, "failed": 0, "tokens": 2, "errors": 2,
                                  "error_rate": 1.0}
