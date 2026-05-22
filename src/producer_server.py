"""Servidor Produtor: recebe dos 3 nós produtores, mantém buffer FIFO único e
encaminha ao Servidor Consumidor com confirmação (ACK)."""

from __future__ import annotations

import argparse
import queue
import socket
import threading
import time
import uuid

from src import config
from src.log_setup import get_logger
from src.protocol import ConnectionClosed, make_rfile, recv_msg, send_msg

log = get_logger("PROD-SRV", color="cyan")

buffer: "queue.Queue[dict]" = queue.Queue()


def handler_producer(conn: socket.socket, addr) -> None:
    rfile = make_rfile(conn)
    log.info(f":electric_plug: nó produtor conectou {addr}")
    try:
        while True:
            msg = recv_msg(rfile)
            if msg.get("type") != "produce":
                log.warning(f"msg inesperada de {addr}: {msg}")
                continue
            deliver = {
                "type": "deliver",
                "msg_id": uuid.uuid4().hex,
                "product": msg["product"],
                "origin": msg,
            }
            buffer.put(deliver)
            log.info(
                f"recebeu {msg['product']}#{msg['seq']} de PROD#{msg['producer_id']}"
                f" → buffer={buffer.qsize()}"
            )
    except (ConnectionClosed, OSError) as exc:
        log.warning(f"nó produtor {addr} desconectou: {exc}")
    finally:
        try:
            conn.close()
        except OSError:
            pass


def accept_loop(listen_port: int) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", listen_port))
    srv.listen()
    log.info(f":ear: escutando produtores em 0.0.0.0:{listen_port}")
    while True:
        conn, addr = srv.accept()
        threading.Thread(
            target=handler_producer, args=(conn, addr), daemon=True
        ).start()


def connect_consumer_server(host: str, port: int) -> tuple[socket.socket, object]:
    delay = config.RECONNECT_BACKOFF_INITIAL
    while True:
        try:
            sock = socket.create_connection((host, port))
            sock.settimeout(config.ACK_TIMEOUT)
            log.info(f"conectado ao servidor consumidor em {host}:{port}")
            return sock, make_rfile(sock)
        except OSError as exc:
            log.warning(f"falha conectando consumer-server ({exc}); retry em {delay:.1f}s")
            time.sleep(delay)
            delay = min(delay * 2, config.RECONNECT_BACKOFF_MAX)


def forwarder(consumer_host: str, consumer_port: int) -> None:
    sock, rfile = connect_consumer_server(consumer_host, consumer_port)
    in_flight: dict | None = None

    while True:
        item = in_flight if in_flight is not None else buffer.get()
        in_flight = item
        try:
            send_msg(sock, item)
            ack = recv_msg(rfile)
            if ack.get("type") == "ack" and ack.get("msg_id") == item["msg_id"]:
                log.info(
                    f":white_check_mark: ACK {item['product']} "
                    f"(msg_id={item['msg_id'][:8]}…) → buffer={buffer.qsize()}"
                )
                in_flight = None
            else:
                log.error(f"ack inesperado: {ack}")
                # mantém in_flight; tentará reenviar após reconectar
                raise ConnectionClosed("ack inválido")
        except (OSError, ConnectionClosed, socket.timeout) as exc:
            log.warning(
                f":warning: falha entregando {item['product']} ({exc});"
                f" item permanece na frente do buffer"
            )
            try:
                sock.close()
            except OSError:
                pass
            sock, rfile = connect_consumer_server(consumer_host, consumer_port)


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor produtor")
    parser.add_argument("--listen-port", type=int, default=config.PRODUCER_SERVER_PORT)
    parser.add_argument("--consumer-host", default=config.CONSUMER_SERVER_HOST)
    parser.add_argument(
        "--consumer-port", type=int, default=config.CONSUMER_SERVER_INBOUND_PORT
    )
    args = parser.parse_args()

    threading.Thread(
        target=forwarder, args=(args.consumer_host, args.consumer_port), daemon=True
    ).start()
    try:
        accept_loop(args.listen_port)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
