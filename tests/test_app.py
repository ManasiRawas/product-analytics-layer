from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_renders_for_every_metric():
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    assert not at.exception and len(at.tabs) == 5
    box = next(s for s in at.selectbox if s.label == "By")
    for by in box.options:
        next(s for s in at.selectbox if s.label == "By").set_value(by).run()
        assert not at.exception
