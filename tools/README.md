# Extra tools (from the owner's other chat, "Profit Map" style)
`bash tools/setup_tools.sh` installs: edge-tts, faster-whisper (speech-to-text with word timings: `python3 tools/stt.py audio.mp3`),
librosa, pedalboard, pydub, rembg (remove photo backgrounds), trimesh, shapely, noise, and in ~/tools: three.js, gsap, d3,
topojson-client + world-atlas (world maps). Use them when a video needs animated maps (d3 + world-atlas),
cut-out product photos (rembg) or captions timed to an existing voice (stt.py).
