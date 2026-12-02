from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_demo_and_repair_flow():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=30)
    assert not app.exception
    assert app.metric[0].value == "10"
    next(c for c in app.checkbox if c.label == "Trim leading and trailing whitespace").check()
    next(c for c in app.checkbox if c.label.startswith("Remove exact duplicate")).check()
    app.run()
    assert not app.exception
    next(c for c in app.checkbox if c.label.startswith("I reviewed")).check().run()
    assert not app.exception
    next(c for c in app.checkbox if c.label == "Trim leading and trailing whitespace").uncheck().run()
    assert not next(c for c in app.checkbox if c.label.startswith("I reviewed")).value


def test_custom_profile():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=30)
    app.radio[0].set_value("Custom").run()
    assert not app.exception
    assert app.metric[2].value == "2"
