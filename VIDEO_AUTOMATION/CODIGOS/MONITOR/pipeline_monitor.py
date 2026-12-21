from __future__ import annotations

import json
import msvcrt
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path


AUTOMATION_ROOT = Path(__file__).resolve().parents[2]
ADMIN_ROOT = AUTOMATION_ROOT.parent

STATE_FILE = AUTOMATION_ROOT / "automation_state.json"
CONTROL_FILE = ADMIN_ROOT / "DADOS" / "CONTROL" / "pipeline-control.json"

PIPELINE_DIR = AUTOMATION_ROOT / "VIDEO_PIPELINE"
VIDEO_PRONTO_DIR = PIPELINE_DIR / "VIDEO_PRONTO"
PUBLICACAO_DIR = PIPELINE_DIR / "PUBLICACAO"
PUBLICADO_DIR = PIPELINE_DIR / "PUBLICADO"
ERRO_DIR = PIPELINE_DIR / "ERRO"

API_BASE = "http://127.0.0.1:8081/api/v1/automation/tasks/"
MPT_HOST = "127.0.0.1"
MPT_PORT = 8080
WATCHER_PORT = 8081

MOTO_HOST = "<MOTO_TAILSCALE_IP>"
MOTO_USER = "<MOTO_USER>"
MOTO_PORT = <SSH_PORT>
SSH_KEY = str(Path.home() / ".ssh" / "moto_g7_auto")

INTERVAL = 2


def carregar_json(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def porta_aberta(host: str, port: int) -> bool:
    try:
        with urllib.request.urlopen(
            f"http://{host}:{port}",
            timeout=1,
        ):
            return True
    except Exception:
        pass

    try:
        import socket

        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def scheduler_online(control: dict) -> bool:
    scheduler_pid = control.get("scheduler_pid")

    if not scheduler_pid:
        return False

    try:
        resultado = subprocess.run(
            [
                "ssh",
                "-i",
                SSH_KEY,
                "-o",
                "IdentitiesOnly=yes",
                "-o",
                "BatchMode=yes",
                "-p",
                str(MOTO_PORT),
                f"{MOTO_USER}@{MOTO_HOST}",
                f"kill -0 {scheduler_pid}",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=False,
        )
        return resultado.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def contar_mp4(path: Path) -> int:
    try:
        return sum(
            1
            for arquivo in path.iterdir()
            if arquivo.is_file()
            and arquivo.suffix.lower() == ".mp4"
        )
    except OSError:
        return 0


def obter_estados() -> dict:
    return carregar_json(STATE_FILE)


def formatar_status(ok: bool, online="ONLINE", offline="OFFLINE") -> str:
    return online if ok else offline


def truncar(texto: str, largura: int) -> str:
    texto = str(texto)
    if len(texto) > largura:
        return texto[: largura - 3] + "..."
    return texto


def renderizar_tabela(estados: dict) -> list[str]:
    linhas = [
        "TAREFAS",
        "",
        "+------------------------------------------------------------------------------------------------+",
        "¦ Tarefa     ¦ Tema                     ¦ Criando    ¦ Movido Publicacao  ¦ Publicado ¦ Deletado ¦",
        "¦------------+--------------------------+------------+--------------------+-----------+----------¦",
    ]

    if not estados:
        linhas.append(
            "¦ Nenhuma tarefa registrada                                                                     ¦"
        )
    else:
        for task_id, estado in estados.items():
            deletado = "OK" if estado.get("deleted") else "—"
            publicado = "OK" if estado.get("published") else "—"
            movido = "OK" if estado.get("moved_to_publication") else "—"

            progresso = estado.get("progress", "—")
            criando = (
                f"{progresso}%"
                if isinstance(progresso, (int, float))
                else str(progresso)
            )

            tema = truncar(estado.get("theme", "—"), 24)
            task_curta = str(task_id)[:10]

            linhas.append(
                f"¦ {task_curta:<10} ¦ "
                f"{tema:<24} ¦ "
                f"{criando:<10} ¦ "
                f"{movido:<18} ¦ "
                f"{publicado:<9} ¦ "
                f"{deletado:<8} ¦"
            )

    linhas.append(
        "+------------------------------------------------------------------------------------------------+"
    )

    return linhas


def renderizar() -> None:
    control = carregar_json(CONTROL_FILE)
    estados = obter_estados()

    pipeline_on = control.get("pipeline") == "ON"
    mpt_online = porta_aberta(MPT_HOST, MPT_PORT)
    watcher_online = porta_aberta("127.0.0.1", WATCHER_PORT)
    scheduler_status = scheduler_online(control)

    filas = {
        "VIDEO_PRONTO": contar_mp4(VIDEO_PRONTO_DIR),
        "PUBLICACAO": contar_mp4(PUBLICACAO_DIR),
        "PUBLICADO": contar_mp4(PUBLICADO_DIR),
        "ERRO": contar_mp4(ERRO_DIR),
    }

    os.system("cls")

    print("+--------------------------------------------------------------+")
    print("¦              VIDEO AUTOMATION - MONITOR                     ¦")
    print("+--------------------------------------------------------------+")
    print()

    print("SISTEMA")
    print("--------------------------------------------------------------")
    print(f"Pipeline       : {formatar_status(pipeline_on, 'ON', 'OFF')}")
    print(f"MoneyPrinter   : {formatar_status(mpt_online)}")
    print(f"Watcher        : {formatar_status(watcher_online)}")
    print(f"Scheduler      : {formatar_status(scheduler_status)}")
    print()

    print("FILAS")
    print("--------------------------------------------------------------")
    print(f"VIDEO_PRONTO   : {filas['VIDEO_PRONTO']}")
    print(f"PUBLICACAO     : {filas['PUBLICACAO']}")
    print(f"PUBLICADO      : {filas['PUBLICADO']}")
    print(f"ERRO           : {filas['ERRO']}")
    print()

    print("\n".join(renderizar_tabela(estados)))
    print()
    print("Atualização automática: 2s")
    print("Pressione qualquer tecla para sair.")


def main() -> None:
    while True:
        renderizar()

        inicio = time.time()

        while time.time() - inicio < INTERVAL:
            if msvcrt.kbhit():
                msvcrt.getwch()
                return

            time.sleep(0.1)


if __name__ == "__main__":
    main()
