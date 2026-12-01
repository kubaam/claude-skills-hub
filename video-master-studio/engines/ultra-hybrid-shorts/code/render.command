#!/bin/bash
# ULTRA-HYBRID render (Mac/Linux). Double-click (Mac) or: bash render.command
# Pick a video -> hard gates -> preview (540x960) or full HD (1080x1920) on YOUR computer -> master + QA when a mix exists.
cd "$(dirname "$0")" || exit 1
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
pause() { read -r -p "${1:-Press Enter to close}"; }
if ! command -v node >/dev/null; then echo "Install Node.js (LTS) from https://nodejs.org, then run this again."; pause; exit 1; fi
if [ ! -d node_modules/remotion ]; then echo "First run: installing (a few minutes)..."; npm ci --no-audit --no-fund || { pause "npm ci failed. Press Enter"; exit 1; }; fi
VIDS=(); while IFS= read -r d; do VIDS+=("$(basename "$d")"); done < <(ls -d src/videos/[0-9]*/ 2>/dev/null | sort)
[ ${#VIDS[@]} -gt 0 ] || { echo "No videos in src/videos (folders must start with a number)."; pause; exit 1; }
echo "Videos:"; for i in "${!VIDS[@]}"; do echo "  $((i+1))) ${VIDS[$i]}"; done
n=1; if [ ${#VIDS[@]} -gt 1 ]; then read -r -p "Which video? " n; fi
[[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -ge 1 ] && [ "$n" -le ${#VIDS[@]} ] || { echo "Pick a number from 1 to ${#VIDS[@]}."; pause; exit 1; }
export VIDEO=${VIDS[$((n-1))]}
echo "== checks =="; npx tsx --tsconfig "src/videos/$VIDEO/tsconfig.json" src/engine/check/gates.ts || { echo "CHECKS FAILED - send this window to Claude."; pause; exit 1; }
echo "1) Preview (540x960)   2) Full HD (1080x1920)   3) Basic look preview (no post, fastest)"; read -r -p "Choose 1, 2 or 3: " c
case "$c" in 2) COMP=Video; SUF=full;; 3) COMP=Basic; SUF=basic;; *) COMP=Preview; SUF=preview;; esac
mkdir -p out; F="out/${VIDEO}_${SUF}.mp4"; k=2; while [ -e "$F" ]; do F="out/${VIDEO}_${SUF}_v$k.mp4"; k=$((k+1)); done
npx remotion render src/index.ts "$COMP" "$F" --codec h264 --concurrency=2 --gl="${REMOTION_GL:-angle}" || { echo "Render failed. Send this window to Claude."; pause; exit 1; }
echo "Saved: $F"
MIX="work/$VIDEO/mix_raw.wav"
if [ -f "$MIX" ]; then python3 tools/finish.py "$F" "$MIX" "${VIDEO}_${SUF}" --outdir out; [ $? -eq 2 ] && echo "QA found hard fails (see above). Send this window to Claude."; fi
command -v open >/dev/null && open out
pause "Done. Press Enter to close."
