#!/usr/bin/env python3
"""
Inter-Cataloger Ascher Color Agreement & Museum-Number Discrepancy Audit
========================================================================
Motivated by Milillo et al. (2023, Heritage 6(3): 2355-2378) and FitzPatrick
(2025, BEARC), who highlight visual Ascher color-code flattening / subjectivity
across catalogers and lingering museum-number errors (e.g., VA 24370 vs.
VA 66834 for KH0121), this script produces two new concordance tables without
modifying frozen v1.0.0 Jan 2024 tables:

1. results/table6_inter_cataloger_color_agreement.csv
   Cord-by-cord Ascher color agreement across:
   - Inter-cataloger physical duplicates (Ascher vs. Urton on the SAME physical
     artifact): KH0140 (AS125) <-> KH0483 (UR247) [VA 42610] and
     KH0121 (AS107) <-> KH0473 (UR237, reversed) [VA 66834].
   - Inter-cataloger Berlin split-ledger triptych (Ascher vs. Urton):
     KH0192 (AS175) Part 1 <-> KH0470 (UR233, excl. Slot 3 divider) and
     KH0192 (AS175) Part 3 <-> KH0469 (UR232, excl. Slot 4 divider).
   - Intra-cataloger positive controls (same cataloger `julia` at Inkawasi):
     KH0491 (UR255) <-> KH0503 (UR267A) and KH0492 (UR256) <-> KH0504 (UR267B).
   Reports exact FULL_COLOR match %, primary COLOR_CD_1 match %, OKR color-family
   match %, OKR darkness-tier exact & +-1 match %, and top confusion pairs.

2. results/table7_museum_number_discrepancies_and_aliases.csv
   Systematic diff of `MUSEUM_NUM` and `PROVENANCE` across all 611 directly
   matched OKR v2.1.0 <-> KFG staging (711-row CSV) specimens plus coalesced
   multi-KH aliases, classifying every discrepancy into:
   - `substantive_reassignment` (different inventory number, e.g., VA24370(B) -> VA66834)
   - `sublot_letter_change` (same numeric stem, different A/B/C suffix, e.g., VA63038(B) -> VA63038(A))
   - `unnumbered_resolved` (None / unnumbered / s/n -> concrete museum number)
   - `alias_or_format_expansion` (original number contained inside expanded KFG string)
"""

import csv
import re
import sqlite3
from collections import Counter
from pathlib import Path

OKR_DB = Path(
    r"C:\Users\maria\.gemini\antigravity\scratch\Khipu-ML\data\open-khipu-repository-2.1.0\data\khipu.db"
)
KFG_STAGING_CSV = Path(r"C:\Users\maria\Downloads\khipu_summary.csv")
REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = REPO_ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def norm_alnum(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def numeric_stem(s: str) -> str:
    # Strip trailing parenthetical or bare A/B/C/D sub-lot letters after digits
    s2 = (s or "").strip().lower()
    s2 = re.sub(r"[\(\)\[\]\s\-_/]+", "", s2)
    s2 = re.sub(r"([0-9])[a-d]$", r"\1", s2)
    return s2


def classify_museum_diff(okr_m: str, kfg_m: str) -> str:
    o_raw = (okr_m or "").strip()
    k_raw = (kfg_m or "").strip()
    o_low = o_raw.lower()
    k_low = k_raw.lower()
    missing_tokens = {"", "none", "unnumbered", "s/n", "unknown", "no number", "n/a", "unnum"}
    if o_low in missing_tokens and k_low in missing_tokens:
        return "both_missing_or_unnumbered"
    if o_low in missing_tokens and k_low not in missing_tokens:
        return "unnumbered_resolved"
    if k_low in missing_tokens and o_low not in missing_tokens:
        return "kfg_missing_or_unnumbered"
    on = norm_alnum(o_raw)
    kn = norm_alnum(k_raw)
    if on and kn and (on in kn or kn in on):
        # Check if it's purely adding a sublot letter like TK 4/5419 -> TK 4/5419A
        if numeric_stem(o_raw) == numeric_stem(k_raw):
            return "sublot_letter_change"
        return "alias_or_format_expansion"
    if numeric_stem(o_raw) == numeric_stem(k_raw) and numeric_stem(o_raw) != "":
        return "sublot_letter_change"
    # Detect zero-padded museum year format expansions like 16.9.57 -> 1916.09.0057 or 31.37.2.b -> 1931.37.0002b
    o_nums = [int(x) for x in re.findall(r"\d+", o_raw)]
    k_nums = [int(x) for x in re.findall(r"\d+", k_raw)]
    if len(o_nums) >= 2 and len(o_nums) == len(k_nums):
        if all((a == b) or (b == 1900 + a) for a, b in zip(o_nums, k_nums)):
            return "alias_or_format_expansion"
    return "substantive_reassignment"


def load_color_meta(cur: sqlite3.Cursor) -> dict:
    meta = {}
    for row in cur.execute("SELECT * FROM ascher_color_dc"):
        code = str(row[1]).strip()
        meta[code] = {
            "desc": str(row[2]).strip(),
            "family": str(row[6]).strip(),
            "darkness": int(row[7]),
        }
    return meta


def load_pendants_ordered(cur: sqlite3.Cursor, okr_num: str) -> list[dict]:
    row = cur.execute(
        "SELECT KHIPU_ID, INVESTIGATOR_NUM, CREATED_BY FROM khipu_main WHERE OKR_NUM = ?",
        (okr_num,),
    ).fetchone()
    if not row:
        raise ValueError(f"OKR_NUM not found: {okr_num}")
    kid, inv, cby = row

    # Primary color (COLOR_RANGE=1) per cord
    colors = {}
    for cid, c1, full_c in cur.execute(
        """
        SELECT CORD_ID, COLOR_CD_1, FULL_COLOR
        FROM ascher_cord_color
        WHERE KHIPU_ID = ? AND PCORD_FLAG = 0
        ORDER BY CORD_ID, COLOR_RANGE ASC, color_id ASC
        """,
        (kid,),
    ):
        cid = int(cid)
        if cid not in colors:
            colors[cid] = ((c1 or "").strip(), (full_c or "").strip())

    # Pendant cords ordered by CLUSTER_ID / CORD_ORDINAL (sequential cluster index 1..G)
    rows = cur.execute(
        """
        SELECT c.CORD_ID, c.CLUSTER_ID, c.CLUSTER_ORDINAL, c.CORD_ORDINAL
        FROM cord c
        WHERE c.KHIPU_ID = ? AND c.CORD_LEVEL = 1
        ORDER BY c.CORD_ORDINAL ASC, c.CORD_ID ASC
        """,
        (kid,),
    ).fetchall()

    cluster_seq = {}
    out = []
    for cid, cl_id, cl_ord, c_ord in rows:
        cid = int(cid)
        key = cl_id if cl_id is not None else cl_ord
        if key not in cluster_seq:
            cluster_seq[key] = len(cluster_seq) + 1
        c1, full_c = colors.get(cid, ("", ""))
        out.append(
            {
                "cord_id": cid,
                "cluster_ord": cluster_seq[key],
                "cord_ord": int(c_ord) if c_ord is not None else 0,
                "code1": c1,
                "full_color": full_c,
                "inv_num": inv,
                "created_by": cby,
            }
        )
    return out


def align_pairs_by_order(
    p1: list[dict], p2: list[dict], reverse_p2: bool = False
) -> list[tuple[dict, dict]]:
    if reverse_p2:
        p2 = list(reversed(p2))
    n = min(len(p1), len(p2))
    return [(p1[i], p2[i]) for i in range(n)]


def align_berlin_half(
    master: list[dict], half: list[dict], master_g_start: int, master_g_end: int, skip_slot_1idx: int
) -> list[tuple[dict, dict]]:
    # Group master clusters 1..45 and half clusters 1..21
    m_by_g = {}
    for r in master:
        m_by_g.setdefault(r["cluster_ord"], []).append(r)
    h_by_g = {}
    for r in half:
        h_by_g.setdefault(r["cluster_ord"], []).append(r)

    aligned = []
    for idx, g_m in enumerate(range(master_g_start, master_g_end + 1), start=1):
        mc = m_by_g.get(g_m, [])
        hc = h_by_g.get(idx, [])
        # Drop divider slot if cluster has 6 cords
        if len(hc) == 6:
            hc_filtered = [c for j, c in enumerate(hc, start=1) if j != skip_slot_1idx]
        else:
            hc_filtered = hc
        for j in range(min(len(mc), len(hc_filtered))):
            aligned.append((mc[j], hc_filtered[j]))
    return aligned


def score_color_alignment(
    label: str,
    category: str,
    okr_a: str,
    okr_b: str,
    pairs: list[tuple[dict, dict]],
    color_meta: dict,
) -> dict:
    valid = [(a, b) for a, b in pairs if a["code1"] in color_meta and b["code1"] in color_meta]
    n = len(valid)
    exact_full = sum(1 for a, b in valid if a["full_color"] == b["full_color"])
    exact_c1 = sum(1 for a, b in valid if a["code1"] == b["code1"])
    exact_fam = sum(
        1 for a, b in valid if color_meta[a["code1"]]["family"] == color_meta[b["code1"]]["family"]
    )
    exact_dark = sum(
        1 for a, b in valid if color_meta[a["code1"]]["darkness"] == color_meta[b["code1"]]["darkness"]
    )
    within1_dark = sum(
        1
        for a, b in valid
        if abs(color_meta[a["code1"]]["darkness"] - color_meta[b["code1"]]["darkness"]) <= 1
    )
    conf = Counter(
        f"{a['code1']}->{b['code1']}" for a, b in valid if a["code1"] != b["code1"]
    )
    top_conf = "; ".join(f"{k} ({v})" for k, v in conf.most_common(5))
    cat_a = pairs[0][0]["created_by"] if pairs else ""
    cat_b = pairs[0][1]["created_by"] if pairs else ""
    inv_a = pairs[0][0]["inv_num"] if pairs else ""
    inv_b = pairs[0][1]["inv_num"] if pairs else ""

    return {
        "pair_label": label,
        "category": category,
        "okr_a": okr_a,
        "inv_a": inv_a,
        "cataloger_a": cat_a,
        "okr_b": okr_b,
        "inv_b": inv_b,
        "cataloger_b": cat_b,
        "n_aligned_cords": n,
        "exact_full_color_pct": round(100.0 * exact_full / n, 2) if n else 0.0,
        "exact_primary_code_pct": round(100.0 * exact_c1 / n, 2) if n else 0.0,
        "same_color_family_pct": round(100.0 * exact_fam / n, 2) if n else 0.0,
        "same_darkness_tier_pct": round(100.0 * exact_dark / n, 2) if n else 0.0,
        "darkness_within_1_pct": round(100.0 * within1_dark / n, 2) if n else 0.0,
        "top_primary_confusions": top_conf,
    }


def main():
    con = sqlite3.connect(str(OKR_DB))
    cur = con.cursor()
    color_meta = load_color_meta(cur)

    # --- PART 1: TABLE 6 (Inter-Cataloger vs Intra-Cataloger Color Agreement) ---
    p_140 = load_pendants_ordered(cur, "KH0140")
    p_483 = load_pendants_ordered(cur, "KH0483")
    p_121 = load_pendants_ordered(cur, "KH0121")
    p_473 = load_pendants_ordered(cur, "KH0473")
    p_192 = load_pendants_ordered(cur, "KH0192")
    p_470 = load_pendants_ordered(cur, "KH0470")
    p_469 = load_pendants_ordered(cur, "KH0469")
    p_491 = load_pendants_ordered(cur, "KH0491")
    p_503 = load_pendants_ordered(cur, "KH0503")
    p_492 = load_pendants_ordered(cur, "KH0492")
    p_504 = load_pendants_ordered(cur, "KH0504")

    # Check forward vs reversed for KH0140 <-> KH0483 (choose orientation with higher exact primary color match)
    fwd_140 = align_pairs_by_order(p_140, p_483, reverse_p2=False)
    rev_140 = align_pairs_by_order(p_140, p_483, reverse_p2=True)
    m_fwd = sum(1 for a, b in fwd_140 if a["code1"] == b["code1"])
    m_rev = sum(1 for a, b in rev_140 if a["code1"] == b["code1"])
    use_rev_140 = m_rev > m_fwd

    table6 = [
        score_color_alignment(
            f"KH0140 (AS125) <-> KH0483 (UR247) [same object VA 42610, {'rev' if use_rev_140 else 'fwd'}]",
            "inter_cataloger_physical_duplicate",
            "KH0140",
            "KH0483",
            rev_140 if use_rev_140 else fwd_140,
            color_meta,
        ),
        score_color_alignment(
            "KH0121 (AS107) <-> KH0473 (UR237) [same object VA 66834, reversed]",
            "inter_cataloger_physical_duplicate",
            "KH0121",
            "KH0473",
            align_pairs_by_order(p_121, p_473, reverse_p2=True),
            color_meta,
        ),
        score_color_alignment(
            "KH0192 (AS175) Part 1 <-> KH0470 (UR233) [Berlin Triptych, excl. Slot 3]",
            "inter_cataloger_split_ledger",
            "KH0192",
            "KH0470",
            align_berlin_half(p_192, p_470, 1, 21, skip_slot_1idx=3),
            color_meta,
        ),
        score_color_alignment(
            "KH0192 (AS175) Part 3 <-> KH0469 (UR232) [Berlin Triptych, excl. Slot 4]",
            "inter_cataloger_split_ledger",
            "KH0192",
            "KH0469",
            align_berlin_half(p_192, p_469, 25, 45, skip_slot_1idx=4),
            color_meta,
        ),
        score_color_alignment(
            "KH0491 (UR255) <-> KH0503 (UR267A) [Inkawasi control, same cataloger]",
            "intra_cataloger_matched_pair",
            "KH0491",
            "KH0503",
            align_pairs_by_order(p_491, p_503, reverse_p2=False),
            color_meta,
        ),
        score_color_alignment(
            "KH0492 (UR256) <-> KH0504 (UR267B) [Inkawasi control, same cataloger]",
            "intra_cataloger_matched_pair",
            "KH0492",
            "KH0504",
            align_pairs_by_order(p_492, p_504, reverse_p2=False),
            color_meta,
        ),
    ]

    t6_path = RESULTS_DIR / "table6_inter_cataloger_color_agreement.csv"
    with open(t6_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table6[0].keys()))
        w.writeheader()
        w.writerows(table6)

    print("=== TABLE 6: INTER-CATALOGER VS INTRA-CATALOGER ASCHER COLOR AGREEMENT ===")
    for r in table6:
        print(
            f"  {r['pair_label']}\n"
            f"    n={r['n_aligned_cords']:3d} | FULL={r['exact_full_color_pct']:5.1f}% | "
            f"C1={r['exact_primary_code_pct']:5.1f}% | Fam={r['same_color_family_pct']:5.1f}% | "
            f"Dark={r['same_darkness_tier_pct']:5.1f}% (±1: {r['darkness_within_1_pct']:5.1f}%) | "
            f"Top conf: {r['top_primary_confusions']}"
        )

    # --- PART 2: TABLE 7 (Museum-Number Discrepancies & Historical Aliases) ---
    okr_rows = {
        r[0]: {
            "okr_num": r[0],
            "inv_num": r[1] or "",
            "museum_num": r[2] or "",
            "museum_name": r[3] or "",
            "provenance": r[4] or "",
            "created_by": r[5] or "",
        }
        for r in cur.execute(
            "SELECT OKR_NUM, INVESTIGATOR_NUM, MUSEUM_NUM, MUSEUM_NAME, PROVENANCE, CREATED_BY FROM khipu_main"
        )
    }
    with open(KFG_STAGING_CSV, encoding="utf-8-sig") as f:
        kfg_rows = {r["kfg_name"].strip(): r for r in csv.DictReader(f)}

    table7 = []
    cat_counts = Counter()
    for okr_id, o in sorted(okr_rows.items()):
        if okr_id not in kfg_rows:
            continue
        k = kfg_rows[okr_id]
        om = o["museum_num"].strip()
        km = (k.get("museum_num") or "").strip()
        if norm_alnum(om) != norm_alnum(km):
            cls = classify_museum_diff(om, km)
            if cls == "both_missing_or_unnumbered":
                continue
            cat_counts[cls] += 1
            table7.append(
                {
                    "okr_num": okr_id,
                    "okr_inv_num": o["inv_num"],
                    "kfg_aliases": (k.get("aliases") or "").strip(),
                    "discrepancy_type": cls,
                    "okr_museum_num": om,
                    "kfg_staging_museum_num": km,
                    "okr_museum_name": o["museum_name"].strip(),
                    "kfg_museum_name": (k.get("museum_name") or "").strip(),
                    "okr_provenance": o["provenance"].strip(),
                    "kfg_provenance": (k.get("provenance") or "").strip(),
                    "okr_cataloger": o["created_by"].strip(),
                }
            )

    t7_path = RESULTS_DIR / "table7_museum_number_discrepancies_and_aliases.csv"
    with open(t7_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table7[0].keys()))
        w.writeheader()
        w.writerows(table7)

    print(f"\n=== TABLE 7: MUSEUM NUMBER DISCREPANCIES (OKR v2.1.0 vs KFG Staging 711) ===")
    print(f"Total normalized discrepancies among 611 direct matches: {len(table7)}")
    for cls, cnt in cat_counts.most_common():
        print(f"  {cls:30s}: {cnt:3d}")

    print("\nHighlight: Berlin & substantive reassignments (first 20):")
    subs = [r for r in table7 if r["discrepancy_type"] == "substantive_reassignment"]
    for r in subs[:20]:
        print(
            f"  {r['okr_num']} ({r['okr_inv_num']}): OKR='{r['okr_museum_num']}' -> KFG='{r['kfg_staging_museum_num']}' "
            f"| prov: '{r['okr_provenance']}' -> '{r['kfg_provenance']}'"
        )


if __name__ == "__main__":
    main()
