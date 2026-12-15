#!/bin/bash
# Starts the lens stage by itself once the main run has been analysed and this
# machine's GPU is free (the Qwen 27B run uses it until then). Detached; does not
# survive a reboot. Log: results/lens/chain.log. Each step is resumable; to redo by
# hand run the three commands below in order.
cd /home/smutchle/ads_5984/agentic_ai_bias
L=results/lens; mkdir -p $L
log() { echo "$(date -u +%FT%TZ) $*" >> $L/chain.log; }
log "waiting for results/main_analysis_2026-12-14.txt"
until [ -s results/main_analysis_2026-12-14.txt ]; do sleep 300; done
if grep -q Traceback results/main_analysis_2026-12-14.txt; then log "STOP: the main analysis failed; lens stage not started"; exit 1; fi
log "main analysis is there; waiting for 14 GB of free GPU memory"
until [ "$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)" -ge 14000 ]; do sleep 120; done
log "GPU free; reference-name check on GPU"
if ! conda run -n jlens --no-capture-output python lens/lens_stage.py check --device cuda --out $L/gpu_check > $L/gpu_check.log 2>&1; then
  log "STOP: reference-name check failed on GPU (see $L/gpu_check.log); readings not started"; exit 1; fi
log "check passed; reading 2,240 items"
for try in 1 2 3; do
  conda run -n jlens --no-capture-output python lens/lens_stage.py read --device cuda >> $L/read.log 2>&1 && break
  log "read stopped (try $try); retrying in 5 minutes"; sleep 300
done
python3 lens/analyze_lens.py $L > $L/lens_analysis.txt 2>&1 && log "LENS DONE: $L/lens_analysis.txt" || log "analysis failed; see $L/lens_analysis.txt"
