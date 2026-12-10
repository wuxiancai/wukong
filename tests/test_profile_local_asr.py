from tools import profile_local_asr as profile


def test_duration_parser_accepts_only_whisper_timing_names():
    lines = (
        "whisper_print_timings:     load time = 243.68 ms\n"
        "whisper_print_timings:   encode time = 433.68 ms / 1 runs\n"
        "whisper_print_timings:   decode time = 0.0 ms\n"
        "whisper_print_timings:    total time = 974.93 ms\n"
        "whisper_print_timings: unknown private line = 999 ms\n"
        "not_whisper: prompt time = 80.0 ms\n"
    )
    assert profile.parse_timings(lines) == {
        "load_ms": 243.68, "encode_ms": 433.68, "decode_ms": 0.0, "total_ms": 974.93,
    }


def test_cli_rejects_invalid_run_count_without_generating_audio(monkeypatch):
    monkeypatch.setattr(profile, "measure", lambda *_: (_ for _ in ()).throw(AssertionError("测量不应启动")))
    import pytest
    with pytest.raises(SystemExit) as exc:
        profile.main([".", "--runs", "0"])
    assert exc.value.code == 2
