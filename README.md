# Dashboard Formasi CPNS SSCASN 2026

Scraper dan dashboard interaktif untuk daftar formasi CPNS dari portal `https://sscasn.bkn.go.id/daftar-formasi/`.

## Fitur
- Data khusus **CPNS** (20.200 baris formasi, 21 instansi, 631 daerah)
- Kolom tambahan: **Daerah**, **Estimasi Gaji**, **Ada SKB?**, dan **SKB Full CAT?**
- Filter interaktif dengan pencarian di dalam dropdown (**Instansi**, **Jenis Formasi**, **Daerah / Lokasi**, **Nama Pendidikan**)
- Grafik Top 8 Instansi & Top 8 Daerah, modal detail formasi, serta ekspor CSV hasil filter

## Menjalankan Scraper
```bash
python scrape_sscasn.py
```
Skrip akan mengambil data terbaru dari API SSCASN dan memperbarui `formasi_sscasn_2026.csv`, `formasi_sscasn_2026.xlsx`, dan `dashboard_data.js`.

