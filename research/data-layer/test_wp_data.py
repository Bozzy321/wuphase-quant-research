# Local tests for wp_data.build on synthetic contract panels (no QC data). Run: python3 test_wp_data.py
import numpy as np, pandas as pd, importlib.util, os
spec = importlib.util.spec_from_file_location("wp_data", os.path.join(os.path.dirname(os.path.abspath(__file__)), "wp_data.py"))
W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)


def synth(tk, exps, start, end, spread=5.0, seed=0, drop=None, stale=None):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    base = 100 + np.cumsum(rng.normal(0, 1, len(days)))
    rows = []
    for k, e in enumerate(exps):
        for i, d in enumerate(days):
            if d > e or d < e - pd.Timedelta(days=400):
                continue
            if drop and (e, d) in drop:
                continue
            c = base[i] + spread * k          # contango: later contracts higher by a fixed spread
            if stale and e in stale:
                c = 100.0                     # dataless serial: constant price
            rows.append((e, d, c - 0.2, c + 0.5, c - 0.5, c, 1000.0 / (k + 1), c - 0.01, c - 0.03))
    P = pd.DataFrame(rows, columns=["expiry", "d", "open", "high", "low", "close", "volume", "askopen", "bidopen"])
    return P, pd.Series(base, index=days)


def test_no_roll_jumps():
    exps = [pd.Timestamp(x) for x in ("2020-03-20", "2020-06-19", "2020-09-18", "2020-12-18", "2021-03-19")]
    P, base = synth("ES", exps, "2019-10-01", "2021-03-10")
    E = W.build(P, "ES")
    d = E.close.diff().dropna(); b = base.diff().reindex(d.index)
    assert np.allclose(d.values, b.values), "every change must equal the underlying change (spread never enters)"
    assert E.roll.sum() == 4
    assert abs(E.close.iloc[-1] - E.c_raw.iloc[-1]) < 1e-9


def test_roll_rule_financial_and_physical():
    e = pd.Timestamp("2020-03-20")
    assert W.roll_date("ES", e) == pd.Timestamp("2020-03-13")
    assert W.roll_date("ZN", pd.Timestamp("2020-03-20")) == pd.Timestamp("2020-02-21")   # 5 bdays before 2020-02-28 (FND-1)
    assert W.contract_month("CL", pd.Timestamp("2020-02-20")) == (2020, 3)


def test_serial_months_never_held():
    exps = [pd.Timestamp(x) for x in ("2020-01-13", "2020-02-14", "2020-03-16", "2020-04-13", "2020-05-11", "2020-06-15")]
    P, base = synth("6E", exps, "2019-10-01", "2020-06-01", stale={pd.Timestamp("2020-01-13"), pd.Timestamp("2020-02-14"), pd.Timestamp("2020-04-13"), pd.Timestamp("2020-05-11")})
    E = W.build(P, "6E")
    assert set(pd.DatetimeIndex(E.held.unique()).month) <= {3, 6}
    d = E.close.diff().dropna(); b = base.diff().reindex(d.index)
    assert np.allclose(d.values, b.values)


def test_gap_flag_and_ratio_chain():
    exps = [pd.Timestamp("2020-06-19"), pd.Timestamp("2020-09-18")]
    days = pd.bdate_range("2020-01-02", "2020-06-01")
    P, base = synth("ES", exps, "2020-01-02", "2020-06-01", drop={(exps[0], days[50])})
    E = W.build(P, "ES")
    assert bool(E.gap.loc[days[51]]) and days[50] not in E.index
    lr = np.log(E.close_r).diff().dropna()
    assert np.allclose(lr.values, E.lr.iloc[1:].values)


def test_limits_mask():
    exps = [pd.Timestamp("2020-06-19")]
    P, _ = synth("ES", exps, "2020-01-02", "2020-06-01")
    E = W.build(P, "ES", limits=[("2020-03-01", "2020-04-01", "x")])
    assert E.limit.sum() == len(E.loc["2020-03-01":"2020-03-31"]) and E.bad.sum() >= E.limit.sum()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
