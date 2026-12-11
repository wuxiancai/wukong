"""App 学习元数据不替换、导出或导入原手工别名。"""

import json
from pathlib import Path

import alias_store as store
import pytest


def learned():
    return store.LearnedAppAlias("TextEdit", Path("/System/Applications/TextEdit.app"), "com.apple.TextEdit")


def test_learned_alias_uses_existing_private_file_and_is_exact_deletable(tmp_path):
    path = tmp_path / "aliases.json"
    store.save_alias("我的终端", "打开终端", path=path)
    store.save_learned_app_alias("打开文本编辑机", learned(), path=path)
    assert store.load_aliases(path) == {"我的终端": "打开终端"}
    assert store.resolve_alias("打开文本编辑机", path=path) is None
    assert store.load_learned_app_aliases(path) == {"打开文本编辑机": learned()}
    assert store.delete_learned_app_alias("打开文本编辑", path=path) is False
    assert store.delete_learned_app_alias("打开文本编辑机", path=path) is True
    assert store.load_learned_app_aliases(path) == {}
    assert store.load_aliases(path) == {"我的终端": "打开终端"}
    assert path.stat().st_mode & 0o777 == 0o600


def test_manual_conflicts_win_and_import_never_authorizes_a_learned_target(tmp_path):
    path = tmp_path / "aliases.json"
    store.save_learned_app_alias("打开文本编辑机", learned(), path=path)
    store.save_alias("打开文本编辑机", "打开终端", path=path)
    assert store.resolve_alias("打开文本编辑机", path=path) == "打开终端"
    assert store.load_learned_app_aliases(path) == {}
    with pytest.raises(store.AliasError, match="已存在"):
        store.save_learned_app_alias("打开文本编辑机", learned(), path=path)

    opened = "打开文字编辑机"
    store.save_learned_app_alias(opened, learned(), path=path)
    external, exported = tmp_path / "external.json", tmp_path / "exported.json"
    external.write_text(json.dumps({
        "version": 1, "aliases": {"报时吧": "现在几点"},
        "learned_apps": {"不能导入": {"name": "TextEdit", "path": str(learned().path), "bundle_id": learned().bundle_id}},
    }))
    store.import_alias_config(external, path=path)
    store.export_alias_config(exported, path=path)
    assert store.load_learned_app_aliases(path) == {opened: learned()}
    assert json.loads(exported.read_text()) == {
        "version": 1, "aliases": {"报时吧": "现在几点", "打开文本编辑机": "打开终端"},
    }


def test_write_failure_does_not_replace_prior_manual_data(tmp_path, monkeypatch):
    path = tmp_path / "aliases.json"
    store.save_alias("我的终端", "打开终端", path=path)
    baseline = path.read_bytes()
    def fail(*_a, **_k):
        raise OSError("fixture")
    monkeypatch.setattr(store.os, "replace", fail)
    with pytest.raises(store.AliasError, match="保存失败"):
        store.save_learned_app_alias("打开文本编辑机", learned(), path=path)
    assert path.read_bytes() == baseline


def test_manual_and_learning_writers_do_not_lose_each_others_updates(tmp_path, monkeypatch):
    import fcntl
    from threading import Event, Thread, current_thread

    path = tmp_path / "aliases.json"
    learner_has_snapshot, release_learner, manual_announced = Event(), Event(), Event()
    real_write, real_flock = store._atomic_write, fcntl.flock
    errors = []

    def pause_learner(*args, **kwargs):
        if current_thread().name == "learner":
            learner_has_snapshot.set()
            assert release_learner.wait(6)
        return real_write(*args, **kwargs)

    def observe_flock(descriptor, operation):
        if current_thread().name == "manual" and operation == fcntl.LOCK_EX:
            manual_announced.set()
        return real_flock(descriptor, operation)

    def write_learner():
        try:
            store.save_learned_app_alias("打开文本编集器", learned(), path=path)
        except Exception as exc:
            errors.append(exc)

    def write_manual():
        try:
            store.save_alias("我的终端", "打开终端", path=path)
        except Exception as exc:
            errors.append(exc)
        finally:
            manual_announced.set()

    monkeypatch.setattr(store, "_atomic_write", pause_learner)
    monkeypatch.setattr(fcntl, "flock", observe_flock)
    first = Thread(target=write_learner, name="learner")
    second = Thread(target=write_manual, name="manual")
    first.start()
    assert learner_has_snapshot.wait(6)
    second.start()
    try:
        assert manual_announced.wait(6)
    finally:
        release_learner.set()
        first.join(6)
        second.join(6)
    assert not errors and not first.is_alive() and not second.is_alive()
    assert store.load_aliases(path) == {"我的终端": "打开终端"}
    assert store.load_learned_app_aliases(path) == {"打开文本编集器": learned()}


def test_reject_at_atomic_replacement_preserves_existing_manual_record(tmp_path):
    path = tmp_path / "aliases.json"
    store.save_alias("我的终端", "打开终端", path=path)
    baseline = path.read_bytes()

    def forbid():
        raise store.AliasError("确认已取消")

    with pytest.raises(store.AliasError, match="确认已取消"):
        store.save_learned_app_alias("打开文本编集器", learned(), path=path, before_replace=forbid)
    assert path.read_bytes() == baseline
    assert [item.name for item in tmp_path.iterdir()] == [path.name]

def test_signed_application_identity_roundtrips_but_missing_signer_is_rejected(tmp_path):
    path = tmp_path / "aliases.json"
    app_path = Path("/Applications/合成测试.app")
    bundle_id = "org.fixture.app"
    with pytest.raises(store.AliasError, match="应用身份"):
        store.save_learned_app_alias("打开合成设备", store.LearnedAppAlias("合成测试", app_path, bundle_id), path=path)
    target = store.LearnedAppAlias("合成测试", app_path, bundle_id, "0123456789:" + "a" * 40)
    store.save_learned_app_alias("打开合成设备", target, path=path)
    assert store.load_learned_app_aliases(path) == {"打开合成设备": target}

@pytest.mark.parametrize("case", ["valid", "invalid", "identity_changed", "symlink", "private_path"])
def test_read_signed_installed_app_identity_uses_verified_metadata(tmp_path, monkeypatch, case):
    from types import SimpleNamespace
    import plistlib
    import fastpath

    root = tmp_path.resolve() / "Applications"
    monkeypatch.setattr(fastpath, "INSTALLED_APPLICATIONS", root)
    real_path = (root if case != "private_path" else tmp_path) / "测试.app"
    contents = real_path / "Contents"
    contents.mkdir(parents=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "org.fixture.test"}))
    path = real_path
    if case == "symlink":
        path = root / "同名.app"
        path.symlink_to(real_path)
    calls = []

    def run(args, **_kwargs):
        assert args[0] == "/usr/bin/codesign" and args[-1] == str(path)
        calls.append(args)
        if "--display" in args:
            hash_ = ("b" if case == "identity_changed" and len(calls) > 1 else "a") * 40
            return SimpleNamespace(returncode=0, stderr=(
                f"TeamIdentifier=ABCDEF0123\nIdentifier=org.fixture.test\nCDHash={hash_}\n"
            ))
        assert "--verify" in args and "--strict" in args
        assert '-R=anchor apple generic and identifier "org.fixture.test"' in args
        return SimpleNamespace(returncode=1 if case == "invalid" else 0)

    monkeypatch.setattr(fastpath.subprocess, "run", run)
    identity = fastpath.read_learnable_app_identity("合成应用", path)
    if case == "valid":
        assert identity == store.LearnedAppAlias(
            "合成应用", path, "org.fixture.test", "ABCDEF0123:" + "a" * 40
        )
        assert len(calls) == 3
    else:
        assert identity is None
        if case in {"symlink", "private_path"}:
            assert calls == []
