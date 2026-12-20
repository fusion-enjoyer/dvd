import pytest


@pytest.fixture(autouse=True)
def own_settings(tmp_path_factory, monkeypatch):
    """Every test reads and writes its own settings, queue and frame cache, never the user's."""
    home = tmp_path_factory.mktemp("settings")
    monkeypatch.setenv("DVD_SETTINGS", str(home / "settings.yaml"))
    monkeypatch.setenv("DVD_QUEUE", str(home / "queue.yaml"))
    monkeypatch.setenv("DVD_FRAME_CACHE", str(home / "frames"))
