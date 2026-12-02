"""Scraper daftar formasi SSCASN BKN (https://sscasn.bkn.go.id/daftar-formasi/).

Mengambil data langsung dari endpoint resmi yang digunakan halaman daftar-formasi
SSCASN, mengekstrak informasi daerah dari `lokasi_formasi`, serta menambahkan
kolom status SKB dan informasi SKB Full CAT.
"""

from __future__ import annotations

import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import pandas as pd

EVENT_URL = "https://api-rekrutmen.bkn.go.id/portal/api/event"
SPF_BASE_URL = "https://api-rekrutmen.bkn.go.id/portal/api/spf"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Origin": "https://sscasn.bkn.go.id",
    "Referer": "https://sscasn.bkn.go.id/",
    "Accept": "application/json, text/plain, */*",
}

# Daftar provinsi & kota/kabupaten/wilayah umum yang sering muncul di nama unit kerja
PROVINCES = [
    "Aceh", "Sumatera Utara", "Sumatera Barat", "Riau", "Kepulauan Riau",
    "Jambi", "Sumatera Selatan", "Kepulauan Bangka Belitung", "Bangka Belitung",
    "Bengkulu", "Lampung", "DKI Jakarta", "Jakarta", "Jawa Barat", "Banten",
    "Jawa Tengah", "DI Yogyakarta", "Yogyakarta", "Jawa Timur", "Bali",
    "Nusa Tenggara Barat", "NTB", "Nusa Tenggara Timur", "NTT",
    "Kalimantan Barat", "Kalimantan Tengah", "Kalimantan Selatan",
    "Kalimantan Timur", "Kalimantan Utara", "Sulawesi Utara", "Gorontalo",
    "Sulawesi Tengah", "Sulawesi Barat", "Sulawesi Selatan", "Sulawesi Tenggara",
    "Maluku", "Maluku Utara", "Papua Barat", "Papua Barat Daya",
    "Papua Tengah", "Papua Pegunungan", "Papua Selatan", "Papua",
]

CITIES_IN_UNITS = [
    "Banda Aceh", "Medan", "Padang", "Pekanbaru", "Batam", "Tanjungpinang",
    "Jambi", "Palembang", "Pangkalpinang", "Bengkulu", "Bandar Lampung",
    "Bogor", "Depok", "Bekasi", "Bandung", "Cimahi", "Sukabumi", "Cirebon",
    "Tasikmalaya", "Serang", "Tangerang", "Semarang", "Surakarta", "Solo",
    "Magelang", "Pekalongan", "Tegal", "Salatiga", "Surabaya", "Malang",
    "Batu", "Kediri", "Madiun", "Blitar", "Pasuruan", "Probolinggo",
    "Mojokerto", "Banyuwangi", "Jember", "Denpasar", "Mataram", "Kupang",
    "Pontianak", "Singkawang", "Palangkaraya", "Palangka Raya", "Banjarmasin",
    "Banjarbaru", "Samarinda", "Balikpapan", "Bontang", "Tarakan",
    "Manado", "Bitung", "Tomohon", "Palu", "Mamuju", "Makassar", "Parepare",
    "Palopo", "Kendari", "Baubau", "Gorontalo", "Ambon", "Ternate",
    "Tidore", "Manokwari", "Sorong", "Jayapura", "Merauke", "Nabire",
    "Timika", "Wamena", "Cinagara", "Lembang", "Binuang", "Batangkaluku",
    "Ciawi", "Serpong", "Cibinong", "Karawang", "Purwakarta", "Indramayu",
    "Lampung", "Sidoarjo", "Gresik", "Klaten", "Boyolali", "Sragen",
]

KAB_KOTA_RE = re.compile(r"\b(Kab\.?\s+[A-Za-z\s]+?|Kota\s+[A-Za-z\s]+?)(?=\s*(?:\||$|,|;|\-))", re.IGNORECASE)
WILAYAH_RE = re.compile(r"\b(Wilayah\s+[IVX0-9]+)\b", re.IGNORECASE)
PROVINCE_RE = re.compile(
    r"\b(" + "|".join(re.escape(p) for p in sorted(PROVINCES, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
CITY_RE = re.compile(
    r"\b(" + "|".join(re.escape(c) for c in sorted(CITIES_IN_UNITS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def _get_json(url: str) -> dict[str, Any]:
    """Ambil JSON dari endpoint BKN dengan fallback SSL jika cek CRL Windows gagal."""
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
            return json.loads(resp.read().decode("utf-8"))


def fetch_formasi() -> list[dict[str, Any]]:
    """Ambil seluruh data formasi dari semua event di API SSCASN BKN."""
    ev_payload = _get_json(EVENT_URL)
    if ev_payload.get("error") is not False or not isinstance(ev_payload.get("data"), list):
        raise RuntimeError(f"Respon API event tidak sesuai: {ev_payload.get('message')}")

    all_rows: list[dict[str, Any]] = []
    for ev in ev_payload["data"]:
        event_id = ev.get("event_id")
        if not event_id:
            continue
        spf_payload = _get_json(f"{SPF_BASE_URL}/{urllib.parse.quote(str(event_id))}")
        if spf_payload.get("error") is False and isinstance(spf_payload.get("data"), list):
            print(f"  - Event '{ev.get('nama_event')}': {len(spf_payload['data'])} baris")
            all_rows.extend(spf_payload["data"])
    return all_rows


def extract_daerah(lokasi_formasi: str | None) -> str:
    """Ekstrak nama daerah/kota/provinsi dari teks `lokasi_formasi`."""
    if not lokasi_formasi or not lokasi_formasi.strip():
        return "Tidak Tercantum"

    text = " ".join(lokasi_formasi.split())

    # 1. Pola eksplisit Kab. / Kota
    m_kk = KAB_KOTA_RE.search(text)
    if m_kk:
        return m_kk.group(1).strip().title().replace("Kab ", "Kab. ")

    # 2. Nama provinsi di lokasi / unit kerja
    m_prov = PROVINCE_RE.search(text)
    if m_prov:
        val = m_prov.group(1).strip()
        if val.upper() in {"DKI JAKARTA", "JAKARTA"}:
            return "DKI Jakarta"
        if val.upper() in {"DI YOGYAKARTA", "YOGYAKARTA"}:
            return "DI Yogyakarta"
        if val.upper() in {"NTB", "NTT"}:
            return val.upper()
        return val.title()

    # 3. Nama kota/lokasi balai/RS/unit daerah
    m_city = CITY_RE.search(text)
    if m_city:
        return m_city.group(1).strip().title()

    # 4. Pembagian Wilayah I / II / III (mis. BGN / Kemenhut)
    m_wil = WILAYAH_RE.search(text)
    if m_wil:
        return f"Unit Regional ({m_wil.group(1).strip()})"

    return "Pusat / Tidak Tercantum Spesifik"


def classify_skb(jenis_pengadaan: str | None) -> tuple[str, str]:
    """Tentukan status Ada SKB dan SKB Full CAT berdasarkan jenis pengadaan."""
    jp = (jenis_pengadaan or "").strip().upper()
    if jp == "CPNS":
        return (
            "Ya (CPNS)",
            "Tidak tersedia di API SSCASN - Cek Pengumuman Instansi",
        )
    if "PPPK" in jp:
        return (
            f"Tidak ({jenis_pengadaan})",
            "Tidak Berlaku (PPPK)",
        )
    return ("Tidak Diketahui", "Cek Pengumuman Instansi")


ILLEGAL_EXCEL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_text(val: Any) -> Any:
    """Bersihkan karakter kontrol ilegal agar aman ditulis ke Excel."""
    if isinstance(val, str):
        return ILLEGAL_EXCEL_RE.sub("", val)
    return val


def format_rupiah(val: Any) -> str:
    """Format angka ke format Rupiah ringkas (contoh: Rp 6.360.320)."""
    if val is None or val == "":
        return ""
    try:
        num = int(float(val))
    except (ValueError, TypeError):
        return ""
    if num <= 0:
        return ""
    return f"Rp {num:,.0f}".replace(",", ".")


def format_estimasi_gaji(g_min: Any, g_max: Any) -> str:
    """Gabungkan penghasilan_min dan penghasilan_max menjadi string estimasi gaji."""
    s_min = format_rupiah(g_min)
    s_max = format_rupiah(g_max)
    if s_min and s_max:
        return s_min if s_min == s_max else f"{s_min} - {s_max}"
    return s_min or s_max or "Tidak tercantum"


def format_persyaratan(items: list[dict[str, Any]] | None) -> str:
    """Gabungkan daftar persyaratan menjadi teks ringkas."""
    if not items:
        return ""
    return " | ".join(
        str(item.get("nama", "")).strip()
        for item in items
        if item.get("nama")
    )


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    raw_data = [
        item for item in fetch_formasi()
        if (item.get("jenis_pengadaan") or "").strip().upper() == "CPNS"
    ]
    print(f"Berhasil mengambil {len(raw_data)} data formasi CPNS.")

    rows = []
    for item in raw_data:
        lokasi = item.get("lokasi_formasi") or ""
        ada_skb, skb_full_cat = classify_skb(item.get("jenis_pengadaan"))
        g_min = item.get("penghasilan_min")
        g_max = item.get("penghasilan_max")
        rows.append({
            "id": item.get("id"),
            "nama_event": item.get("nama_event"),
            "instansi": item.get("instansi"),
            "jenis_pengadaan": item.get("jenis_pengadaan"),
            "jenis_formasi": item.get("jenis_formasi"),
            "daerah": extract_daerah(lokasi),
            "ada_skb": ada_skb,
            "skb_full_cat": skb_full_cat,
            "estimasi_gaji": format_estimasi_gaji(g_min, g_max),
            "lokasi_formasi": lokasi,
            "jabatan_kode": item.get("jabatan_kode"),
            "nama_jabatan": item.get("nama_jabatan"),
            "group_pendidikan": item.get("group_pendidikan"),
            "nama_pendidikan": item.get("nama_pendidikan"),
            "jumlah_kebutuhan": item.get("jumlah"),
            "is_disabilitas": item.get("is_disabilitas"),
            "usia_min": item.get("usia_min"),
            "usia_max": item.get("usia_max"),
            "penghasilan_min": g_min,
            "penghasilan_max": g_max,
            "is_butuh_str": item.get("is_butuh_str"),
            "jobdesc": item.get("jobdesc"),
            "persyaratan": format_persyaratan(item.get("persyaratan")),
        })

    df = pd.DataFrame(rows).map(clean_text)

    csv_path = out_dir / "formasi_sscasn_2026.csv"
    xlsx_path = out_dir / "formasi_sscasn_2026.xlsx"

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    summary = (
        df.groupby(["instansi", "jenis_pengadaan", "ada_skb", "skb_full_cat"], dropna=False)
        .agg(
            total_baris_formasi=("id", "count"),
            total_kebutuhan=("jumlah_kebutuhan", "sum"),
            jumlah_daerah_terdeteksi=("daerah", "nunique"),
        )
        .reset_index()
        .sort_values(["instansi", "jenis_pengadaan"])
    )

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Daftar_Formasi", index=False)
        summary.to_excel(writer, sheet_name="Ringkasan_Instansi", index=False)

        # Auto-filter pada kedua sheet
        for sheet_name in ["Daftar_Formasi", "Ringkasan_Instansi"]:
            ws = writer.sheets[sheet_name]
            ws.auto_filter.ref = ws.dimensions
            ws.freeze_panes = "A2"

    print(f"Tersimpan CSV : {csv_path}")
    print(f"Tersimpan XLSX: {xlsx_path}")

    from build_dashboard_data import build_dashboard_data
    dash_path = build_dashboard_data(out_dir)
    print(f"Tersimpan Dash: {dash_path}")


if __name__ == "__main__":
    main()

