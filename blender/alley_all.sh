#!/bin/zsh
# whole alley pipeline: textures -> props -> model + light bake -> denoise -> webp -> pages.   ./blender/alley_all.sh [lightmap px] [samples]
cd "${0:A:h}/.." && python3 blender/alley_textures.py && ./run.sh alley_props --factory-startup && ./run.sh build_alley --factory-startup ${1:-2048} ${2:-128} && ./run.sh denoise_lightmap --factory-startup alley/lm && python3 blender/encode_alley_lm.py && cd demo && node build_alley.mjs
