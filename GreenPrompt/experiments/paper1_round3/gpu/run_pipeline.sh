#!/bin/bash
# One-shot pipeline for a fresh vast.ai A100 instance. Each step writes a DONE marker in /root/work/status/.
# Order matters: nothing else may use the GPU while a measurement step (g0, e1, e2, e4) runs.
# All energy experiments run on this one card (Step 0 -> E1 -> E2 -> E4); cards are never mixed.
set -u
W=/root/work
PY=/venv/main/bin/python
S=$W/status
mkdir -p $S $W/data $W/e3/models $W/paper1_round3/runs
log() { echo "$(date -u +%H:%M:%S) $*" >> $S/pipeline.log; }

step() {  # step NAME command...
  local name=$1; shift
  if [ -f $S/$name.done ]; then log "skip $name"; return 0; fi
  log "start $name"
  if "$@" > $S/$name.log 2>&1; then touch $S/$name.done; log "done $name"; else log "FAILED $name"; exit 1; fi
}

setup_ollama() {
  # resumable download with retries (some hosts stall mid-download), then the same layout install.sh uses
  command -v zstd > /dev/null || (apt-get update -qq && apt-get install -y -qq zstd)
  until curl -fL --retry 30 --retry-delay 5 --speed-limit 100000 --speed-time 30 -C - \
      -o $W/ollama.tar.zst "https://ollama.com/download/ollama-linux-amd64.tar.zst?version=0.40.22"; do sleep 5; done
  rm -rf /usr/local/bin/ollama /usr/local/lib/ollama   # a half-finished install.sh leaves a CPU-only copy here
  tar -C /usr --use-compress-program=unzstd -xf $W/ollama.tar.zst
  /usr/bin/ollama --version
  pkill -f "ollama serve" || true
  OLLAMA_KEEP_ALIVE=30m setsid nohup /usr/bin/ollama serve > $W/ollama_serve.log 2>&1 < /dev/null &
  sleep 8
  grep -q 'inference compute.*library=CUDA' $W/ollama_serve.log   # refuse to continue on a CPU-only server
  until ollama pull llama3.2:latest; do sleep 5; done
  until ollama pull mistral:7b-instruct-v0.3-q4_0; do sleep 5; done
  ollama show --modelfile llama3.2:latest | grep -q dde5aa3fc5ffc17176b5e8bdc82f587b24b2678c6c66101bf7da77af9f7ccdff
  ollama show --modelfile mistral:7b-instruct-v0.3-q4_0 | grep -q ff82381e2bea77d91c1b824c7afb83f6fb73e9f7de9dda631bcdbca564aa5435
}

setup_python() {
  uv pip install --python $PY nvidia-ml-py pandas scipy requests codecarbon==3.2.8 llmlingua datasets \
    sentence-transformers rouge_score sacrebleu accelerate scikit-learn
}

download() {
  $PY - <<'EOF2'
from datasets import load_dataset
for s in ["train", "validation"]:
    load_dataset("rajpurkar/squad", split=s).to_json(f"/root/work/data/squad_{s}.jsonl")
for s in ["train", "test"]:
    load_dataset("openai/gsm8k", "main", split=s).to_json(f"/root/work/data/gsm8k_{s}.jsonl")
from huggingface_hub import snapshot_download
ign = ["*.h5", "*.msgpack", "onnx/*", "openvino/*", "*.ot", "tf_*", "flax_*", "rust_*", "*.onnx", "coreml/*"]
snapshot_download("microsoft/llmlingua-2-xlm-roberta-large-meetingbank", ignore_patterns=ign)
snapshot_download("unsloth/Llama-3.2-3B-Instruct", allow_patterns=["tokenizer*", "*.json"])
EOF2
}

cd $W/paper1_round3/gpu
# downloads in parallel (network-bound), then wait for all three
( step setup_python setup_python && step download download ) &
step setup_ollama setup_ollama &
wait
for n in setup_python download setup_ollama; do [ -f $S/$n.done ] || { log "setup incomplete: $n"; exit 1; }; done
step g0 $PY g0_validate.py --out ../runs/g0
step g0b $PY g0b_supplement.py ../runs/g0
step e1 $PY e1_calibrate.py --out ../runs/e1
step e2 $PY e2_proxy.py --out ../runs/e2
step e4_smoke bash -c "$PY e4_prepare.py --out ../runs/e4_smoke --n 3 --ft v2 && $PY e4_run.py --out ../runs/e4_smoke"
log "waiting for e4_go (smoke test check)"
until [ -f $S/e4_go ]; do sleep 20; done
step e4_prepare $PY e4_prepare.py --out ../runs/e4 --n 100 --ft v2
step e4_run $PY e4_run.py --out ../runs/e4
log "PIPELINE COMPLETE"
