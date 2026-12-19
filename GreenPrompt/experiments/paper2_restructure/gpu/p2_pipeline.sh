#!/bin/bash
# Paper 2 one-shot pipeline for a fresh rented A100. Each step writes a DONE marker in /root/work/status/.
# Nothing else may use the GPU while a measurement step runs. All energy numbers come from this one card.
# Layout expected on the instance:
#   /root/work/paper1_round3/gpu/   (Paper 1 Step 0 scripts, reused unchanged)
#   /root/work/paper2/gpu/          (this folder: p2_run.py, grade*.py, gpumeter.py, items/)
set -u
W=/root/work
PY=/venv/main/bin/python
S=$W/status
mkdir -p $S $W/runs
log() { echo "$(date -u +%H:%M:%S) $*" >> $S/pipeline.log; }

step() {  # step NAME command...
  local name=$1; shift
  if [ -f $S/$name.done ]; then log "skip $name"; return 0; fi
  log "start $name"
  if "$@" > $S/$name.log 2>&1; then touch $S/$name.done; log "done $name"; else log "FAILED $name"; exit 1; fi
}

MODELS="ministral-3:3b llama3.2:3b gemma3:4b llama3.1:8b granite4.2:8b qwen3.5:9b gemma3:12b mistral-nemo:12b phi4:14b \
mistral-small3.2:24b gemma3:27b qwen3:30b-a3b-instruct-2507-q4_K_M gemma4:26b qwen3:32b"

setup_ollama() {
  command -v zstd > /dev/null || (apt-get update -qq && apt-get install -y -qq zstd)
  until curl -fL --retry 30 --retry-delay 5 --speed-limit 100000 --speed-time 30 -C - \
      -o $W/ollama.tar.zst "https://ollama.com/download/ollama-linux-amd64.tar.zst?version=0.40.22"; do sleep 5; done
  rm -rf /usr/local/bin/ollama /usr/local/lib/ollama
  tar -C /usr --use-compress-program=unzstd -xf $W/ollama.tar.zst
  /usr/bin/ollama --version
  pkill -f "ollama serve" || true
  OLLAMA_KEEP_ALIVE=30m setsid nohup /usr/bin/ollama serve > $W/ollama_serve.log 2>&1 < /dev/null &
  sleep 8
  grep -q 'inference compute.*library=CUDA' $W/ollama_serve.log   # refuse a CPU-only server
  # Step 0 models (Paper 1 protocol), then the Paper 2 pool
  for m in llama3.2:latest mistral:7b-instruct-v0.3-q4_0 $MODELS; do until ollama pull $m; do sleep 5; done; done
  ollama list > $W/runs/ollama_list.txt
}

setup_python() {
  uv pip install --python $PY nvidia-ml-py pandas scipy requests codecarbon==3.2.8 datasets
}

cd $W/paper2/gpu
( step setup_python setup_python ) &
step setup_ollama setup_ollama &
wait
for n in setup_python setup_ollama; do [ -f $S/$n.done ] || { log "setup incomplete: $n"; exit 1; }; done
# P2-3: Step 0 on this card, Paper 1 scripts unchanged
step g0 bash -c "cd $W/paper1_round3/gpu && $PY g0_validate.py --out $W/runs/g0"
step g0b bash -c "cd $W/paper1_round3/gpu && $PY g0b_supplement.py $W/runs/g0"
# smoke test: 2 models, 3 items per task, calibration included; then wait for the go flag
step smoke $PY p2_run.py --out $W/runs/smoke --models ministral-3:3b,qwen3:32b --n_per_task 3
step smoke_grade $PY grade_all.py --runs $W/runs/smoke
log "waiting for p2_go (check smoke outputs)"
until [ -f $S/p2_go ]; do sleep 20; done
step p2_run $PY p2_run.py --out $W/runs/p2 --models "$(echo $MODELS | tr ' ' ',')"
step p2_grade $PY grade_all.py --runs $W/runs/p2
log "PIPELINE COMPLETE"
