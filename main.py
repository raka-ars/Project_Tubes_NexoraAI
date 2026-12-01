"""
Program utama CLI untuk menjalankan orkestrasi Multi-Agent UMKM FORECAST AI
serta menampilkan ringkasan hasil seluruh UMKM pada dataset.
"""

from __future__ import annotations

from src.graph import graf_semua_umkm, graf_umkm


def jalankan() -> None:
    print("=== UMKM FORECAST AI (LangGraph + LangChain + Groq) ===\n")
    hasil_utama = graf_umkm.invoke({
        "nama_umkm": "Warung Makan Berkah",
        "kategori": "Kuliner",
        "lokasi": "Surabaya",
        "hari_operasional": 7,
        "use_llm": True,
    })

    fc = hasil_utama["forecast_results"]
    print(f"UMKM          : {hasil_utama['nama_umkm']} ({hasil_utama['kategori']} - {hasil_utama['lokasi']})")
    print(f"Model Terbaik : {hasil_utama['best_model_name']}")
    print(f"Prediksi 7H   : Rp{fc['prediksi_7_hari']:,.0f} ({fc['perubahan_7_hari_pct']:+.1f}%)")
    print(f"Prediksi 30H  : Rp{fc['prediksi_30_hari']:,.0f} ({fc['perubahan_30_hari_pct']:+.1f}%)")
    print(f"Prediksi 12B  : Rp{fc['prediksi_12_bulan']:,.0f} ({fc['perubahan_12_bulan_pct']:+.1f}%)")
    print(f"Tren          : {fc['tren_prediksi']}")
    print("\n--- Jejak Orkestrasi Agen ---")
    for t in hasil_utama.get("agent_trace", []):
        print(f"[{t['step']}] {t['agent']} ({t['status']}, {t['duration_ms']}ms): {t['summary']}")

    print("\n--- Ringkasan Seluruh Dataset UMKM ---")
    batch = graf_semua_umkm.invoke({"jalankan_semua": True})
    print(f"{'Nama UMKM':<26} {'Kategori':<15} {'Model':<18} {'30 Hari':>14} {'Alert'}")
    for row in batch["hasil"]:
        print(
            f"{row['nama_umkm']:<26} {row['kategori']:<15} {row['best_model']:<18} "
            f"Rp{row['prediksi_30_hari']:>11,.0f} {row['alert_level']}"
        )


if __name__ == "__main__":
    jalankan()
