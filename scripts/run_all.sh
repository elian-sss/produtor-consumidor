#!/usr/bin/env bash
# Sobe as 8 instâncias em terminais separados (gnome-terminal ou xterm).
# Uso: ./scripts/run_all.sh

set -euo pipefail
cd "$(dirname "$0")/.."

if command -v gnome-terminal >/dev/null 2>&1; then
    TERM_CMD=(gnome-terminal --tab --title)
    USE_GNOME=1
elif command -v xterm >/dev/null 2>&1; then
    TERM_CMD=(xterm -T)
    USE_GNOME=0
else
    echo "Nenhum terminal compativel (gnome-terminal/xterm) encontrado." >&2
    exit 1
fi

start_node() {
    local title="$1"; shift
    if [[ "$USE_GNOME" == 1 ]]; then
        gnome-terminal --tab --title="$title" -- bash -c "python -m $* ; exec bash"
    else
        xterm -T "$title" -e bash -c "python -m $* ; exec bash" &
    fi
}

echo "== Subindo Servidor Consumidor =="
start_node "CONS-SRV" src.consumer_server
sleep 1

echo "== Subindo Servidor Produtor =="
start_node "PROD-SRV" src.producer_server
sleep 1

echo "== Subindo 3 Nos Consumidores =="
start_node "CONS#1" src.consumer_node --id 1
start_node "CONS#2" src.consumer_node --id 2
start_node "CONS#3" src.consumer_node --id 3
sleep 0.5

echo "== Subindo 3 Nos Produtores =="
start_node "PROD-A#1" src.producer_node --product A --id 1
start_node "PROD-B#2" src.producer_node --product B --id 2
start_node "PROD-C#3" src.producer_node --product C --id 3

echo "== Sistema iniciado. 8 abas/janelas devem estar abertas. =="
