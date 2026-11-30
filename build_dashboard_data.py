"""Generator data kompak untuk dashboard CPNS SSCASN (`dashboard_data.js`)."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd


def _to_int(val: str) -> int:
    try:
        return int(float(val)) if val else 0
    except (ValueError, TypeError):
        return 0


def build_dashboard_data(base_dir: Path) -> Path:
    csv_path = base_dir / "formasi_sscasn_2026.csv"
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    df = df[df["jenis_pengadaan"].str.strip().str.upper() == "CPNS"].reset_index(drop=True)

    # Deduplikasi persyaratan agar ukuran dashboard_data.js jauh lebih ringan
    req_to_id: dict[str, int] = {}
    req_list: list[str] = []
    req_ids: list[int] = []

    for txt in df["persyaratan"]:
        if txt not in req_to_id:
            req_to_id[txt] = len(req_list)
            req_list.append(txt)
        req_ids.append(req_to_id[txt])

    records = []
    for idx, row in df.iterrows():
        records.append({
            "id": row["id"],
            "ev": row["nama_event"],
            "in": row["instansi"],
            "jf": row["jenis_formasi"],
            "dr": row["daerah"],
            "skb": row["ada_skb"],
            "cat": row["skb_full_cat"],
            "gj": row.get("estimasi_gaji", ""),
            "lk": row["lokasi_formasi"],
            "jb": row["nama_jabatan"],
            "pd": row["nama_pendidikan"] or row["group_pendidikan"],
            "jm": _to_int(row["jumlah_kebutuhan"]),
            "ds": row["is_disabilitas"],
            "u1": row["usia_min"],
            "u2": row["usia_max"],
            "g1": _to_int(row["penghasilan_min"]),
            "g2": _to_int(row["penghasilan_max"]),
            "st": row["is_butuh_str"],
            "jd": row["jobdesc"],
            "rq": req_ids[idx],
        })

    payload = {
        "reqs": req_list,
        "rows": records,
    }

    out_path = base_dir / "dashboard_data.js"
    js_content = "window.SSCASN_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    out_path.write_text(js_content, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    out = build_dashboard_data(Path(__file__).resolve().parent)
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"Generated {out} ({size_mb:.2f} MB)")
