import pytest
from core.reliability import reliability

def test_perfect():
    r=reliability([10,20,30],[10,20,30])
    assert r["icc"]==pytest.approx(1)
    assert r["mdc95"]==0

def test_error():
    r=reliability([10,20,30],[11,20,29])
    assert r["typical_error"]==pytest.approx(2**-.5)
    assert r["mdc95"]==pytest.approx(1.96)
    assert r["bias"]==0

def test_invalid():
    with pytest.raises(ValueError): reliability([1,2],[1,2])
