import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
from urllib.request import Request, urlopen
from pathlib import Path


ROOT_DIR = str(Path(__file__).resolve().parents[2])

PIPELINE_DIR = os.path.join(
    ROOT_DIR,
    "VIDEO_PIPELINE",
)

VIDEO_PRONTO_DIR = os.path.join(
    PIPELINE_DIR,
    "VIDEO_PRONTO",
)

PUBLICACAO_DIR = os.path.join(
    PIPELINE_DIR,
    "PUBLICACAO",
)

PUBLICADO_DIR = os.path.join(
    PIPELINE_DIR,
    "PUBLICADO",
)

ERRO_DIR = os.path.join(
    PIPELINE_DIR,
    "ERRO",
)

TASKS_DIR = (
    r"C:\Projetos\MoneyPrinterTurbo-main"
    r"\storage\tasks"
)

TIKTOK_PUBLISHER = os.path.join(
    ROOT_DIR,
    "CODIGOS",
    "TIKTOK",
    "tiktok_publish.py",
)

PUBLISH_LOG_DIR = os.path.join(
    ROOT_DIR,
    "DADOS",
    "PUBLICACAO",
)

STATE_FILE = os.path.join(
    ROOT_DIR,
    "automation_state.json",
)

RESEARCH_STATE_FILE = os.path.join(
    ROOT_DIR,
    "research_state.json",
)


INTERVAL = 2
STABLE_CHECKS = 3
STABLE_INTERVAL = 2
STATUS_PORT = 8081

PUBLISHING_TASKS = set()
PUBLISHING_LOCK = threading.Lock()


def carregar_estado_pesquisa():
    if not os.path.isfile(RESEARCH_STATE_FILE):
        return {
            "status": "IDLE",
            "theme": None,
            "updated_at": None,
        }

    try:
        with open(
            RESEARCH_STATE_FILE,
            "r",
            encoding="utf-8",
        ) as arquivo:
            dados = json.load(arquivo)

        if isinstance(dados, dict):
            return dados

    except (
        OSError,
        json.JSONDecodeError,
    ):
        pass

    return {
        "status": "IDLE",
        "theme": None,
        "updated_at": None,
    }


def salvar_estado_pesquisa(dados):
    os.makedirs(
        ROOT_DIR,
        exist_ok=True,
    )

    temp_file = RESEARCH_STATE_FILE + ".tmp"

    with open(
        temp_file,
        "w",
        encoding="utf-8",
    ) as arquivo:
        json.dump(
            dados,
            arquivo,
            indent=2,
            ensure_ascii=False,
        )

    os.replace(
        temp_file,
        RESEARCH_STATE_FILE,
    )


def atualizar_estado_pesquisa(
    status,
    theme=None,
    message=None,
):
    dados = {
        "status": status,
        "theme": theme,
        "message": message,
        "updated_at": time.time(),
    }

    salvar_estado_pesquisa(dados)

    return dados



def carregar_estado():
    if not os.path.isfile(STATE_FILE):
        return {}

    try:
        with open(
            STATE_FILE,
            "r",
            encoding="utf-8",
        ) as arquivo:
            dados = json.load(arquivo)

        return dados if isinstance(dados, dict) else {}

    except (
        OSError,
        json.JSONDecodeError,
    ):
        return {}


def salvar_estado(estados):
    os.makedirs(
        ROOT_DIR,
        exist_ok=True,
    )

    temp_file = STATE_FILE + ".tmp"

    with open(
        temp_file,
        "w",
        encoding="utf-8",
    ) as arquivo:
        json.dump(
            estados,
            arquivo,
            indent=2,
            ensure_ascii=False,
        )

    os.replace(
        temp_file,
        STATE_FILE,
    )


def atualizar_estado(task_id, **dados):
    estados = carregar_estado()

    atual = estados.get(
        task_id,
        {},
    )

    atual.update(dados)

    estados[task_id] = atual

    salvar_estado(estados)

    return atual


def garantir_pastas():
    for caminho in (
        PIPELINE_DIR,
        VIDEO_PRONTO_DIR,
        PUBLICACAO_DIR,
        PUBLICADO_DIR,
        ERRO_DIR,
        PUBLISH_LOG_DIR,
    ):
        os.makedirs(
            caminho,
            exist_ok=True,
        )


def caminho_video_origem(task_id):
    return os.path.join(
        TASKS_DIR,
        task_id,
        "final-1.mp4",
    )


def arquivo_estavel(
    caminho,
    checks=STABLE_CHECKS,
    intervalo=STABLE_INTERVAL,
):
    if not os.path.isfile(caminho):
        return False

    tamanho_anterior = None
    estaveis = 0

    for _ in range(checks * 2):
        try:
            tamanho = os.path.getsize(caminho)
        except OSError:
            return False

        if tamanho <= 0:
            estaveis = 0
            tamanho_anterior = tamanho
            time.sleep(intervalo)
            continue

        if tamanho_anterior == tamanho:
            estaveis += 1
        else:
            estaveis = 1

        tamanho_anterior = tamanho

        if estaveis >= checks:
            return True

        time.sleep(intervalo)

    return False


def copiar_validado(origem, destino):
    if not arquivo_estavel(origem):
        raise RuntimeError(
            "video_nao_estavel_ou_invalido"
        )

    os.makedirs(
        os.path.dirname(destino),
        exist_ok=True,
    )

    temp = destino + ".part"

    if os.path.exists(temp):
        try:
            os.remove(temp)
        except OSError:
            pass

    import shutil

    shutil.copy2(
        origem,
        temp,
    )

    tamanho_origem = os.path.getsize(
        origem
    )

    tamanho_temp = os.path.getsize(
        temp
    )

    if (
        tamanho_origem != tamanho_temp
        or tamanho_temp <= 0
    ):
        try:
            os.remove(temp)
        except OSError:
            pass

        raise RuntimeError(
            "falha_na_validacao_da_copia"
        )

    os.replace(
        temp,
        destino,
    )

    return tamanho_temp


def preparar_video(task_id):
    garantir_pastas()

    origem = caminho_video_origem(
        task_id
    )

    if not os.path.isfile(origem):
        raise RuntimeError(
            "video_final_nao_encontrado"
        )

    nome_video = (
        f"{task_id}-final-1.mp4"
    )

    video_pronto = os.path.join(
        VIDEO_PRONTO_DIR,
        nome_video,
    )

    publicacao = os.path.join(
        PUBLICACAO_DIR,
        nome_video,
    )

    estados = carregar_estado()

    atual = estados.get(
        task_id,
        {},
    )

    if atual.get(
        "deletion_status"
    ) == "DELETED":
        raise RuntimeError(
            "task_ja_deletada"
        )

    if os.path.isfile(publicacao):
        tamanho = os.path.getsize(
            publicacao
        )

        estado = atualizar_estado(
            task_id,
            queue_status="PUBLICACAO",
            publication_status="READY_TO_PUBLISH",
            file_name=nome_video,
            file_path=publicacao,
            file_size=tamanho,
            moved_to_publication=True,
            published=False,
            deleted=False,
            updated_at=time.time(),
        )

        return {
            "task_id": task_id,
            "ok": True,
            "result": "already_in_publication",
            "state": estado,
        }

    tamanho = copiar_validado(
        origem,
        video_pronto,
    )

    atualizar_estado(
        task_id,
        queue_status="VIDEO_PRONTO",
        publication_status="VIDEO_PRONTO",
        file_name=nome_video,
        file_path=video_pronto,
        file_size=tamanho,
        moved_to_publication=False,
        published=False,
        deleted=False,
        updated_at=time.time(),
    )

    import shutil

    destino_temp = publicacao + ".part"

    if os.path.exists(destino_temp):
        try:
            os.remove(destino_temp)
        except OSError:
            pass

    shutil.copy2(
        video_pronto,
        destino_temp,
    )

    tamanho_publicacao = os.path.getsize(
        destino_temp
    )

    if (
        tamanho != tamanho_publicacao
        or tamanho_publicacao <= 0
    ):
        try:
            os.remove(destino_temp)
        except OSError:
            pass

        raise RuntimeError(
            "falha_na_transferencia_para_publicacao"
        )

    os.replace(
        destino_temp,
        publicacao,
    )

    os.remove(video_pronto)

    estado = atualizar_estado(
        task_id,
        queue_status="PUBLICACAO",
        publication_status="READY_TO_PUBLISH",
        file_name=nome_video,
        file_path=publicacao,
        file_size=tamanho_publicacao,
        moved_to_publication=True,
        published=False,
        deleted=False,
        updated_at=time.time(),
    )

    print()
    print(
        "=============================================="
    )
    print(
        "VIDEO MOVIDO PARA PUBLICACAO"
    )
    print(
        "=============================================="
    )
    print(
        f"Tarefa : {task_id}"
    )
    print(
        f"Arquivo: {nome_video}"
    )
    print(
        f"Tamanho: "
        f"{tamanho_publicacao / (1024 * 1024):.2f} MB"
    )
    print(
        "Status : PUBLICACAO"
    )
    print(
        "=============================================="
    )

    return {
        "task_id": task_id,
        "ok": True,
        "result": "moved_to_publication",
        "state": estado,
    }


def listar_tasks_moneyprinter():
    try:
        request = Request(
            "http://127.0.0.1:8080/api/v1/tasks",
            headers={
                "Accept": "application/json",
            },
            method="GET",
        )

        with urlopen(
            request,
            timeout=3,
        ) as response:

            dados = json.loads(
                response.read().decode("utf-8")
            )

        tarefas = (
            dados.get("data", {})
            .get("tasks", [])
        )

        return (
            tarefas
            if isinstance(tarefas, list)
            else []
        )

    except Exception:
        return []


def monitorar_tasks_moneyprinter():
    tarefas = listar_tasks_moneyprinter()

    for tarefa in tarefas:

        task_id = tarefa.get("task_id")

        if not task_id:
            continue

        state = tarefa.get("state")

        # MoneyPrinter:
        # state = 1 -> concluído
        # state = -1 -> erro
        if state != 1:
            continue

        origem = caminho_video_origem(
            task_id
        )

        if not os.path.isfile(origem):
            continue

        estados = carregar_estado()

        estado_existente = estados.get(
            task_id,
            {},
        )

        # Já processada pelo nosso Watcher.
        if estado_existente.get(
            "queue_status"
        ) in {
            "VIDEO_PRONTO",
            "PUBLICACAO",
            "PUBLICADO",
            "DELETADO",
            "ERRO",
        }:
            continue

        if estado_existente.get(
            "publication_status"
        ) in {
            "PUBLISHING",
            "PUBLISHED",
            "ERROR",
            "DELETED",
        }:
            continue

        try:

            resultado = preparar_video(
                task_id
            )

            if resultado.get("ok"):
                print()
                print(
                    "=============================================="
                )
                print(
                    "TASK CONCLUÍDA DETECTADA"
                )
                print(
                    "=============================================="
                )
                print(
                    f"Tarefa : {task_id}"
                )
                print(
                    "Estado : VIDEO_PRONTO -> PUBLICACAO"
                )
                print(
                    "=============================================="
                )

        except Exception as exc:

            atualizar_estado(
                task_id,
                queue_status="ERRO",
                publication_status="ERROR",
                error=str(exc),
                updated_at=time.time(),
            )

            print(
                f"[ERRO TASK {task_id}] {exc}"
            )

def listar_videos_publicacao():
    if not os.path.isdir(PUBLICACAO_DIR):
        return []

    return sorted(
        nome
        for nome in os.listdir(
            PUBLICACAO_DIR
        )
        if nome.lower().endswith(".mp4")
        and os.path.isfile(
            os.path.join(
                PUBLICACAO_DIR,
                nome,
            )
        )
    )


def extrair_task_id(nome_arquivo):
    base = os.path.splitext(
        nome_arquivo
    )[0]

    if "-final-1" in base:
        return base.rsplit(
            "-final-1",
            1,
        )[0]

    return base


def iniciar_publicacao(task_id):
    with PUBLISHING_LOCK:
        if task_id in PUBLISHING_TASKS:
            return False

        estados = carregar_estado()

        estado = estados.get(
            task_id,
            {},
        )

        publication_status = estado.get(
            "publication_status"
        )

        if publication_status in {
            "PUBLISHING",
            "PUBLISHED",
            "ERROR",
            "DELETED",
        }:
            return False

        PUBLISHING_TASKS.add(task_id)

    os.makedirs(
        PUBLISH_LOG_DIR,
        exist_ok=True,
    )

    log_file = os.path.join(
        PUBLISH_LOG_DIR,
        f"{task_id}.log",
    )

    try:
        atualizar_estado(
            task_id,
            publication_status="PUBLISHING",
            queue_status="PUBLICACAO",
            publication_started_at=time.time(),
            updated_at=time.time(),
        )

        print()
        print(
            "=============================================="
        )
        print(
            "INICIANDO PUBLICACAO AUTOMATICA"
        )
        print(
            "=============================================="
        )
        print(
            f"Tarefa : {task_id}"
        )
        print(
            "Script : tiktok_publish.py"
        )
        print(
            f"Log    : {log_file}"
        )
        print(
            "=============================================="
        )

        log = open(
            log_file,
            "a",
            encoding="utf-8",
        )

        processo = subprocess.Popen(
            [
                sys.executable,
                TIKTOK_PUBLISHER,
            ],
            stdout=log,
            stderr=log,
            creationflags=(
                subprocess.CREATE_NEW_PROCESS_GROUP
            ),
        )

        atualizar_estado(
            task_id,
            publisher_pid=processo.pid,
            publisher_log=log_file,
            updated_at=time.time(),
        )

        return True

    except Exception as exc:
        atualizar_estado(
            task_id,
            queue_status="ERRO",
            publication_status="ERROR",
            error=str(exc),
            updated_at=time.time(),
        )

        with PUBLISHING_LOCK:
            PUBLISHING_TASKS.discard(task_id)

        return False


def monitorar_publicacao():
    estados = carregar_estado()

    for nome_arquivo in listar_videos_publicacao():
        task_id = extrair_task_id(
            nome_arquivo
        )

        estado_existente = estados.get(
            task_id,
            {},
        )

        publication_status = (
            estado_existente.get(
                "publication_status"
            )
        )

        if publication_status in {
            "PUBLISHING",
            "PUBLISHED",
            "ERROR",
            "DELETED",
        }:
            continue

        with PUBLISHING_LOCK:
            if task_id in PUBLISHING_TASKS:
                continue

        caminho = os.path.join(
            PUBLICACAO_DIR,
            nome_arquivo,
        )

        try:
            tamanho = os.path.getsize(
                caminho
            )
        except OSError:
            continue

        if tamanho <= 0:
            continue

        estado = atualizar_estado(
            task_id,
            publication_status="READY_TO_PUBLISH",
            queue_status="PUBLICACAO",
            file_name=nome_arquivo,
            file_path=caminho,
            file_size=tamanho,
            moved_to_publication=True,
            published=False,
            deleted=False,
            updated_at=time.time(),
        )

        print()
        print(
            "=============================================="
        )
        print(
            "VIDEO DISPONIVEL PARA PUBLICACAO"
        )
        print(
            "=============================================="
        )
        print(
            f"Tarefa : {task_id}"
        )
        print(
            f"Arquivo: {nome_arquivo}"
        )
        print(
            f"Tamanho: "
            f"{tamanho / (1024 * 1024):.2f} MB"
        )
        print(
            f"Status : {estado.get('publication_status')}"
        )
        print(
            "=============================================="
        )

        iniciar_publicacao(
            task_id
        )

        estados = carregar_estado()


def marcar_publicado(
    task_id,
    plataforma="tiktok",
    url=None,
):
    estados = carregar_estado()

    atual = estados.get(
        task_id
    )

    if not atual:
        return (
            False,
            "task_not_found",
        )

    arquivo = atual.get(
        "file_path"
    )

    if (
        not arquivo
        or not os.path.isfile(
            arquivo
        )
    ):
        return (
            False,
            "file_not_found",
        )

    os.makedirs(
        PUBLICADO_DIR,
        exist_ok=True,
    )

    destino = os.path.join(
        PUBLICADO_DIR,
        os.path.basename(
            arquivo
        ),
    )

    os.replace(
        arquivo,
        destino,
    )

    atual.update(
        {
            "publication_status": "PUBLISHED",
            "queue_status": "PUBLICADO",
            "published": True,
            "publication_platform": plataforma,
            "publication_url": url,
            "published_at": time.time(),
            "updated_at": time.time(),
            "file_path": destino,
        }
    )

    salvar_estado(
        estados
    )

    with PUBLISHING_LOCK:
        PUBLISHING_TASKS.discard(
            task_id
        )

    return (
        True,
        "published",
    )


def marcar_erro(
    task_id,
    mensagem,
):
    estados = carregar_estado()

    atual = estados.get(
        task_id
    )

    if not atual:
        return (
            False,
            "task_not_found",
        )

    arquivo = atual.get(
        "file_path"
    )

    if (
        arquivo
        and os.path.isfile(
            arquivo
        )
    ):
        destino = os.path.join(
            ERRO_DIR,
            os.path.basename(
                arquivo
            ),
        )

        os.makedirs(
            ERRO_DIR,
            exist_ok=True,
        )

        os.replace(
            arquivo,
            destino,
        )

        atual["file_path"] = destino

    atual.update(
        {
            "queue_status": "ERRO",
            "publication_status": "ERROR",
            "error": mensagem,
            "updated_at": time.time(),
        }
    )

    salvar_estado(
        estados
    )

    with PUBLISHING_LOCK:
        PUBLISHING_TASKS.discard(
            task_id
        )

    return (
        True,
        "error_recorded",
    )


def deletar_publicado(task_id):
    estados = carregar_estado()

    atual = estados.get(
        task_id
    )

    if not atual:
        return (
            False,
            "task_not_found",
        )

    if (
        atual.get(
            "publication_status"
        )
        != "PUBLISHED"
    ):
        return (
            False,
            "publication_not_confirmed",
        )

    arquivo = atual.get(
        "file_path"
    )

    if (
        arquivo
        and os.path.isfile(
            arquivo
        )
    ):
        os.remove(
            arquivo
        )

    atual.update(
        {
            "deleted": True,
            "deletion_status": "DELETED",
            "queue_status": "DELETADO",
            "file_path": None,
            "deleted_at": time.time(),
            "updated_at": time.time(),
        }
    )

    salvar_estado(
        estados
    )

    with PUBLISHING_LOCK:
        PUBLISHING_TASKS.discard(
            task_id
        )

    return (
        True,
        "deleted",
    )


class StatusHandler(
    BaseHTTPRequestHandler
):

    def _json(
        self,
        status_code,
        payload,
    ):
        corpo = json.dumps(
            payload,
            ensure_ascii=False,
        ).encode("utf-8")

        self.send_response(
            status_code
        )

        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8",
        )

        self.send_header(
            "Content-Length",
            str(len(corpo)),
        )

        self.end_headers()

        self.wfile.write(
            corpo
        )

    def do_GET(self):

        if self.path == "/api/v1/automation/research":
            estado = carregar_estado_pesquisa()

            self._json(
                200,
                {
                    "data": estado,
                },
            )
            return
        prefixo = (
            "/api/v1/automation/tasks/"
        )

        if not self.path.startswith(
            prefixo
        ):
            self._json(
                404,
                {"error": "not_found"},
            )
            return

        task_id = unquote(
            self.path[
                len(prefixo):
            ].strip("/")
        )

        if not task_id:
            self._json(
                400,
                {"error": "task_id_required"},
            )
            return

        estado = (
            carregar_estado()
            .get(task_id)
        )

        if estado is None:
            self._json(
                404,
                {
                    "task_id": task_id,
                    "error": "task_not_found",
                },
            )
            return

        self._json(
            200,
            {
                "task_id": task_id,
                "data": estado,
            },
        )

    def do_POST(self):

        caminho = self.path.split(
            "?",
            1,
        )[0]

        if caminho == "/api/v1/automation/research":

            comprimento = int(
                self.headers.get(
                    "Content-Length",
                    "0",
                )
            )

            corpo = self.rfile.read(
                comprimento
            )

            payload = json.loads(
                corpo.decode("utf-8")
            )

            status = payload.get(
                "status"
            )

            if status not in {
                "RESEARCHING",
                "RESEARCH_COMPLETE",
                "RESEARCH_ERROR",
                "IDLE",
            }:
                self._json(
                    400,
                    {
                        "error": "invalid_research_status",
                    },
                )
                return

            estado = atualizar_estado_pesquisa(
                status=status,
                theme=payload.get("theme"),
                message=payload.get("message"),
            )

            self._json(
                200,
                {
                    "ok": True,
                    "data": estado,
                },
            )
            return
        prefixo = (
            "/api/v1/automation/tasks/"
        )

        caminho = self.path.split(
            "?",
            1,
        )[0]

        if not caminho.startswith(
            prefixo
        ):
            self._json(
                404,
                {"error": "not_found"},
            )
            return

        restante = caminho[
            len(prefixo):
        ].strip("/")

        partes = restante.split(
            "/"
        )

        if len(partes) != 2:
            self._json(
                404,
                {"error": "not_found"},
            )
            return

        task_id = unquote(
            partes[0]
        )

        acao = partes[1]

        try:
            if acao == "prepare-video":
                resultado = preparar_video(
                    task_id
                )

                self._json(
                    200,
                    resultado,
                )
                return

            if acao == "confirm-publication":
                ok, resultado = marcar_publicado(
                    task_id
                )

            elif acao == "confirm-deletion":
                ok, resultado = deletar_publicado(
                    task_id
                )

            elif acao == "error":
                ok, resultado = marcar_erro(
                    task_id,
                    "Erro informado pelo publicador",
                )

            else:
                self._json(
                    404,
                    {"error": "unknown_action"},
                )
                return

            self._json(
                200 if ok else 400,
                {
                    "task_id": task_id,
                    "ok": ok,
                    "result": resultado,
                },
            )

        except Exception as exc:
            self._json(
                500,
                {
                    "task_id": task_id,
                    "ok": False,
                    "error": str(exc),
                },
            )

    def log_message(
        self,
        format,
        *args,
    ):
        return


def iniciar_servidor_status():
    servidor = ThreadingHTTPServer(
        (
            "127.0.0.1",
            STATUS_PORT,
        ),
        StatusHandler,
    )

    print(
        "API de status: "
        f"http://127.0.0.1:{STATUS_PORT}"
    )

    servidor.serve_forever()


def main():
    garantir_pastas()

    if not os.path.isfile(
        STATE_FILE
    ):
        salvar_estado({})

    threading.Thread(
        target=iniciar_servidor_status,
        daemon=True,
    ).start()

    print(
        "=============================================="
    )
    print(
        "       VIDEO AUTOMATION - WATCHER V4"
    )
    print(
        "=============================================="
    )
    print(
        f"Monitorando : {PUBLICACAO_DIR}"
    )
    print(
        f"Publicado   : {PUBLICADO_DIR}"
    )
    print(
        f"Erro        : {ERRO_DIR}"
    )
    print(
        f"Origem MPT  : {TASKS_DIR}"
    )
    print(
        f"Publisher   : {TIKTOK_PUBLISHER}"
    )
    print(
        f"Intervalo   : {INTERVAL}s"
    )
    print(
        f"Status API  : porta {STATUS_PORT}"
    )
    print()
    print(
        "Aguardando videos..."
    )
    print()

    while True:
        try:
            monitorar_tasks_moneyprinter()

            monitorar_publicacao()

            time.sleep(
                INTERVAL
            )

        except KeyboardInterrupt:
            print(
                "\nWatcher encerrado."
            )
            break

        except Exception as exc:
            print(
                f"[ERRO GERAL] {exc}"
            )
            time.sleep(
                INTERVAL
            )


if __name__ == "__main__":
    main()
