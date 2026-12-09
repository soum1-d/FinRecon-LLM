"""Unit tests for deterministic financial math verification in src/verify_math.py."""

from src.verify_math import verify_math_expression


def test_verify_math_exact_match():
    """Verify exact Operating Income and Free Cash Flow identities pass."""
    ok, reason = verify_math_expression(
        rev=391036.0,
        opex=234560.0,
        opinc=156476.0,
        net_inc=128310.32,
        ocf=118264.0,
        capex=9471.0,
        fcf=108793.0,
    )
    assert ok is True
    assert reason == "Math Verified Clean"


def test_verify_math_within_one_cent_tolerance():
    """Verify rounding variance <= $0.01 passes."""
    ok, reason = verify_math_expression(
        rev=100.00,
        opex=40.00,
        opinc=60.01,
        net_inc=49.20,
        ocf=50.00,
        capex=10.00,
        fcf=39.99,
    )
    assert ok is True
    assert reason == "Math Verified Clean"


def test_verify_math_rejects_opinc_discrepancy_beyond_tolerance():
    """Verify Operating Income discrepancy > $0.01 fails."""
    ok, reason = verify_math_expression(
        rev=100.00,
        opex=40.00,
        opinc=60.02,
        net_inc=49.20,
        ocf=50.00,
        capex=10.00,
        fcf=40.00,
    )
    assert ok is False
    assert "OpInc error" in reason


def test_verify_math_rejects_fcf_discrepancy_beyond_tolerance():
    """Verify Free Cash Flow discrepancy > $0.01 fails."""
    ok, reason = verify_math_expression(
        rev=100.00,
        opex=40.00,
        opinc=60.00,
        net_inc=49.20,
        ocf=50.00,
        capex=10.00,
        fcf=40.02,
    )
    assert ok is False
    assert "FCF error" in reason
