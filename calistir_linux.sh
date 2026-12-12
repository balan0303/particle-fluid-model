#!/usr/bin/env bash
# ============================================================
#  Parametre taramasi - Linux/macOS (kurulum + calistirma)
#  On planda:   ./calistir_linux.sh
#  Arka planda: nohup ./calistir_linux.sh > sonuclar_log.txt 2>&1 &
#  Baska goruntu: ./calistir_linux.sh foto.jpg
#  Kesilirse tekrar calistir: kaldigi yerden devam eder.
# ============================================================
set -e
cd "$(dirname "$0")"

IMG="${1:-girdi/resim.png}"
if [ ! -f "$IMG" ]; then
  mkdir -p girdi
  echo "HATA: $IMG bulunamadi. Goruntunu girdi/resim.png olarak koy." >&2
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "Sanal ortam olusturuluyor..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements_sweep.txt
fi

mkdir -p sonuclar/k_attraction sonuclar/k_repulsion sonuclar/gamma sonuclar/radius

# Uyku modunu engelle (varsa)
if command -v systemd-inhibit >/dev/null 2>&1 && systemd-inhibit --what=idle true >/dev/null 2>&1; then
  systemd-inhibit --what=idle:sleep --why="Parametre taramasi" \
    .venv/bin/python parameter_sweep.py --image "$IMG" --out sonuclar
else
  .venv/bin/python parameter_sweep.py --image "$IMG" --out sonuclar
fi
echo "Bitti. PNG'ler sonuclar/ klasorunde."
