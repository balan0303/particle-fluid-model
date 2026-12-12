"""
Parametre tarama (parameter sweep) scripti  -  v2

- 8-komsuluk (capraz) HER ZAMAN acik (kapatmak icin --no-diagonals)
- Daha hassas adimlar (0.05)
- max_cells (grid boyutu) 1'er 1'er taranir

Kullanim (proje kok klasorunden):
    python parameter_sweep.py --image resim.png
    python parameter_sweep.py --image resim.png --only max_cells
    python parameter_sweep.py --image resim.png --only k_attraction gamma

Mantik (one-at-a-time): her seferinde TEK parametre degisir, digerleri
DEFAULTS'taki degerde kalir. Her deger icin bir PNG uretilir:

    sonuclar_hassas/
        k_attraction/  k_attraction_0.05.png, k_attraction_0.1.png, ...
        k_repulsion/   ...
        gamma/         ...
        radius/        ...
        max_cells/     max_cells_8.png, max_cells_9.png, ...
        ozet.csv, sweep.log

Araligi/adimi degistirmek icin SWEEPS sozlugunu duzenle.
"""
import argparse
import csv
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")  # ekran/Qt gerekmez, dogrudan PNG'ye yazar
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PatchCollection
from matplotlib.patches import Circle

from core.grid import image_to_particle_system
from core.simulation import Simulation
from utils.image_processing import load_image

# --------------------------------------------------------------------------
# AYARLAR
# --------------------------------------------------------------------------
# Sabit tutulan varsayilan degerler (README'deki baslangic + GUI'deki grid=24)
DEFAULTS = dict(
    max_cells=24,
    k_attraction=0.8,
    k_repulsion=0.8,
    gamma=1.5,
    dt=0.01,
    steps=400,
    radius=0.45,
)

# Her parametre icin (baslangic, bitis, adim); bitis dahildir.
# Hepsi tamsayi verilirse (max_cells gibi) degerler tamsayi uretilir.
# Daha da hassas istersen adimi kucult: ornegin (0.01, 2.0, 0.01) -> 200 PNG.
# NOT: dt icin kucuk adim kullan (GUI'de max 0.05):  "dt": (0.005, 0.05, 0.005)
SWEEPS = {
    "k_attraction": (0.05, 2.0, 0.05),
    "k_repulsion":  (0.05, 2.0, 0.05),
    "gamma":        (0.05, 3.0, 0.05),
    "radius":       (0.05, 0.5, 0.05),   # kodda 0 < radius <= 0.5 zorunlu
    "max_cells":    (8, 40, 1),          # grid boyutu, 1'er 1'er
}
# --------------------------------------------------------------------------

LOG_FILE = None


def log(msg):
    """Hem ekrana hem sweep.log dosyasina yazar (arka planda izlemek icin)."""
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    if LOG_FILE:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def value_range(start, stop, step):
    """Float birikim hatasi olmadan [start, stop] araligini uretir."""
    n = int(round((stop - start) / step)) + 1
    vals = [start + i * step for i in range(n)]
    if all(isinstance(x, int) for x in (start, stop, step)):
        return vals
    return [round(v, 4) for v in vals]


def draw_particles(ax, system, radius, title):
    patches = [Circle((x, y), radius) for x, y in system.positions]
    ax.add_collection(PatchCollection(
        patches, facecolors=system.features, edgecolors="black", linewidths=0.3
    ))
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal", adjustable="box")
    x, y = system.positions[:, 0], system.positions[:, 1]
    pad = max(0.7, radius * 1.5)
    ax.set_xlim(float(x.min() - pad), float(x.max() + pad))
    ax.set_ylim(float(y.max() + pad), float(y.min() - pad))  # y ekseni ters (goruntu gibi)
    ax.axis("off")


def save_png(path, rgb_grid, initial, final, params, result, varied_name, diagonals):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), layout="constrained")
    axes[0].imshow(rgb_grid)
    axes[0].set_title(f"Grid'e donusturulmus goruntu ({initial.rows}x{initial.cols})", fontsize=10)
    axes[0].axis("off")
    draw_particles(axes[1], initial, params["radius"], "Baslangic")
    draw_particles(axes[2], final, params["radius"], "Simulasyon sonrasi")

    disp = np.linalg.norm(final.positions - initial.positions, axis=1).mean()
    param_text = " | ".join(
        (f"[{k}={v}]" if k == varied_name else f"{k}={v}") for k, v in params.items()
    )
    fig.suptitle(
        f"{param_text} | 8-komsuluk={'acik' if diagonals else 'kapali'}\n"
        f"ort. yer degistirme={disp:.3f} | min mesafe={result['minimum_distance']:.3f} "
        f"(hedef {result['target_distance']:.2f}) | penetrasyon={result['residual_penetration']:.5f}",
        fontsize=9,
    )
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return float(disp)


def prevent_sleep():
    """Windows'ta tarama sirasinda bilgisayarin uykuya gecmesini engeller."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        except Exception:
            pass


def main():
    prevent_sleep()
    ap = argparse.ArgumentParser(description="Parametre tarama + PNG ciktilari")
    ap.add_argument("--image", required=True, help="Girdi goruntusu yolu")
    ap.add_argument("--out", default="sonuclar_hassas", help="Cikti klasoru")
    ap.add_argument("--max-cells", type=int, default=DEFAULTS["max_cells"],
                    help="Diger parametreler taranirken kullanilan sabit grid boyutu")
    ap.add_argument("--no-diagonals", action="store_true",
                    help="8-komsulugu KAPAT (varsayilan: acik)")
    ap.add_argument("--only", nargs="+", choices=list(SWEEPS), help="Sadece bu parametreleri tara")
    ap.add_argument("--force", action="store_true",
                    help="Var olan PNG'leri de yeniden uret (varsayilan: atla, kaldigi yerden devam)")
    args = ap.parse_args()
    global LOG_FILE

    diagonals = not args.no_diagonals
    base = dict(DEFAULTS)
    base["max_cells"] = args.max_cells

    image = load_image(args.image)
    base_initial, base_rgb = image_to_particle_system(image, max_cells=base["max_cells"])

    os.makedirs(args.out, exist_ok=True)
    LOG_FILE = os.path.join(args.out, "sweep.log")
    names = args.only or list(SWEEPS)
    for n in names:
        os.makedirs(os.path.join(args.out, n), exist_ok=True)
    log(f"Goruntu boyutu: {image.shape[1]}x{image.shape[0]} | 8-komsuluk: {'ACIK' if diagonals else 'kapali'}")
    log(f"Taban grid: {base_initial.rows} x {base_initial.cols} | Parcacik: {len(base_initial.positions)}")

    total = sum(len(value_range(*SWEEPS[n])) for n in names)
    done = 0
    rows = []
    t0 = time.time()
    csv_path = os.path.join(args.out, "ozet.csv")
    old_rows = {}
    if os.path.exists(csv_path) and not args.force:  # devam modu: eski satirlari koru
        with open(csv_path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                old_rows[(r["parametre"], r["deger"])] = r

    for name in names:
        folder = os.path.join(args.out, name)

        for value in value_range(*SWEEPS[name]):
            done += 1
            params = dict(base)
            params[name] = value
            tag = f"{name}_{value:g}"
            png_path = os.path.join(folder, f"{tag}.png")

            if os.path.exists(png_path) and not args.force:
                log(f"[{done}/{total}] {tag:<22} atlandi (PNG zaten var)")
                continue

            try:
                if name == "max_cells":  # grid boyutu degisiyor: sistemi yeniden kur
                    initial, rgb_grid = image_to_particle_system(image, max_cells=int(value))
                else:
                    initial, rgb_grid = base_initial, base_rgb
                t1 = time.time()
                sim = Simulation(
                    initial,
                    k_attraction=params["k_attraction"],
                    k_repulsion=params["k_repulsion"],
                    gamma=params["gamma"],
                    dt=params["dt"],
                    steps=params["steps"],
                    particle_radius=params["radius"],
                    include_diagonals=diagonals,
                )
                result = sim.run()
                disp = save_png(png_path, rgb_grid, initial, result["system"],
                                params, result, name, diagonals)
                status = f"ok ({time.time() - t1:.1f} sn)"
                rows.append(dict(
                    parametre=name, deger=value, durum="ok", png=png_path,
                    grid=f"{initial.rows}x{initial.cols}",
                    ort_yer_degistirme=round(disp, 5),
                    min_mesafe=round(result["minimum_distance"], 5),
                    hedef_mesafe=round(result["target_distance"], 5),
                    penetrasyon=round(result["residual_penetration"], 6),
                    **{f"p_{k}": v for k, v in params.items()},
                    p_8komsuluk=diagonals,
                ))
            except Exception as exc:  # kararsizlik vb. durumda tarama devam etsin
                status = f"HATA: {exc}"
                rows.append(dict(parametre=name, deger=value, durum=status, png="",
                                 **{f"p_{k}": v for k, v in params.items()},
                                 p_8komsuluk=diagonals))

            log(f"[{done}/{total}] {tag:<22} {status}")

    # Ozet CSV (eski + yeni satirlar birlestirilir)
    new_keys = {(r["parametre"], str(r["deger"])) for r in rows}
    rows = [r for k, r in old_rows.items() if k not in new_keys] + rows
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    log(f"BITTI ({time.time() - t0:.1f} sn). PNG'ler: {args.out}/<parametre>/ | Ozet: {csv_path}")


if __name__ == "__main__":
    sys.exit(main())