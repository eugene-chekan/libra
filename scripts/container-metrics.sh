#!/usr/bin/env bash
# Measures the image and the container, as reported in docs/containers.md:
# the build time with no cache, the image size, the cold start time, and the
# memory of an idle server.
#
#   scripts/container-metrics.sh             # the image of backend/Dockerfile
#   scripts/container-metrics.sh --baseline  # also the plain "before" image
#
# It clears Docker's build cache first, so every other build on this machine
# is slower once afterwards. Extra `docker build` arguments, such as a proxy,
# go in DOCKER_BUILD_ARGS. Needs Docker and curl.
set -euo pipefail

cd "$(dirname "$0")/.."
PORT=${PORT:-8800}
read -r -a EXTRA <<< "${DOCKER_BUILD_ARGS:-}"

build() { # build <dockerfile> <tag>: prints the seconds
    local start end
    start=$(date +%s.%N)
    docker build --quiet "${EXTRA[@]}" -f "$1" -t "$2" . > /dev/null
    end=$(date +%s.%N)
    awk -v s="$start" -v e="$end" 'BEGIN { printf "%.1f", e - s }'
}

size() { docker image inspect "$1" --format '{{.Size}}' | awk '{ printf "%.0f MB", $1 / 1e6 }'; }

cold_start() { # cold_start <tag> <volume>: seconds from `docker run` to the first 200 of /health
    local start
    docker rm -f libra-metrics > /dev/null 2>&1 || true
    start=$(date +%s.%N)
    docker run -d --name libra-metrics -p "$PORT:8000" -v "$2:/app/data" "$1" > /dev/null
    until curl -sf -o /dev/null "http://localhost:$PORT/health"; do sleep 0.05; done
    awk -v s="$start" -v e="$(date +%s.%N)" 'BEGIN { printf "%.2f", e - s }'
}

measure() { # measure <dockerfile> <tag>
    local tag=$2 volume=libra-metrics-data
    echo "== $tag ($1)"
    docker builder prune -af > /dev/null
    echo "build, no cache: $(build "$1" "$tag") s"
    echo "image size:      $(size "$tag")"
    docker volume rm -f "$volume" > /dev/null
    echo "cold start, new volume:      $(cold_start "$tag" "$volume") s"
    echo "cold start, existing volume: $(cold_start "$tag" "$volume") s"
    sleep 20
    echo "idle memory:     $(docker stats --no-stream --format '{{.MemUsage}}' libra-metrics | cut -d/ -f1)"
    docker rm -f libra-metrics > /dev/null
    docker volume rm -f "$volume" > /dev/null
}

if [ "${1:-}" = "--baseline" ]; then
    measure docs/containers/baseline.Dockerfile libra:baseline
fi
measure backend/Dockerfile libra:metrics
