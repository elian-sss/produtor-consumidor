"""Nó Consumidor: pede produtos aleatórios (A/B/C) ao Servidor Consumidor e
aguarda passivamente a entrega antes do próximo ciclo."""

from __future__ import annotations

import argparse
import random
import socket
import time

from src import config
from src.log_setup import get_logger
from src.protocol import ConnectionClosed, make_rfile, recv_msg, send_msg


def connect_with_backoff(host: str, port: int, log) -> tuple[socket.socket, object]:
    delay = config.RECONNECT_BACKOFF_INITIAL
    while True:
        try:
            sock = socket.create_connection((host, port))
            log.info(f"conectado ao servidor consumidor em {host}:{port}")
            return sock, make_rfile(sock)
        except OSError as exc:
            log.warning(f"falha ao conectar ({exc}); retry em {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 2, config.RECONNECT_BACKOFF_MAX)


def run(consumer_id: int, host: str, port: int) -> None:
    role = f"CONS#{consumer_id}"
    log = get_logger(role, color="yellow")

    sock, rfile = connect_with_backoff(host, port, log)
    while True:
        time.sleep(random.uniform(*config.REQUEST_INTERVAL))
        product = random.choice(config.PRODUCT_TYPES)
        req = {"type": "request", "product": product, "consumer_id": consumer_id}
        try:
            send_msg(sock, req)
            log.info(f":shopping_cart: pediu [bold]{product}[/bold], aguardando…")
            resp = recv_msg(rfile)
            if resp.get("type") == "fulfill":
                log.info(f":gift: recebeu [bold]{resp['product']}[/bold]")
            else:
                log.warning(f"resposta inesperada: {resp}")
        except (OSError, ConnectionClosed) as exc:
            log.warning(f"conexão caiu ({exc}); reconectando")
            try:
                sock.close()
            except OSError:
                pass
            sock, rfile = connect_with_backoff(host, port, log)


def main() -> None:
    parser = argparse.ArgumentParser(description="Nó consumidor TCP")
    parser.add_argument("--id", type=int, required=True)
    parser.add_argument("--host", default=config.CONSUMER_SERVER_HOST)
    parser.add_argument(
        "--port", type=int, default=config.CONSUMER_SERVER_CLIENT_PORT
    )
    args = parser.parse_args()
    try:
        run(args.id, args.host, args.port)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
