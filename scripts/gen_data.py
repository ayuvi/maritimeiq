"""Generator data dummy Ide 14 · Platform Integrasi Data Antar Lini Bisnis (grup pelayaran fiktif "Arunika Maritim Group").

Deterministik (seed tetap). Tiga sumber dengan format berbeda:
  shipping  -> JSON (disajikan lewat mock REST di API)   : voyages.json, manifest.json
  terminal  -> CSV  (gaya export TOS)                    : terminal_events.csv, terminal_berth.csv
  logistik  -> Excel                                     : logistik.xlsx (sheet trucking, gudang, kapasitas)

Skenario: normal | telat (data terminal kemarin dan hari ini belum masuk) | rusak (event_type baru + kontainer yatim di terminal).
Masalah kualitas yang ditanam di semua skenario: duplikat, kolom kosong, nilai di luar batas, nomor kontainer
dengan check digit salah, spasi/huruf kecil. Semua data fiktif; nama pelabuhan nyata hanya sebagai lokasi.

Pakai: python3 gen_data.py <out_dir> [--skenario normal|telat|rusak] [--seed 14]
"""
import argparse
import datetime as dt
import json
import os
import random

import pandas as pd

HURUF = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
NILAI_HURUF = [10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 34, 35, 36, 37, 38]
WIB = dt.timezone(dt.timedelta(hours=7))

RUTE = [("IDJKT", "IDSUB", "Jakarta - Surabaya"), ("IDJKT", "IDBLW", "Jakarta - Belawan"),
        ("IDSUB", "IDMAK", "Surabaya - Makassar"), ("IDJKT", "IDMAK", "Jakarta - Makassar")]
PELABUHAN = {"IDJKT": "Tanjung Priok", "IDSUB": "Tanjung Perak", "IDBLW": "Belawan", "IDMAK": "Makassar"}
KAPAL = ["KM Arunika Satu", "KM Arunika Dua", "KM Arunika Tiga"]
# (kapal, indeks rute, hari ATA relatif terhadap hari ini, selisih ETA-ATA dalam jam; positif = terlambat)
VOYAGE_PLAN = [
    (0, 0, -27, 2), (1, 3, -24, 19), (2, 1, -21, 5), (0, 3, -18, 26), (1, 0, -15, -1), (2, 2, -12, 7),
    (0, 1, -9, 3), (1, 3, -6, 22), (2, 0, -4, 1), (0, 2, -3, 9), (2, 3, -1, 14), (1, 1, 2, 0),
]
GUDANG = [("GDG-CAKUNG", 80), ("GDG-GEDANGAN", 60), ("GDG-TAMBAKLOROK", 70)]


def check_digit(kode10: str) -> int:
    total = 0
    for i, ch in enumerate(kode10):
        v = int(ch) if ch.isdigit() else NILAI_HURUF[HURUF.index(ch)]
        total += v * (2 ** i)
    return total % 11 % 10


def nomor_valid(prefix: str, serial: int) -> str:
    kode = f"{prefix}{serial:06d}"
    return kode + str(check_digit(kode))


def fmt(t):
    return None if t is None else t.strftime("%Y-%m-%d %H:%M:%S")


def generate(out_dir: str, skenario: str = "normal", seed: int = 14, now: dt.datetime | None = None) -> dict:
    rng = random.Random(seed)
    now = (now or dt.datetime.now(WIB).replace(tzinfo=None)).replace(second=0, microsecond=0)
    hari0 = dt.datetime.combine(now.date(), dt.time(0, 0))
    for sub in ("shipping", "terminal", "logistik"):
        os.makedirs(os.path.join(out_dir, sub), exist_ok=True)

    # ---------------- voyage + manifest
    voyages, manifest, kontainer = [], [], []
    serial = 100
    prefixes = ["ARMU", "ARNU", "ABCU"]
    for n, (kp, ri, hari_ata, selisih) in enumerate(VOYAGE_PLAN, start=1):
        pol, pod, _ = RUTE[ri]
        ata = hari0 + dt.timedelta(days=hari_ata, hours=rng.randint(3, 14), minutes=rng.choice([0, 15, 30, 45]))
        eta = ata - dt.timedelta(hours=selisih)
        lama = {"IDJKT-IDSUB": 2, "IDJKT-IDBLW": 4, "IDSUB-IDMAK": 3, "IDJKT-IDMAK": 5}[f"{pol}-{pod}"]
        atd = ata - dt.timedelta(days=lama, hours=rng.randint(0, 5))
        etd = atd + dt.timedelta(hours=rng.choice([-2, 0, 1]))
        vid = f"AR{n:03d}"
        tiba = ata <= now
        voyages.append({"voyage_id": vid, "kapal": KAPAL[kp], "pol": pol, "pod": pod, "etd": fmt(etd), "atd": fmt(atd),
                        "eta": fmt(eta), "ata": fmt(ata) if tiba else None})
        for _ in range(rng.randint(18, 24)):
            serial += rng.randint(1, 9)
            no = nomor_valid(prefixes[serial % 3] if (n, serial) != (1, 0) else "ABCU", serial)
            ukuran = rng.choice([20, 20, 40, 40, 40])
            kontainer.append({"no": no, "ukuran": ukuran, "voyage": vid, "pod": pod, "ata": ata if tiba else None})
            manifest.append({"voyage_id": vid, "container_no": no, "ukuran_ft": ukuran, "bl_no": f"BL{n:03d}{rng.randint(1000, 9999)}"})
    # contoh tetap untuk pertanyaan "posisi kontainer ABCU1234567": serial 123456 -> ABCU123456 + check digit
    contoh_no = nomor_valid("ABCU", 123456)
    kontainer[3]["no"] = contoh_no
    manifest[3]["container_no"] = contoh_no

    # ---------------- terminal events, trucking, gudang (kebenaran dasar dulu, lalu diberi "kotoran")
    ev, truk, gud = [], [], []
    dwell_mu = {}
    eid = 0
    tid = 0
    for k in kontainer:
        if k["ata"] is None:
            continue
        discharge = k["ata"] + dt.timedelta(hours=rng.randint(2, 30), minutes=rng.randint(0, 59))
        if discharge > now:
            continue
        eid += 1
        ev.append({"event_id": f"EV{eid:05d}", "container_no": k["no"], "event_type": "DISCHARGE", "event_ts": fmt(discharge),
                   "terminal": k["pod"], "ukuran_ft": k["ukuran"]})
        r = rng.random()
        dwell = rng.uniform(0.5, 4) if r < 0.70 else rng.uniform(4, 8) if r < 0.92 else rng.uniform(8, 16)
        gate_out = discharge + dt.timedelta(days=dwell)
        dwell_mu[k["no"]] = dwell
        if gate_out > now:
            continue
        eid += 1
        ev.append({"event_id": f"EV{eid:05d}", "container_no": k["no"], "event_type": "GATE_OUT", "event_ts": fmt(gate_out),
                   "terminal": k["pod"], "ukuran_ft": k["ukuran"]})
        g, _kap = GUDANG[rng.randrange(len(GUDANG))]
        jadwal = gate_out + dt.timedelta(hours=rng.randint(5, 8))
        telat = rng.random() < 0.22
        aktual = jadwal + dt.timedelta(minutes=rng.randint(40, 300)) if telat else jadwal - dt.timedelta(minutes=rng.randint(0, 90))
        if aktual > now:
            truk.append({"container_no": k["no"], "gudang": g, "jadwal_antar": fmt(jadwal), "aktual_antar": None, "status": "DALAM_PERJALANAN"})
            continue
        truk.append({"container_no": k["no"], "gudang": g, "jadwal_antar": fmt(jadwal), "aktual_antar": fmt(aktual), "status": "TIBA"})
        kosong = None
        if rng.random() < 0.88:
            kosong = aktual + dt.timedelta(days=rng.uniform(1, 7))
            if kosong > now:
                kosong = None
        gud.append({"container_no": k["no"], "gudang": g, "tiba_ts": fmt(aktual), "kosong_kembali_ts": fmt(kosong)})
    for i, t in enumerate(truk, start=1):
        t["trip_id"] = f"TR{i:05d}"
        t["plat_truk"] = f"B {rng.randint(1000, 9999)} {rng.choice(['KXA', 'KXB', 'TRC', 'UDN'])}"
    kapasitas = [{"gudang": g, "kapasitas_box": c} for g, c in GUDANG]

    # ---------------- berth (panggilan kapal di terminal)
    berth = []
    for v in voyages:
        if v["ata"] is None:
            continue
        sandar = dt.datetime.fromisoformat(v["ata"]) + dt.timedelta(hours=rng.randint(1, 4))
        tolak = sandar + dt.timedelta(hours=rng.randint(14, 40))
        muat = rng.randint(12, 26)
        berth.append({"voyage_id": v["voyage_id"], "terminal": v["pod"], "dermaga": f"D{rng.randint(1, 4)}", "sandar_ts": fmt(sandar),
                      "tolak_ts": fmt(tolak), "box_dimuat": muat, "teu_dimuat": muat + rng.randint(4, 12)})

    # ---------------- masalah kualitas (ada di semua skenario)
    dup_ev = rng.sample(ev, 6)
    ev += [dict(e) for e in dup_ev]
    ev.append({"event_id": "EV90001", "container_no": None, "event_type": "GATE_OUT", "event_ts": fmt(now - dt.timedelta(days=3)), "terminal": "IDJKT", "ukuran_ft": 40})
    ev.append({"event_id": "EV90002", "container_no": "", "event_type": "DISCHARGE", "event_ts": fmt(now - dt.timedelta(days=5)), "terminal": "IDSUB", "ukuran_ft": 20})
    ev.append({"event_id": "EV90003", "container_no": None, "event_type": "DISCHARGE", "event_ts": fmt(now - dt.timedelta(days=6)), "terminal": "IDMAK", "ukuran_ft": 40})
    ev.append({"event_id": "EV90004", "container_no": kontainer[10]["no"], "event_type": "GATE_OUT", "event_ts": "2099-01-01 08:00:00", "terminal": "IDJKT", "ukuran_ft": 40})
    ev.append({"event_id": "EV90005", "container_no": kontainer[11]["no"], "event_type": "DISCHARGE", "event_ts": fmt(now - dt.timedelta(days=4)), "terminal": "IDJKT", "ukuran_ft": 45})
    ev.append({"event_id": "EV90006", "container_no": kontainer[12]["no"][:-1] + str((int(kontainer[12]["no"][-1]) + 3) % 10), "event_type": "DISCHARGE",
               "event_ts": fmt(now - dt.timedelta(days=7)), "terminal": "IDSUB", "ukuran_ft": 20})
    truk += [dict(t) for t in rng.sample(truk, 4)]
    truk.append({"trip_id": "TR90001", "container_no": None, "gudang": "GDG-CAKUNG", "jadwal_antar": fmt(now - dt.timedelta(days=2)), "aktual_antar": fmt(now - dt.timedelta(days=2)), "status": "TIBA", "plat_truk": "B 1234 KXA"})
    truk.append({"trip_id": "TR90002", "container_no": kontainer[20]["no"], "gudang": "GDG-GEDANGAN", "jadwal_antar": fmt(now - dt.timedelta(days=2)), "aktual_antar": "2099-01-01 08:00:00", "status": "TIBA", "plat_truk": "B 4321 TRC"})
    truk[5]["container_no"] = " " + truk[5]["container_no"].lower() + " "  # spasi + huruf kecil: Silver merapikan
    berth.append({"voyage_id": "AR003", "terminal": "IDBLW", "dermaga": "D9", "sandar_ts": fmt(now - dt.timedelta(days=1)),
                  "tolak_ts": fmt(now - dt.timedelta(days=2)), "box_dimuat": 10, "teu_dimuat": 14})
    manifest += [dict(m) for m in rng.sample(manifest, 3)]
    voyages.append(dict(voyages[4]))

    # ---------------- skenario
    if skenario == "telat":
        batas = (hari0 - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        ev = [e for e in ev if (e["event_ts"] or "") < batas]
        berth = [b for b in berth if b["sandar_ts"] < batas]
    elif skenario == "rusak":
        asing = nomor_valid("ARXU", 777777)
        ev.append({"event_id": "EV90101", "container_no": kontainer[30]["no"], "event_type": "TRANSHIP", "event_ts": fmt(now - dt.timedelta(days=1)), "terminal": "IDJKT", "ukuran_ft": 40})
        ev.append({"event_id": "EV90102", "container_no": asing, "event_type": "DISCHARGE", "event_ts": fmt(now - dt.timedelta(days=1)), "terminal": "IDJKT", "ukuran_ft": 20})

    # ---------------- tulis berkas
    with open(os.path.join(out_dir, "shipping", "voyages.json"), "w") as f:
        json.dump(voyages, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "shipping", "manifest.json"), "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    pd.DataFrame(ev).to_csv(os.path.join(out_dir, "terminal", "terminal_events.csv"), index=False)
    pd.DataFrame(berth).to_csv(os.path.join(out_dir, "terminal", "terminal_berth.csv"), index=False)
    cols_t = ["trip_id", "container_no", "gudang", "plat_truk", "jadwal_antar", "aktual_antar", "status"]
    with pd.ExcelWriter(os.path.join(out_dir, "logistik", "logistik.xlsx")) as xw:
        pd.DataFrame(truk)[cols_t].to_excel(xw, sheet_name="trucking", index=False)
        pd.DataFrame(gud).to_excel(xw, sheet_name="gudang", index=False)
        pd.DataFrame(kapasitas).to_excel(xw, sheet_name="kapasitas", index=False)
    meta = {"as_of": now.date().isoformat(), "data_per": now.strftime("%Y-%m-%d %H:%M:%S"), "skenario": skenario, "seed": seed,
            "kontainer_contoh": contoh_no, "voyage": len(voyages), "manifest": len(manifest), "terminal_events": len(ev), "terminal_berth": len(berth),
            "trucking": len(truk), "gudang": len(gud)}
    with open(os.path.join(out_dir, "_meta.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--skenario", default="normal", choices=["normal", "telat", "rusak"])
    ap.add_argument("--seed", type=int, default=14)
    a = ap.parse_args()
    print(json.dumps(generate(a.out_dir, a.skenario, a.seed), ensure_ascii=False))
