"""
audit_kfg_staging_711.py — Verification audit comparing OKR v2.1.0 (619 khipus)
against Ashok Khosla's updated KFG staging khipu_summary.csv (711 rows, shared Dec 2026),
and contrasting specimen-level concordance with the frozen Jan 2024 GitHub snapshot
(khipufieldguide/data-science-khipu-article @ 167b8df, n = 611).

Usage:
    python src/audit_kfg_staging_711.py --okr-db <path/to/khipu.db> --kfg-csv <path/to/khipu_summary.csv>
"""

import argparse
import os
import pathlib
import re
import sqlite3
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OLD_T1 = RESULTS / "table1_specimen_concordance_611.csv"


def decode_base10_cords(con: sqlite3.Connection) -> pd.DataFrame:
    q = """
    SELECT kc.CORD_ID, kc.CLUSTER_ID, kc.ORDINAL AS cl_ord, kc.START_POS,
           COUNT(*) AS n_rows,
           SUM(CASE WHEN UPPER(TRIM(COALESCE(k.TYPE_CODE, ''))) = 'S' THEN 1 ELSE 0 END) AS n_S,
           SUM(CASE WHEN UPPER(TRIM(COALESCE(k.TYPE_CODE, ''))) = 'L' THEN 1 ELSE 0 END) AS n_L,
           SUM(CASE WHEN UPPER(TRIM(COALESCE(k.TYPE_CODE, ''))) = 'E' THEN 1 ELSE 0 END) AS n_E,
           MAX(COALESCE(k.NUM_TURNS, 0)) AS max_turns
    FROM knot_cluster kc
    JOIN knot k ON kc.CLUSTER_ID = k.CLUSTER_ID
    GROUP BY kc.CORD_ID, kc.CLUSTER_ID, kc.ORDINAL, kc.START_POS
    ORDER BY kc.CORD_ID, kc.ORDINAL, kc.START_POS
    """
    rows = con.execute(q).fetchall()
    out = []
    cur_cid = None
    buf = []

    def _flush(cid, clusters):
        n_cl = len(clusters)
        clean = True
        digits = []
        bottom_is_units = False
        for i, (_, _, _, _, n_rows, n_S, n_L, n_E, max_turns) in enumerate(clusters):
            is_bottom = i == n_cl - 1
            if n_S == n_rows and 1 <= n_S <= 9:
                digits.append(int(n_S))
            elif n_E == n_rows and n_E == 1 and is_bottom:
                digits.append(1)
                bottom_is_units = True
            elif n_L == n_rows and n_L == 1 and 2 <= max_turns <= 9 and is_bottom:
                digits.append(int(round(max_turns)))
                bottom_is_units = True
            else:
                clean = False
                if n_L > 0 and max_turns > 0:
                    digits.append(int(round(max_turns)))
                    if is_bottom:
                        bottom_is_units = True
                elif n_E > 0:
                    digits.append(int(n_E))
                    if is_bottom:
                        bottom_is_units = True
                else:
                    digits.append(int(n_rows))
        val = 0
        offset = 0 if bottom_is_units else 1
        for pos_from_bottom, d in enumerate(reversed(digits)):
            power = pos_from_bottom + offset
            if power <= 7:
                val += d * (10 ** power)
            else:
                clean = False
        out.append((cid, float(val), int(clean)))

    for r in rows:
        cid = r[0]
        if cid != cur_cid:
            if cur_cid is not None:
                _flush(cur_cid, buf)
            cur_cid = cid
            buf = [r]
        else:
            buf.append(r)
    if cur_cid is not None:
        _flush(cur_cid, buf)
    return pd.DataFrame(out, columns=["CORD_ID", "cord_val", "is_clean_decimal"])


def norm_key(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.strip().str.upper()


def norm_twist(x) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "U"
    s = str(x).strip().upper()
    if s.startswith("S"):
        return "S"
    if s.startswith("Z"):
        return "Z"
    return "U"


def norm_attach(x) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "U"
    s = str(x).strip().upper()
    if s.startswith("R"):
        return "R"
    if s.startswith("V"):
        return "V"
    return "U"


def metric_row(label: str, a: np.ndarray, b: np.ndarray) -> dict:
    mask = np.isfinite(a) & np.isfinite(b)
    a, b = a[mask], b[mask]
    diff = np.abs(a - b)
    exact = float(np.mean(diff == 0)) * 100
    within5 = float(np.mean(diff <= np.maximum(1, 0.05 * np.maximum(a, b)))) * 100
    rho = float(pd.Series(a).rank().corr(pd.Series(b).rank())) if len(a) > 2 else np.nan
    return {
        "Field": label,
        "n": int(len(a)),
        "Exact_%": round(exact, 1),
        "Within_5%": round(within5, 1),
        "Med_abs_diff": round(float(np.median(diff)), 2),
        "Max_abs_diff": round(float(np.max(diff)), 1),
        "Spearman_r": round(rho, 4),
    }


def main():
    parser = argparse.ArgumentParser(description="Audit OKR v2.1.0 against KFG staging khipu_summary.csv (711 rows).")
    parser.add_argument("--okr-db", default=os.environ.get("KHIPU_DB_PATH", "data/okr/khipu.db"))
    parser.add_argument("--kfg-csv", default=os.environ.get("KFG_STAGING_CSV", "data/kfg_staging/khipu_summary.csv"))
    args = parser.parse_args()

    con = sqlite3.connect(args.okr_db)
    vals = decode_base10_cords(con)
    kh = pd.read_sql(
        "SELECT KHIPU_ID, OKR_NUM, INVESTIGATOR_NUM, CREATED_BY, MUSEUM_NAME, MUSEUM_NUM, REGION, PROVENANCE FROM khipu_main",
        con,
    )
    cord = pd.read_sql(
        "SELECT KHIPU_ID, CORD_ID, CORD_LEVEL, CORD_ORDINAL, CLUSTER_ID, TWIST, ATTACHMENT_TYPE FROM cord",
        con,
    )
    cc = pd.read_sql("SELECT KHIPU_ID, CLUSTER_ID, CLUSTER_LEVEL, NUM_CORDS FROM cord_cluster", con)
    knot = pd.read_sql("SELECT CORD_ID, DIRECTION FROM knot", con)
    col = pd.read_sql("SELECT KHIPU_ID, CORD_ID, PCORD_FLAG, COLOR_CD_1, FULL_COLOR FROM ascher_cord_color", con)
    con.close()

    kfg = pd.read_csv(args.kfg_csv)
    kfg = kfg[[c for c in kfg.columns if not str(c).startswith("!------")]].copy()
    kfg["kfg_row_id"] = np.arange(len(kfg))

    kh["key_okr"] = norm_key(kh["OKR_NUM"])
    kh["key_inv"] = norm_key(kh["INVESTIGATOR_NUM"])
    kfg["key_kfg"] = norm_key(kfg["kfg_name"])
    kfg_dedup = kfg.drop_duplicates("key_kfg", keep="first").copy()

    m_pass1 = kh.merge(kfg_dedup, left_on="key_okr", right_on="key_kfg", how="inner")
    m_pass1["match_type"] = "OKR_NUM==kfg_name"

    rem_okr = kh[~kh["KHIPU_ID"].isin(set(m_pass1["KHIPU_ID"]))].copy()
    rem_kfg = kfg_dedup[~kfg_dedup["kfg_row_id"].isin(set(m_pass1["kfg_row_id"]))].copy()

    alias_rows = []
    for _, kr in rem_kfg.iterrows():
        als = str(kr["aliases"]) if pd.notna(kr["aliases"]) else ""
        tokens = {t.strip().upper() for t in re.split(r"[,;/]", als) if t.strip()}
        tokens.add(str(kr["key_kfg"]))
        for t in tokens:
            alias_rows.append((t, kr["kfg_row_id"]))
    alias_df = pd.DataFrame(alias_rows, columns=["alias_tok", "kfg_row_id"]).drop_duplicates()

    m_p2 = (
        pd.concat(
            [
                rem_okr.merge(alias_df, left_on="key_inv", right_on="alias_tok", how="inner"),
                rem_okr.merge(alias_df, left_on="key_okr", right_on="alias_tok", how="inner"),
            ],
            ignore_index=True,
        )
        .drop_duplicates("KHIPU_ID")
        .drop_duplicates("kfg_row_id")
        .drop(columns=["alias_tok"])
        .merge(rem_kfg, on="kfg_row_id", how="inner")
    )
    m_p2["match_type"] = "alias_match"

    matched = pd.concat([m_pass1, m_p2], ignore_index=True)

    cord = cord.merge(vals[["CORD_ID", "cord_val"]], on="CORD_ID", how="left")
    cord["cord_val"] = cord["cord_val"].fillna(0.0)
    tw = cord["TWIST"].apply(norm_twist)
    att = cord["ATTACHMENT_TYPE"].apply(norm_attach)
    cord["is_S"] = (tw == "S").astype(int)
    cord["is_Z"] = (tw == "Z").astype(int)
    cord["is_R"] = (att == "R").astype(int)
    cord["is_V"] = (att == "V").astype(int)
    cord["is_pend"] = (cord["CORD_LEVEL"] == 1).astype(int)
    cord["is_sub"] = (cord["CORD_LEVEL"] > 1).astype(int)

    c_agg = cord.groupby("KHIPU_ID").agg(
        okr_num_cords=("CORD_ID", "count"),
        okr_num_pendant=("is_pend", "sum"),
        okr_num_sub=("is_sub", "sum"),
        okr_cl_all=("CLUSTER_ID", "nunique"),
        okr_s_cords=("is_S", "sum"),
        okr_z_cords=("is_Z", "sum"),
        okr_r_cords=("is_R", "sum"),
        okr_v_cords=("is_V", "sum"),
        okr_mean_val=("cord_val", "mean"),
    ).reset_index()

    cl_lvl1 = cc[cc["CLUSTER_LEVEL"] == 1].groupby("KHIPU_ID")["CLUSTER_ID"].nunique().rename("okr_cl_lvl1")
    km = knot.merge(cord[["CORD_ID", "KHIPU_ID"]], on="CORD_ID", how="inner")
    kd = km["DIRECTION"].fillna("").astype(str).str.upper().str.strip()
    km["k_S"] = (kd == "S").astype(int)
    km["k_Z"] = (kd == "Z").astype(int)
    k_agg = km.groupby("KHIPU_ID").agg(
        okr_knot_count=("CORD_ID", "count"),
        okr_s_knots=("k_S", "sum"),
        okr_z_knots=("k_Z", "sum"),
    ).reset_index()

    col_cd1 = col.groupby("KHIPU_ID")["COLOR_CD_1"].nunique().rename("okr_col_cd1")
    col_full_nopc = col[col["PCORD_FLAG"] != 1].groupby("KHIPU_ID")["FULL_COLOR"].nunique().rename("okr_col_full_nopc")

    m = (
        matched.merge(c_agg, on="KHIPU_ID", how="left")
        .merge(cl_lvl1, on="KHIPU_ID", how="left")
        .merge(k_agg, on="KHIPU_ID", how="left")
        .merge(col_cd1, on="KHIPU_ID", how="left")
        .merge(col_full_nopc, on="KHIPU_ID", how="left")
    )
    for cname in [c for c in m.columns if c.startswith("okr_") and c != "okr_mean_val"]:
        m[cname] = m[cname].fillna(0).astype(int)
    m["okr_mean_val"] = m["okr_mean_val"].fillna(0.0)
    m["okr_mean_val_round"] = m["okr_mean_val"].round()

    pairs = [
        ("Recto cords", "okr_r_cords", "num_recto_cords"),
        ("Verso cords", "okr_v_cords", "num_verso_cords"),
        ("Z-twist cords", "okr_z_cords", "num_z_cords"),
        ("Pendant cords", "okr_num_pendant", "num_pendant_cords"),
        ("S-twist cords", "okr_s_cords", "num_s_cords"),
        ("Total cords", "okr_num_cords", "num_cords"),
        ("Subsidiary cords (L>1)", "okr_num_sub", "num_subsidiary_cords"),
        ("Total knots", "okr_knot_count", "num_knots"),
        ("S-dir knots", "okr_s_knots", "num_s_knots"),
        ("Z-dir knots", "okr_z_knots", "num_z_knots"),
        ("Cord clusters (raw: all levels)", "okr_cl_all", "num_cord_groups"),
        ("Cord clusters (harmonized: LEVEL=1)", "okr_cl_lvl1", "num_cord_groups"),
        ("Unique colors (raw: COLOR_CD_1)", "okr_col_cd1", "num_unique_ascher_colors"),
        ("Unique colors (harmonized: FULL_COLOR)", "okr_col_full_nopc", "num_unique_ascher_colors"),
        ("Mean cord value (raw float)", "okr_mean_val", "mean_cord_value"),
        ("Mean cord value (rounded int)", "okr_mean_val_round", "mean_cord_value"),
    ]
    t1_new = pd.DataFrame([metric_row(lbl, m[c1].values.astype(float), m[c2].values.astype(float)) for lbl, c1, c2 in pairs])
    t1_old = pd.read_csv(OLD_T1)
    comp = t1_old[["Field", "Exact_%", "Spearman_r"]].merge(
        t1_new[["Field", "n", "Exact_%", "Within_5%", "Med_abs_diff", "Spearman_r"]],
        on="Field",
        suffixes=("_2024_611", "_staging_617"),
    )
    comp.to_csv(RESULTS / "table5_kfg_staging_711_comparison.csv", index=False)
    print(f"Matched {len(m)}/619 OKR khipus against {len(kfg)} KFG staging rows.")
    has_sub = m[m["okr_num_sub"] > 0]
    dropped = m[(m["okr_num_sub"] > 0) & (m["num_subsidiary_cords"] == 0)]
    print(f"Remaining zero-subsidiary discrepancies: {len(dropped)}/{len(has_sub)} khipus ({int(dropped['okr_num_sub'].sum())} cords).")


if __name__ == "__main__":
    main()
