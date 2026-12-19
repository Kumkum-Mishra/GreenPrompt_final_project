#!/bin/bash
# Paper 2 pipeline for an instance whose root disk is too small for the 14-model pool (16 GB).
# Same steps, scripts and settings as p2_pipeline.sh; ONLY the model storage differs (procedural deviation):
#   models live on the RAM disk /dev/shm/ollama and are pulled one at a time: pull -> measure -> delete.
# No download runs while a measurement runs (pull finishes before p2_run starts for that model).
set -u
W=/root/work
PY=/venv/main/bin/python
S=$W/status
export OLLAMA_MODELS=/dev/shm/ollama
mkdir -p $S $W/runs $OLLAMA_MODELS
log() { echo "$(date -u +%H:%M:%S) $*" >> $S/pipeline.log; }

step() {  # step NAME command...
  local name=$1; shift
  if [ -f $S/$name.done ]; then log "skip $name"; return 0; fi
  log "start $name"
  if "$@" > $S/$name.log 2>&1; then touch $S/$name.done; log "done $name"; else log "FAILED $name"; exit 1; fi
}

MODELS="ministral-3:3b llama3.2:3b gemma3:4b llama3.1:8b granite4.2:8b qwen3.5:9b gemma3:12b mistral-nemo:12b phi4:14b \
mistral-small3.2:24b gemma3:27b qwen3:30b-a3b-instruct-2507-q4_K_M gemma4:26b qwen3:32b"

start_server() {
  pkill -f "ollama serve" || true
  sleep 2
  OLLAMA_MODELS=$OLLAMA_MODELS OLLAMA_KEEP_ALIVE=30m setsid nohup /usr/bin/ollama serve >> $W/ollama_serve.log 2>&1 < /dev/null &
  for i in $(seq 1 30); do curl -sf http://127.0.0.1:11434/api/version > /dev/null && return 0; sleep 2; done
  return 1
}

setup_ollama() {
  command -v zstd > /dev/null || (apt-get update -qq && apt-get install -y -qq zstd)
  until curl -fL --retry 30 --retry-delay 5 --speed-limit 100000 --speed-time 30 -C - \
      -o $W/ollama.tar.zst "https://ollama.com/download/ollama-linux-amd64.tar.zst?version=0.40.22"; do sleep 5; done
  rm -rf /usr/local/bin/ollama /usr/local/lib/ollama
  tar -C /usr --use-compress-program=unzstd -xf $W/ollama.tar.zst
  rm -f $W/ollama.tar.zst
  /usr/bin/ollama --version
  start_server
  sleep 3
  grep -q 'inference compute.*library=CUDA' $W/ollama_serve.log   # refuse a CPU-only server
}

setup_python() {
  uv pip install --python $PY nvidia-ml-py pandas scipy requests codecarbon==3.2.8 datasets
}

pull() { for m in "$@"; do until ollama pull $m; do sleep 5; done; done; ollama list >> $W/runs/ollama_list.txt; }
drop() { for m in "$@"; do ollama rm $m || true; done; }

cd $W/paper2/gpu
step setup_python setup_python
step setup_ollama setup_ollama
curl -sf http://127.0.0.1:11434/api/version > /dev/null || start_server

# P2-3: Step 0 on this card, Paper 1 scripts unchanged
step pull_g0 pull llama3.2:latest mistral:7b-instruct-v0.3-q4_0
step g0 bash -c "cd $W/paper1_round3/gpu && $PY g0_validate.py --out $W/runs/g0"
step g0b bash -c "cd $W/paper1_round3/gpu && $PY g0b_supplement.py $W/runs/g0"
step drop_g0 drop llama3.2:latest mistral:7b-instruct-v0.3-q4_0

# smoke test: 2 models, 3 items per task, calibration included; then wait for the go flag
step pull_smoke pull ministral-3:3b qwen3:32b
step smoke $PY p2_run.py --out $W/runs/smoke --models ministral-3:3b,qwen3:32b --n_per_task 3
step smoke_grade $PY grade_all.py --runs $W/runs/smoke
step drop_smoke drop ministral-3:3b qwen3:32b
log "waiting for p2_go (check smoke outputs)"
until [ -f $S/p2_go ]; do sleep 20; done

# full run, one model at a time: pull -> measure -> delete
for m in $MODELS; do
  n=$(echo $m | tr ':/.' '___')
  step pull_$n pull $m
  step run_$n $PY p2_run.py --out $W/runs/p2 --models $m
  step drop_$n drop $m
done
step p2_grade $PY grade_all.py --runs $W/runs/p2
log "PIPELINE COMPLETE"
