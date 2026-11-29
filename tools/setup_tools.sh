#!/bin/bash
# One-time setup for a new chat/workspace (Profit Map / Inside 60 video production).
# Run:  bash setup_tools.sh
set -e
P=$HTTPS_PROXY
pip install -q --break-system-packages --proxy $P edge-tts faster-whisper librosa soundfile pedalboard pydub audioop-lts noise shapely trimesh rembg "pillow>=12.2"
mkdir -p ~/tools && cd ~/tools && [ -f package.json ] || npm init -y >/dev/null
env -u NO_PROXY -u no_proxy -u npm_config_noproxy npm i --noproxy "" three@0.170.0 gsap@3.12.5 d3@7.9.0 topojson-client@3.1.0 world-atlas@2.0.2
echo "DONE: edge-tts, faster-whisper, librosa, pedalboard, pydub, rembg, trimesh, three.js, gsap, d3 + world maps"
# Notes:
# - faster-whisper: decode audio with ffmpeg to 16 kHz float32 numpy and pass the array (PyAV open() bug).
# - edge-tts / HuggingFace downloads: export SSL_CERT_FILE=/root/.ccr/ca-bundle.crt REQUESTS_CA_BUNDLE=/root/.ccr/ca-bundle.crt and pass proxy=os.environ["HTTPS_PROXY"].
