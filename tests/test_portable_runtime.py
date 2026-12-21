import json
import os

from src.portable_runtime import configure_runtime


def test_macos_runtime_resolves_paths_after_moving_package(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    monkeypatch.setenv("SWI_HOME_DIR", "")
    monkeypatch.setenv("LIBSWIPL_PATH", "")
    root = tmp_path / "Paquete movido con espacios á"
    (root / "runtime").mkdir(parents=True)
    config = {"swipl_home": "runtime/framework/Resources", "swipl_library": "runtime/framework/swipl", "swipl_bin": "runtime/framework/bin"}
    (root / "runtime/macos.json").write_text(json.dumps(config), encoding="utf-8")
    assert configure_runtime(root) is None
    assert os.environ["SWI_HOME_DIR"] == str(root / config["swipl_home"])
    assert os.environ["LIBSWIPL_PATH"] == str(root / config["swipl_library"])
    assert os.environ["PATH"].split(os.pathsep)[0] == str(root / config["swipl_bin"])


def test_windows_runtime_keeps_dll_directory_open(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setenv("SWI_HOME_DIR", "")
    runtime = tmp_path / "runtime/swipl"
    runtime.mkdir(parents=True)
    handle = object()
    opened = []
    def add_directory(path):
        opened.append(path)
        return handle
    monkeypatch.setattr(os, "add_dll_directory", add_directory, raising=False)
    assert configure_runtime(tmp_path) is handle
    assert opened == [str(runtime / "bin")]
    assert os.environ["SWI_HOME_DIR"] == str(runtime)
