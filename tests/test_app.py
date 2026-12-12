import pytest
from hot_hand.data import ROOT
from hot_hand.seasons import CURRY, KLAY


@pytest.mark.skipif(not all(case.analysis_path.exists() for case in (CURRY, KLAY)), reason="Fetch and analyze both seasons for dashboard smoke test")
def test_dashboard_controls():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert len(app.metric) == 4
    assert app.metric[0].value == "49.1%"
    next(widget for widget in app.sidebar.selectbox if widget.label == "Player & season").set_value(CURRY.key).run()
    assert not app.exception
    assert app.metric[0].value == "46.5%"
    next(widget for widget in app.sidebar.selectbox if widget.label == "Player & season").set_value(KLAY.key).run()
    assert not app.exception
    assert app.metric[0].value == "49.1%"
    next(widget for widget in app.sidebar.selectbox if widget.label == "Consecutive makes before a shot").set_value(3).run()
    assert not app.exception
    assert "3+" in app.metric[0].label
    app.sidebar.radio[0].set_value("Constant FG%").run()
    assert not app.exception
    next(widget for widget in app.radio if widget.label == "Show attempts").set_value("After selected streak").run()
    assert not app.exception
