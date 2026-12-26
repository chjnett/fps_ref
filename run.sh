#!/bin/zsh
# usage: ./run.sh build | render <blend> <prefix> <views> [samples] [width]
cd "${0:A:h}"; B=/Applications/Blender.app/Contents/MacOS/Blender
F='Error|error|Traceback|line [0-9]|TRIS|Saved|DONE'
case $1 in
 build) $B -b --factory-startup --python-exit-code 1 -P blender/build_pistol.py 2>&1 | grep -E "$F";;
 render) $B -b $2 --python-exit-code 1 -P blender/render.py -- "${@:3}" 2>&1 | grep -E "$F";;
 *) $B -b ${2:---factory-startup} --python-exit-code 1 -P blender/$1.py -- "${@:3}" 2>&1 | grep -E "$F";;
esac
