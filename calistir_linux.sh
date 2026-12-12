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

# Goruntu: parametre verilmediyse girdi/ klasorundeki ilk goruntuyu otomatik bul
mkdir -p girdi
IMG="${1:-$(find girdi -maxdepth 1 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.bmp' -o -iname '*.tif' -o -iname '*.tiff' \) | sort | head -n 1)}"
if [ -z "$IMG" ] || [ ! -f "$IMG" ]; then
  echo "HATA: goruntu bulunamadi. girdi/ klasorune bir goruntu koy (adi onemli degil)" >&2
  echo "veya: ./calistir_linux.sh /tam/yol/goruntu.png" >&2
  exit 1
fi
echo "Kullanilan goruntu: $IMG"

if [ ! -x ".venv/bin/python" ]; then
  echo "Sanal ortam olusturuluyor..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements_sweep.txt
fi


# Uyku modunu engelle (varsa)
if command -v systemd-inhibit >/dev/null 2>&1 && systemd-inhibit --what=idle true >/dev/null 2>&1; then
  systemd-inhibit --what=idle:sleep --why="Parametre taramasi" \
    .venv/bin/python parameter_sweep.py --image "$IMG" --out sonuclar_hassas
else
  .venv/bin/python parameter_sweep.py --image "$IMG" --out sonuclar_hassas
fi
echo "Bitti. PNG'ler sonuclar_hassas/ klasorunde."