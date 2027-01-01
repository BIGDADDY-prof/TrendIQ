"""Proboy qoidasi: 31.12.2026 dagi haqiqiy FCX narxlari bilan."""
import datetime as dt

import pandas as pd

from bot import app as A, proboy  # noqa: F401
from bot.storage import Guest, Store

# sana, yuqori, past, yopilish, hajm (stockanalysis.com)
FCX = """12-01 52.92 51.40 52.42 16387644|12-02 53.92 52.55 53.09 15971025|12-03 54.49 53.28 53.82 10273964|12-04 54.75 53.05 54.06 17651426|12-07 53.47 52.26 52.54 11065141
12-08 53.30 51.74 52.81 9242050|12-09 54.46 52.40 53.89 12246103|12-10 53.64 51.16 51.36 14087502|12-11 52.09 49.97 51.04 12979462|12-14 51.06 48.75 48.78 15375683
12-15 49.40 47.71 47.79 15282769|12-16 48.49 47.10 48.11 16748872|12-17 50.54 49.37 50.49 13037821|12-18 51.04 49.51 50.89 19630621|12-21 51.56 50.36 51.53 10439046
12-22 51.65 50.21 50.80 12283494|12-23 51.53 50.40 51.53 9062874|12-24 51.99 51.09 51.18 3513622|12-28 51.47 50.27 51.47 7412522|12-29 51.62 50.76 50.77 6911300
12-30 51.31 49.90 50.03 7628347|12-31 57.50 55.50 56.30 42542872"""
NOW = dt.datetime(2027, 1, 1, 16, tzinfo=dt.timezone.utc)


def fcx():
    rows = [r.split() for r in FCX.replace("\n", "|").split("|")]
    return pd.DataFrame({"High": [float(r[1]) for r in rows], "Low": [float(r[2]) for r in rows], "Close": [float(r[3]) for r in rows],
                         "Volume": [int(r[4]) for r in rows]}, index=pd.to_datetime(["2026-" + r[0] for r in rows]))


def test_breakout():
    x = proboy.check("FCX", fcx(), NOW)
    assert x["ok"] and (x["top"], x["stop"], x["vol"], x["day"]) == (54.75, 49.90, 3.5, "2026-12-31")


def test_low_volume_is_only_near():
    h = fcx()
    h.iloc[-1, 3] = 12_000_000
    assert proboy.check("FCX", h, NOW)["ok"] is False


def test_not_a_signal():
    assert proboy.check("FCX", fcx().iloc[:-1].tail(22), NOW) is None                       # qisqa tarix va cho'qqidan uzoq
    assert proboy.check("FCX", fcx(), NOW + dt.timedelta(days=10)) is None                   # eski narx
    assert proboy.check("FCX", fcx() / [20, 20, 20, 1], NOW) is None                         # 5 dollardan arzon


def test_open_session_bar_is_dropped():
    live, after = (dt.datetime(2026, 12, 31, h, tzinfo=dt.timezone.utc) for h in (17, 22))
    assert len(proboy.closed(fcx(), live)) == 21 and len(proboy.closed(fcx(), after)) == 22


def test_guest_does_not_see_private_list(tmp_path):
    s = Store(tmp_path / "bot.db")
    s.watch(1, "FCX")
    s.watch(2, "SECRET")
    row = proboy.check("FCX", fcx(), NOW)
    s.set(proboy.KEY, proboy.json.dumps({"rows": [row, row | {"t": "SECRET"}, row | {"t": "HBM"}]}))
    assert [x["t"] for x in proboy.view(s)["on"]] == ["FCX", "SECRET", "HBM"]
    assert [x["t"] for x in proboy.view(Guest(tmp_path / "g" / "2.db", tmp_path / "bot.db"))["on"]] == ["FCX", "HBM"]
