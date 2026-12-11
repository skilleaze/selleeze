import pytest
from starlette.testclient import TestClient
import selleeze.dashboard as dash


@pytest.fixture
def client(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    monkeypatch.setattr(dash, "TRAIN_LOG", tmp_path / "data" / "train.log")
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")
    started = []

    class FakePopen:
        pid = 4242
        def __init__(self, args, **k): started.append(args)
        def poll(self): return None
    monkeypatch.setattr(dash.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(dash, "_train_process", None)
    with TestClient(dash.app, base_url="http://127.0.0.1:5555",
                    headers={"Authorization": f"Bearer {dash.token_store.get()}"}) as c:
        yield c, started


def test_training_starts_once_with_the_url(client):
    c, started = client
    r = c.post("/api/train", json={"url": "brandeeze.com"})
    assert r.json()["success"] and started[0][-2:] == ["brandeeze.com", "40"]
    assert c.post("/api/train", json={"url": "brandeeze.com"}).json()["success"] is False
    assert c.get("/api/train").json()["running"] is True


@pytest.mark.parametrize("url", ["", "not a url", "brandeeze.com; rm -rf /", "-rf"])
def test_bad_urls_are_refused(client, url):
    c, started = client
    assert c.post("/api/train", json={"url": url}).status_code == 400 and not started
