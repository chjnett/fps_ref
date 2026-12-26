#!/bin/zsh
# whole street: ./blender/town_all.sh [lightmap px] [samples]      (needs build/exit.blend from build_exit.py)
cd "${0:A:h}/.."; set -e -o pipefail
[[ $(df -m . | awk 'NR==2{print $4}') -gt 1200 ]] || { echo "less than 1.2 GB of disk space left"; exit 1 }
python3 blender/street_textures.py; ./run.sh build_town --factory-startup ${1:-3072} ${2:-160}
for n in town_lm exit_town_lm; do ./run.sh denoise_lightmap --factory-startup $n; done; rm -f build/lm_dn.exr; python3 blender/encode_town_lm.py
