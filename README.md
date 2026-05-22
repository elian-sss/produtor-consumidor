# Trabalho Prova — Sistemas Distribuídos

Pipeline distribuído em Python (TCP/IP) com 8 instâncias independentes:
3 produtores → 1 servidor produtor (buffer FIFO + ACK) → 1 servidor consumidor
(filas A/B/C com bloqueio seguro) → 3 consumidores.

## Topologia

```
[PROD-A#1]──┐
[PROD-B#2]──┼──►[Servidor Produtor]──ACK──►[Servidor Consumidor]──►[CONS#1]
[PROD-C#3]──┘    (buffer FIFO único)        (filas A, B, C)         [CONS#2]
                                                                    [CONS#3]
```

## Requisitos

- Python 3.10+
- `pip install -r requirements.txt`

## Portas default

| Porta | Componente                                       |
|-------|--------------------------------------------------|
| 5001  | Servidor Produtor — escuta dos nós produtores    |
| 6001  | Servidor Consumidor — entrada do servidor produtor |
| 6002  | Servidor Consumidor — atendimento dos consumidores |

Configuráveis em `src/config.py`.

## Como rodar

### Windows (PowerShell)
```powershell
.\scripts\run_all.ps1
```

### Linux/Mac
```bash
./scripts/run_all.sh
```

O script abre 8 janelas, uma por componente. Para parar tudo, feche as janelas
(ou `Ctrl+C` em cada uma).

### Manual (uma janela por processo)
```bash
python -m src.consumer_server
python -m src.producer_server
python -m src.consumer_node --id 1
python -m src.consumer_node --id 2
python -m src.consumer_node --id 3
python -m src.producer_node --product A --id 1
python -m src.producer_node --product B --id 2
python -m src.producer_node --product C --id 3
```

## Desafios e estratégias

| Desafio                                              | Estratégia adotada                                                                                              |
|------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------|
| Garantia de entrega entre os domínios                | Item só sai do buffer do servidor produtor após receber `ACK` correspondente; em qualquer falha, é reenviado.   |
| Bloqueio seguro quando estoque vazio                 | `queue.Queue.get()` bloqueia naturalmente a thread do consumidor até o item chegar — sem polling/busy-wait.     |
| Concorrência de múltiplas conexões nos servidores    | Uma thread por conexão (`threading.Thread`), buffers/estoques thread-safe com `queue.Queue`.                    |
| Fragmentação TCP                                     | Framing NDJSON (uma mensagem JSON por linha) com `socket.makefile('rb').readline()`.                            |
| Quedas de rede                                       | Reconexão com backoff exponencial nos clientes e no encaminhador do servidor produtor.                          |
| Identificação de mensagens em trânsito               | UUID por mensagem (`msg_id`) no `deliver` → casado pelo `ack`.                                                  |

## Protocolo (NDJSON)

```jsonc
// Produtor → Servidor Produtor
{"type":"produce","product":"A","producer_id":1,"seq":42,"ts":1716400000.12}

// Servidor Produtor → Servidor Consumidor
{"type":"deliver","msg_id":"<uuid>","product":"A","origin":{...}}

// Servidor Consumidor → Servidor Produtor
{"type":"ack","msg_id":"<uuid>"}

// Consumidor → Servidor Consumidor
{"type":"request","product":"B","consumer_id":2}

// Servidor Consumidor → Consumidor
{"type":"fulfill","product":"B","origin":{...}}
```

## Testes de demonstração

1. **Pipeline normal**: rodar `run_all` e observar os logs nas 8 janelas.
2. **Garantia de entrega**: derrubar (`Ctrl+C`) o servidor consumidor por ~5s;
   o buffer do servidor produtor cresce; ao religar, os pendentes são entregues.
3. **Bloqueio seguro**: parar os 3 produtores; consumidores ficam aguardando
   passivamente; ao religar produtores, os pedidos pendentes são atendidos.

## Estrutura do código

```
src/
  config.py           # hosts e portas default
  protocol.py         # framing NDJSON (send_msg/recv_msg)
  log_setup.py        # logger colorido (rich)
  producer_node.py    # 3 instâncias (--product A|B|C --id N)
  producer_server.py  # 1 instância (buffer FIFO + ACK)
  consumer_server.py  # 1 instância (filas A/B/C + bloqueio)
  consumer_node.py    # 3 instâncias (--id N)
scripts/
  run_all.ps1
  run_all.sh
```
