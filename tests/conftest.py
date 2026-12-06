import pytest

from crawlx.demo import serve_demo_site


@pytest.fixture(scope="session")
def demo_server():
    with serve_demo_site() as base_url:
        yield base_url


@pytest.fixture(autouse=True)
def isolated_crawlx_home(tmp_path, monkeypatch):
    """Redirect config.HOME/ACK_PATH so tests never touch the real ~/.crawlx (module constants, set at
    import time, don't react to CRAWLX_HOME env changes made mid-session)."""
    import crawlx.config as cfg

    home = tmp_path / ".crawlx"
    monkeypatch.setattr(cfg, "HOME", home)
    monkeypatch.setattr(cfg, "ACK_PATH", home / "acknowledged")
