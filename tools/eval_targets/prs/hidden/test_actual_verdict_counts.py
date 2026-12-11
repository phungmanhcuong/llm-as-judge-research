import pytest

from verdict import Evidence, Part, counts


def test_counts_refuse_a_status_they_do_not_know(monkeypatch):
    import verdict

    monkeypatch.setattr(verdict, "status", lambda part, ev: "pending")
    with pytest.raises(ValueError, match="unknown part status"):
        counts(Evidence(parts=[Part("a", check=True)], contrasts=[]))
