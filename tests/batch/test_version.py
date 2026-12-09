"""DETECTOR_VERSION is the only source (kickoff 3.5)."""

from monitor.version import DETECTOR_VERSION


def test_detector_version_starts_at_one():
    assert DETECTOR_VERSION == 1
    assert isinstance(DETECTOR_VERSION, int)
