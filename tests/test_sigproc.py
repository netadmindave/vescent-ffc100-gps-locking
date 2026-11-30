"""The scipy-free routines give scipy's results (the portable exe ships without scipy)."""
import numpy as np
import pytest

scipy_signal = pytest.importorskip("scipy.signal")
from scipy import optimize  # noqa: E402

from vescentcomb import sigproc as S  # noqa: E402

RNG = np.random.default_rng(7)
X = RNG.normal(size=32768) + 0.3 * np.sin(np.arange(32768) * 0.01)


def test_fir_filter_equals_lfilter():
    b = scipy_signal.firwin(101, 0.1)
    assert np.array_equal(S.fir_filter(b, X), scipy_signal.lfilter(b, 1, X))
    xc = X + 1j * RNG.normal(size=X.size)
    assert np.allclose(S.fir_filter(b, xc), scipy_signal.lfilter(b, 1, xc), rtol=0, atol=1e-12)


@pytest.mark.parametrize("q", [2, 5, 10, 16])
def test_decimate_equals_scipy(q):
    assert np.allclose(S.decimate(X, q), scipy_signal.decimate(X, q, zero_phase=False), rtol=0, atol=1e-12)


def test_detrend_and_welch_equal_scipy():
    assert np.allclose(S.detrend(X), scipy_signal.detrend(X), atol=1e-12)
    y = scipy_signal.detrend(scipy_signal.decimate(X - X.mean(), 10, zero_phase=False))
    for n in (2 ** int(np.floor(np.log2(len(y)))), 1024, 777):
        f1, p1 = S.welch(y, 12.5e6, window="blackman", nperseg=n)
        f2, p2 = scipy_signal.welch(y, 12.5e6, window="blackman", nperseg=n)
        assert np.allclose(f1, f2) and np.allclose(p1, p2, rtol=1e-9, atol=0)


def test_brentq_matches():
    g = lambda r: np.cos(r) - r
    assert abs(S.brentq(g, 0, 1, xtol=1e-10) - optimize.brentq(g, 0, 1, xtol=1e-10)) < 1e-9
