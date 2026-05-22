"""Nó Produtor: gera produtos de um único tipo em intervalos aleatórios."""

from __future__ import annotations

import argparse
import random
import socket
import time

from src import config
from src.log_setup import get_logger
from src.protocol import ConnectionClosed, send_msg


def connect_with_backoff(host: str, port: int, log) -> socket.socket:
    delay = config.RECONNECT_BACKOFF_INITIAL
    while True:
        try:
            sock = socket.create_connection((host, port))
            log.info(f"conectado ao servidor produtor em {host}:{port}")
            return sock
        except OSError as exc:
            log.warning(f"falha ao conectar ({exc}); retry em {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 2, config.RECONNECT_BACKOFF_MAX)


def run(product: str, producer_id: int, host: str, port: int) -> None:
    role = f"PROD-{product}#{producer_id}"
    log = get_logger(role, color="green")

    seq = 0
    sock = connect_with_backoff(host, port, log)
    while True:
        time.sleep(random.uniform(*config.PRODUCE_INTERVAL))
        seq += 1
        msg = {
            "type": "produce",
            "product": product,
            "producer_id": producer_id,
            "seq": seq,
            "ts": time.time(),
        }
        try:
            send_msg(sock, msg)
            log.info(f":package: produziu [bold]{product}#{seq}[/bold]")
        except (OSError, ConnectionClosed) as exc:
            log.warning(f"conexão caiu ({exc}); reconectando")
            try:
                sock.close()
            except OSError:
                pass
            sock = connect_with_backoff(host, port, log)
            # reenvia o item após reconectar
            try:
                send_msg(sock, msg)
                log.info(f":package: produziu (reenvio) [bold]{product}#{seq}[/bold]")
            except OSError as exc2:
                log.error(f"falha no reenvio: {exc2}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Nó produtor TCP")
    parser.add_argument("--product", required=True, choices=config.PRODUCT_TYPES)
    parser.add_argument("--id", type=int, required=True)
    parser.add_argument("--host", default=config.PRODUCER_SERVER_HOST)
    parser.add_argument("--port", type=int, default=config.PRODUCER_SERVER_PORT)
    args = parser.parse_args()
    try:
        run(args.product, args.id, args.host, args.port)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
