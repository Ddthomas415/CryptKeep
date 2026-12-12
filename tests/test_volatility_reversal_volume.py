import pytest

from services.strategies.strategy_registry import compute_signal
from services.strategies.volatility_reversal import signal_from_ohlcv


def _candles(volumes, count=30):
    closes = [100.0] * (count - 5) + [100.0, 96.0, 91.0, 84.0, 77.0]
    all_volumes = [100.0] * (count - len(volumes)) + volumes
    return [[i, c, c + 1, c - 1, c, v] for i, (c, v) in enumerate(zip(closes, all_volumes))]


def test_legacy_default_still_suppresses_the_entry():
    result = signal_from_ohlcv(ohlcv=_candles([100, 100, 100, 100, 150]))
    assert result["action"] == "hold"
    assert result["ind"]["vol_spike"] == 1.12
    assert "vol_spike=" in result["reason"]


@pytest.mark.parametrize("baseline", ["mean_n_plus_one", "mean_n"])
@pytest.mark.parametrize("volume, action", [(129, "hold"), (130, "buy"), (150, "buy")])
def test_corrected_modes_use_a_mean_without_the_current_bar(baseline, volume, action):
    result = signal_from_ohlcv(
        ohlcv=_candles([100, 100, 100, 100, volume]), volume_baseline=baseline
    )
    assert result["action"] == action
    assert result["ind"]["vol_spike"] == volume / 100


@pytest.mark.parametrize(
    "n, volumes, expected",
    [
        (3, [250, 100, 100, 100, 160], (0.87, 1.16, 1.60)),
        (2, [300, 100, 100, 150], (0.60, 0.90, 1.50)),
    ],
)
def test_baselines_are_distinct_and_follow_configured_dump_length(n, volumes, expected):
    for baseline, ratio in zip(("legacy", "mean_n_plus_one", "mean_n"), expected):
        result = signal_from_ohlcv(
            ohlcv=_candles(volumes), min_dump_bars=n, volume_baseline=baseline
        )
        assert result["ind"]["vol_spike"] == ratio
        assert result["action"] == ("buy" if ratio >= 1.3 else "hold")


def test_corrected_longer_baseline_needs_the_whole_window():
    kwargs = dict(ohlcv=_candles([100, 100, 100, 100, 150], count=5),
                  min_dump_bars=4, rsi_len=2, sma_len=2)
    result = signal_from_ohlcv(**kwargs, volume_baseline="mean_n_plus_one")
    assert (result["ok"], result["action"], result["reason"]) == (
        False, "hold", "insufficient_volume_history"
    )
    assert result["ind"]["vol_spike"] is None
    assert signal_from_ohlcv(**kwargs, volume_baseline="mean_n")["action"] == "buy"
    assert signal_from_ohlcv(**kwargs)["action"] == "buy"


def test_missing_extra_volume_bar_does_not_suppress_rsi_exit():
    candles = _candles([100, 100, 100, 100, 150], count=5)
    candles[-1][1:5] = [100.0, 101.0, 99.0, 100.0]
    kwargs = dict(ohlcv=candles, min_dump_bars=4, rsi_len=2, sma_len=2)
    assert signal_from_ohlcv(**kwargs)["action"] == "sell"
    result = signal_from_ohlcv(**kwargs, volume_baseline="mean_n_plus_one")
    assert (result["ok"], result["action"], result["reason"]) == (
        True, "sell", "rsi_recovered_exit"
    )
    assert result["ind"]["vol_spike"] is None


def test_missing_extra_volume_bar_does_not_gate_volume_disabled_entry():
    candles = _candles([100, 100, 100, 100, 150], count=5)
    result = signal_from_ohlcv(
        ohlcv=candles, min_dump_bars=4, rsi_len=2, sma_len=2,
        require_volume_spike=False, volume_baseline="mean_n_plus_one"
    )
    assert result["action"] == "buy"
    assert result["ind"]["vol_spike"] is None


def test_invalid_opt_in_is_not_silently_mapped_to_legacy():
    candles = _candles([100] * 5)
    with pytest.raises(ValueError, match="volume_baseline"):
        signal_from_ohlcv(ohlcv=candles, volume_baseline="typo")
    with pytest.raises(ValueError, match="min_dump_bars"):
        signal_from_ohlcv(ohlcv=candles, volume_baseline="mean_n", min_dump_bars=0)


@pytest.mark.parametrize("baseline", ["legacy", "mean_n_plus_one", "mean_n"])
def test_zero_baseline_does_not_create_a_volume_spike(baseline):
    result = signal_from_ohlcv(
        ohlcv=_candles([0, 0, 0, 0, 150]), volume_baseline=baseline
    )
    assert result["ind"]["vol_spike"] == 1.0
    assert result["action"] == "hold"


@pytest.mark.parametrize("baseline", ["legacy", "mean_n_plus_one", "mean_n"])
def test_volume_baseline_does_not_override_sell_or_disabled_entry_gate(baseline):
    kwargs = dict(ohlcv=_candles([100] * 5), volume_baseline=baseline)
    assert signal_from_ohlcv(**kwargs, rsi_exit=0)["reason"] == "rsi_recovered_exit"
    assert signal_from_ohlcv(**kwargs, require_volume_spike=False)["action"] == "buy"


def test_registry_does_not_opt_in_even_if_config_contains_the_keyword():
    candles = _candles([100, 100, 100, 100, 150])
    default = signal_from_ohlcv(ohlcv=candles)
    explicit_legacy = signal_from_ohlcv(ohlcv=candles, volume_baseline="legacy")
    assert default == explicit_legacy
    cfg = {"strategy": {"name": "volatility_reversal", "volume_baseline": "mean_n"}}
    assert compute_signal(cfg=cfg, symbol="TEST/USD", ohlcv=candles) == {
        **default, "strategy": "volatility_reversal", "symbol": "TEST/USD"
    }
