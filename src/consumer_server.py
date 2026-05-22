"""Servidor Consumidor: recebe do servidor produtor com ACK, separa em filas
por produto (A/B/C) e atende pedidos dos nós consumidores com bloqueio seguro."""

from __future__ import annotations

import argparse
import queue
import socket
import threading

from src import config
from src.log_setup import get_logger
from src.protocol import ConnectionClosed, make_rfile, recv_msg, send_msg

log = get_logger("CONS-SRV", color="magenta")

stocks: dict[str, "queue.Queue[dict]"] = {
    p: queue.Queue() for p in config.PRODUCT_TYPES
}


def handler_inbound(conn: socket.socket, addr) -> None:
    rfile = make_rfile(conn)
    log.info(f":electric_plug: servidor produtor conectou {addr}")
    try:
        while True:
            msg = recv_msg(rfile)
            if msg.get("type") != "deliver":
                log.warning(f"msg inesperada de {addr}: {msg}")
                continue
            product = msg["product"]
            stocks[product].put(msg)
            log.info(
                f":inbox_tray: estoque +{product} (id={msg['msg_id'][:8]}…)"
                f" → stock[{product}]={stocks[product].qsize()}"
            )
            send_msg(conn, {"type": "ack", "msg_id": msg["msg_id"]})
    except (ConnectionClosed, OSError) as exc:
        log.warning(f"servidor produtor {addr} desconectou: {exc}")
    finally:
        try:
            conn.close()
        except OSError:
            pass


def handler_consumer(conn: socket.socket, addr) -> None:
    rfile = make_rfile(conn)
    log.info(f":electric_plug: nó consumidor conectou {addr}")
    try:
        while True:
            msg = recv_msg(rfile)
            if msg.get("type") != "request":
                log.warning(f"msg inesperada de {addr}: {msg}")
                continue
            product = msg["product"]
            consumer_id = msg.get("consumer_id")
            log.info(
                f":mag: CONS#{consumer_id} pediu {product}"
                f" (stock[{product}]={stocks[product].qsize()})"
            )
            item = stocks[product].get()  # bloqueia se estoque vazio
            send_msg(conn, {"type": "fulfill", "product": product, "origin": item})
            log.info(f":outbox_tray: entregou {product} → CONS#{consumer_id}")
    except (ConnectionClosed, OSError) as exc:
        log.warning(f"nó consumidor {addr} desconectou: {exc}")
    finally:
        try:
            conn.close()
        except OSError:
            pass


def serve(port: int, handler, name: str) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen()
    log.info(f":ear: ({name}) escutando em 0.0.0.0:{port}")
    while True:
        conn, addr = srv.accept()
        threading.Thread(target=handler, args=(conn, addr), daemon=True).start()


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor consumidor")
    parser.add_argument(
        "--inbound-port", type=int, default=config.CONSUMER_SERVER_INBOUND_PORT
    )
    parser.add_argument(
        "--client-port", type=int, default=config.CONSUMER_SERVER_CLIENT_PORT
    )
    args = parser.parse_args()

    threading.Thread(
        target=serve,
        args=(args.inbound_port, handler_inbound, "inbound"),
        daemon=True,
    ).start()
    try:
        serve(args.client_port, handler_consumer, "clientes")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
