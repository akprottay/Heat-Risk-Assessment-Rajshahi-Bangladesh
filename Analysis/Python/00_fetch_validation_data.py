"""
00_fetch_validation_data.py

Downloads the independent validation data: BMD daily maximum temperature (station bulletins), ERA5-Land daily maximum air temperature (Open-Meteo archive) and the Meta Relative Wealth Index.
Writes Data/Excel_Sheets/Inputs/Validation/. Needs Data/GIS/boundaries/Rajshahi_UL.shp and internet access.

Usage: python Analysis/Python/00_fetch_validation_data.py [--root <repository root>]
"""
import argparse, io, re, time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import requests
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

HERE = Path(__file__).resolve().parents[2]          # repository root
OUT = HERE / "Data" / "Excel_Sheets" / "Inputs" / "Validation"
STATIONS = ["Rajshahi", "Ishurdi", "Bogura", "Badalgachhi", "Tarash", "Baghabari"]
UA = {"User-Agent": "Mozilla/5.0 (research reproduction script)"}


def load_unions(project_root: Path) -> gpd.GeoDataFrame:
    g = gpd.read_file(project_root / "Data" / "GIS" / "boundaries" / "Rajshahi_UL.shp")
    g["uid"] = range(len(g))
    rp = g.to_crs(32646).representative_point().to_crs(4326)
    g["rep_lat"], g["rep_lon"] = rp.y.round(4), rp.x.round(4)
    return g


# ---------------------------------------------------------------- 1. BMD bulletins
def fetch_bmd(start=date(2026, 1, 2), end=date(2026, 6, 1)) -> pd.DataFrame:
    import pdfplumber
    rows = []
    d = start
    while d <= end:
        url = f"https://www.bamis.gov.bd/res/public/weather_table/pdf/{d.isoformat()}.pdf"
        try:
            r = requests.get(url, headers=UA, timeout=60)
            r.raise_for_status()
            with pdfplumber.open(io.BytesIO(r.content)) as pdf:
                for page in pdf.pages:
                    words = page.extract_words()
                    if not any(w["text"] == "Baghabari" for w in words):
                        continue
                    for s in STATIONS:
                        lab = next(w for w in words if w["text"] == s and w["x0"] < 200)
                        line = " ".join(w["text"] for w in sorted(
                            [w for w in words if abs(w["top"] - lab["top"]) < 3 and lab["x1"] + 5 < w["x0"] < 300],
                            key=lambda w: w["x0"]))
                        m = re.search(r"(\d{2}\.\d)\s*(\d{2}\.\d|N/A)\s*$", line)
                        rows.append(dict(tmax_date=(d - timedelta(days=1)).isoformat(), station=s,
                                         tmax_C=float(m.group(1)) if m else np.nan,
                                         tmin_next_morning_C=float(m.group(2)) if m and m.group(2) != "N/A" else np.nan))
                    break
        except Exception as e:                      # missing / corrupt bulletin
            print("skip", d, e)
        d += timedelta(days=1)
        time.sleep(0.3)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. ERA5-Land
def fetch_era5land(g: gpd.GeoDataFrame) -> pd.DataFrame:
    g = g.copy()
    g["key"] = [f"{round(a*10)/10:g},{round(o*10)/10:g}" for a, o in zip(g.rep_lat, g.rep_lon)]
    cells = sorted(set(g.key))
    res = {}
    for i in range(0, len(cells), 50):
        b = cells[i:i + 50]
        params = dict(latitude=",".join(c.split(",")[0] for c in b), longitude=",".join(c.split(",")[1] for c in b),
                      start_date="2026-01-01", end_date="2026-05-31", models="era5_land", timezone="Asia/Dhaka",
                      daily="temperature_2m_max,temperature_2m_min,temperature_2m_mean")
        js = requests.get("https://archive-api.open-meteo.com/v1/archive", params=params, timeout=120).json()
        js = js if isinstance(js, list) else [js]
        for k, x in zip(b, js):
            dd = pd.DataFrame(x["daily"]); dd["time"] = pd.to_datetime(dd.time)
            mam = dd[dd.time.dt.month.isin([3, 4, 5])]; ja = dd[dd.time.dt.month <= 4]
            res[k] = dict(grid_lat=x["latitude"], grid_lon=x["longitude"],
                          MAM_tmax=mam.temperature_2m_max.mean(), MAM_tmin=mam.temperature_2m_min.mean(),
                          MAM_tmean=mam.temperature_2m_mean.mean(), JanApr_tmax=ja.temperature_2m_max.mean(),
                          MAM_days_tmax_ge36=int((mam.temperature_2m_max >= 36).sum()))
        time.sleep(1)
    e = pd.DataFrame.from_dict(res, orient="index").round(2)
    return g[["uid", "GID_4", "NAME_2", "NAME_3", "NAME_4", "rep_lat", "rep_lon", "key"]].merge(
        e, left_on="key", right_index=True).drop(columns="key")


# ---------------------------------------------------------------- 3. Relative Wealth Index
RWI_URL = ("https://data.humdata.org/dataset/76f2a2ea-ba50-40f5-b79c-db95d668b843/resource/"
           "57d0f567-272b-4dc4-b9bb-9a1d9dc4ea54/download/bgd_relative_wealth_index.csv")


def fetch_rwi(g: gpd.GeoDataFrame) -> pd.DataFrame:
    r = pd.read_csv(io.StringIO(requests.get(RWI_URL, headers=UA, timeout=120).text))
    pts = gpd.GeoDataFrame(r, geometry=gpd.points_from_xy(r.longitude, r.latitude), crs=4326)
    j = gpd.sjoin(pts, g[["uid", "geometry"]], predicate="within")
    agg = j.groupby("uid").rwi.agg(RWI_mean="mean", RWI_n_tiles="size")
    out = g[["uid", "GID_4", "NAME_2", "NAME_3", "NAME_4", "rep_lat", "rep_lon"]].merge(agg, on="uid", how="left")
    # units smaller than a 2.4-km tile: nearest RWI point to the representative point
    miss = out.RWI_mean.isna()
    if miss.any():
        rp = gpd.GeoDataFrame(out[miss], geometry=gpd.points_from_xy(out[miss].rep_lon, out[miss].rep_lat), crs=4326)
        nn = gpd.sjoin_nearest(rp.to_crs(32646), pts.to_crs(32646))[["uid", "rwi"]].drop_duplicates("uid")
        out.loc[miss, "RWI_mean"] = out.loc[miss, "uid"].map(nn.set_index("uid").rwi)
        out.loc[miss, "RWI_n_tiles"] = 0
    out["RWI_n_tiles"] = out.RWI_n_tiles.astype(int)
    return out.round(3)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-root", default=Path(ROOT), type=Path)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    g = load_unions(a.project_root)
    fetch_bmd().to_csv(OUT / "BMD_Station_Daily_Tmax_2026_JanMay.csv", index=False)
    fetch_era5land(g).to_csv(OUT / "ERA5Land_OpenMeteo_Union_2026.csv", index=False)
    fetch_rwi(g).to_csv(OUT / "RWI_Meta_Union.csv", index=False)
    print("done ->", OUT)
