import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
TOKEN_FILE = os.path.join(ROOT_DIR, "CREDENCIAIS", "tiktok_tokens.json")
READY_DIR = os.path.join(ROOT_DIR, "VIDEO_PIPELINE", "PUBLICACAO")
AUTOMATION_PC = "http://127.0.0.1:8081"

INIT_URL = "https://open.tiktokapis.com/v2/post/publish/video/init/"
STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"
REFRESH_URL = "https://open.tiktokapis.com/v2/oauth/token/"

PRIVACY_LEVEL = "SELF_ONLY"
POLL_INTERVAL = 5
MAX_POLLS = 60
TOKEN_REFRESH_MARGIN = 15 * 60


def agora() -> int:
    return int(time.time())


def salvar_tokens(data: dict) -> None:
    with open(TOKEN_FILE, "w", encoding="utf-8") as arquivo:
        json.dump(data, arquivo, indent=2, ensure_ascii=False)


def normalizar_expiracao(data: dict) -> dict:
    now = agora()
    obtained_at = int(data.get("obtained_at", now))

    if data.get("expires_at") is None and data.get("expires_in") is not None:
        data["expires_at"] = obtained_at + int(data["expires_in"])

    if (
        data.get("refresh_expires_at") is None
        and data.get("refresh_expires_in") is not None
    ):
        data["refresh_expires_at"] = (
            obtained_at + int(data["refresh_expires_in"])
        )

    return data


def refresh_access_token(data: dict) -> dict:
    client_key = os.environ.get("TIKTOK_CLIENT_KEY")
    client_secret = os.environ.get("TIKTOK_CLIENT_SECRET")
    refresh_token = data.get("refresh_token")

    if not client_key:
        raise RuntimeError("TIKTOK_CLIENT_KEY não está configurada.")
    if not client_secret:
        raise RuntimeError("TIKTOK_CLIENT_SECRET não está configurada.")
    if not refresh_token:
        raise RuntimeError("refresh_token não encontrado.")

    form = urllib.parse.urlencode(
        {
            "client_key": client_key,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        REFRESH_URL,
        data=form,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Cache-Control": "no-cache",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            refreshed = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detalhe = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Refresh do token falhou: HTTP {exc.code}: {detalhe}"
        ) from exc

    if not refreshed.get("access_token"):
        raise RuntimeError("Refresh não retornou access_token.")

    refreshed["obtained_at"] = agora()

    if refreshed.get("expires_in") is not None:
        refreshed["expires_at"] = (
            refreshed["obtained_at"] + int(refreshed["expires_in"])
        )

    if refreshed.get("refresh_expires_in") is not None:
        refreshed["refresh_expires_at"] = (
            refreshed["obtained_at"]
            + int(refreshed["refresh_expires_in"])
        )

    # O TikTok pode devolver um novo refresh_token. O bundle inteiro
    # retornado pelo refresh passa a ser a fonte persistida.
    salvar_tokens(refreshed)
    print("Access token renovado com sucesso.")
    return refreshed


def carregar_token(force_refresh: bool = False) -> str:
    with open(TOKEN_FILE, "r", encoding="utf-8") as arquivo:
        data = json.load(arquivo)

    if not data.get("access_token"):
        raise RuntimeError("access_token não encontrado.")

    data = normalizar_expiracao(data)
    expires_at = data.get("expires_at")

    precisa_refresh = force_refresh
    if expires_at is None:
        precisa_refresh = True
    elif int(expires_at) - agora() <= TOKEN_REFRESH_MARGIN:
        precisa_refresh = True

    if precisa_refresh:
        print("Access token ausente/expirando. Executando refresh...")
        data = refresh_access_token(data)
    else:
        salvar_tokens(data)

    return data["access_token"]


def encontrar_video() -> str:
    if not os.path.isdir(READY_DIR):
        raise RuntimeError(f"Pasta não encontrada: {READY_DIR}")

    videos = sorted(
        (
            os.path.join(READY_DIR, nome)
            for nome in os.listdir(READY_DIR)
            if nome.lower().endswith(".mp4")
        ),
        key=os.path.getmtime,
    )

    if not videos:
        raise RuntimeError(
            "Nenhum MP4 encontrado em VIDEO_PIPELINE\\PUBLICACAO."
        )

    return videos[0]


def extrair_task_id(video_path: str) -> str:
    nome = os.path.basename(video_path)
    suffix = "-final-1.mp4"
    if nome.endswith(suffix):
        return nome[:-len(suffix)]
    return os.path.splitext(nome)[0]


def api_post(url: str, token: str, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detalhe = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detalhe}") from exc


def api_watcher_post(task_id: str, action: str) -> dict:
    url = (
        f"{AUTOMATION_PC}/api/v1/automation/tasks/"
        f"{task_id}/{action}"
    )
    request = urllib.request.Request(
        url,
        data=b"",
        headers={"Accept": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detalhe = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Watcher respondeu HTTP {exc.code}: {detalhe}"
        ) from exc


def calcular_chunks(video_size: int):
    min_chunk_size = 5 * 1024 * 1024
    max_chunk_size = 64 * 1024 * 1024

    if video_size <= 0:
        raise RuntimeError("O tamanho do vídeo deve ser maior que zero.")

    if video_size < min_chunk_size:
        return video_size, 1

    total_chunk_count = (
        video_size + max_chunk_size - 1
    ) // max_chunk_size

    chunk_size = video_size // total_chunk_count

    if chunk_size < min_chunk_size:
        raise RuntimeError(
            "Não foi possível calcular um chunk_size válido."
        )

    if chunk_size > max_chunk_size:
        raise RuntimeError(
            "O chunk_size calculado excede o limite permitido."
        )

    total_chunk_count = video_size // chunk_size
    if total_chunk_count < 1:
        total_chunk_count = 1

    ultimo_chunk = video_size - (
        (total_chunk_count - 1) * chunk_size
    )

    if total_chunk_count > 1 and ultimo_chunk < min_chunk_size:
        raise RuntimeError(
            "O último chunk ficaria abaixo do tamanho mínimo."
        )

    return chunk_size, total_chunk_count


def inicializar_publicacao(token: str, video_path: str) -> dict:
    video_size = os.path.getsize(video_path)
    chunk_size, total_chunk_count = calcular_chunks(video_size)

    payload = {
        "post_info": {
            "title": "Samsung Galaxy S27: novidades e recursos",
            "privacy_level": PRIVACY_LEVEL,
            "disable_duet": False,
            "disable_comment": False,
            "disable_stitch": False,
            "is_aigc": True,
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": video_size,
            "chunk_size": chunk_size,
            "total_chunk_count": total_chunk_count,
        },
    }

    print(f"Chunk size  : {chunk_size / 1024 / 1024:.2f} MB")
    print(f"Total chunks: {total_chunk_count}")

    return api_post(INIT_URL, token, payload)


def enviar_video(
    upload_url: str,
    video_path: str,
    token: str,
    publish_id: str,
) -> None:
    total_size = os.path.getsize(video_path)

    chunk_size, total_chunk_count = calcular_chunks(
        total_size
    )

    print(
        f"Enviando {total_size / 1024 / 1024:.2f} MB "
        f"em {total_chunk_count} chunks..."
    )

    enviados = 0
    tentativa_416 = 0
    max_tentativas_416 = 3

    while enviados < total_size:
        bytes_restantes = total_size - enviados

        tamanho_leitura = min(
            chunk_size,
            bytes_restantes,
        )

        with open(
            video_path,
            "rb",
        ) as arquivo:
            arquivo.seek(enviados)
            chunk = arquivo.read(
                tamanho_leitura
            )

        if len(chunk) != tamanho_leitura:
            raise RuntimeError(
                "Falha ao ler chunk local: "
                f"esperado={tamanho_leitura}, "
                f"lido={len(chunk)}"
            )

        inicio_chunk = enviados
        fim_chunk = (
            enviados
            + len(chunk)
            - 1
        )

        print()
        print(
            f"Enviando bytes "
            f"{inicio_chunk}-{fim_chunk}"
        )

        request = urllib.request.Request(
            upload_url,
            data=chunk,
            headers={
                "Content-Type": "video/mp4",
                "Content-Length": str(len(chunk)),
                "Content-Range": (
                    f"bytes "
                    f"{inicio_chunk}-{fim_chunk}/"
                    f"{total_size}"
                ),
            },
            method="PUT",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=300,
            ) as response:

                response.read()

                content_range = (
                    response.headers.get(
                        "Content-Range"
                    )
                )

                print(
                    "Resposta HTTP:",
                    response.status,
                )

                print(
                    "Content-Range recebido:",
                    content_range or "<ausente>",
                )

                if response.status == 201:
                    enviados = total_size

                    print(
                        "TikTok confirmou "
                        "todos os bytes."
                    )

                    break

                if response.status != 206:
                    raise RuntimeError(
                        "Resposta inesperada "
                        f"do TikTok: "
                        f"HTTP {response.status}"
                    )

                confirmado = None

                if content_range:
                    match_range = re.search(
                        r"bytes\s+(\d+)-(\d+)/(\d+)",
                        content_range,
                    )

                    if match_range:
                        confirmado = (
                            int(
                                match_range.group(2)
                            )
                            + 1
                        )

                        total_confirmado = int(
                            match_range.group(3)
                        )

                        if (
                            total_confirmado
                            != total_size
                        ):
                            raise RuntimeError(
                                "TikTok informou "
                                "tamanho total "
                                "incompatível: "
                                f"{total_confirmado} "
                                f"!= {total_size}"
                            )

                if confirmado is None:
                    confirmado = (
                        enviados
                        + len(chunk)
                    )

                if (
                    confirmado <= enviados
                    or confirmado > total_size
                ):
                    raise RuntimeError(
                        "Progresso inválido "
                        "confirmado pelo TikTok: "
                        f"{confirmado}"
                    )

                enviados = confirmado
                tentativa_416 = 0

                print(
                    f"Bytes confirmados: "
                    f"{enviados}/{total_size}"
                )

        except urllib.error.HTTPError as exc:

            detalhe = exc.read().decode(
                "utf-8",
                errors="replace",
            )

            if exc.code != 416:
                raise RuntimeError(
                    "Falha no upload HTTP "
                    f"do intervalo "
                    f"{inicio_chunk}-"
                    f"{fim_chunk}: "
                    f"{exc.code}: "
                    f"{detalhe}"
                ) from exc

            tentativa_416 += 1

            print()
            print(
                "HTTP 416 recebido."
            )
            print(
                "Consultando progresso real "
                "do upload no TikTok..."
            )

            if (
                tentativa_416
                > max_tentativas_416
            ):
                raise RuntimeError(
                    "TikTok retornou HTTP 416 "
                    f"{max_tentativas_416} vezes."
                ) from exc

            progresso = consultar_status(
                token,
                publish_id,
            )

            erro = progresso.get(
                "error",
                {},
            )

            if erro.get("code") != "ok":
                raise RuntimeError(
                    "Não foi possível consultar "
                    "o progresso após HTTP 416: "
                    f"{erro}"
                ) from exc

            data = progresso.get(
                "data",
                {},
            )

            uploaded_bytes = data.get(
                "uploaded_bytes"
            )

            print(
                "uploaded_bytes:",
                uploaded_bytes,
            )

            if uploaded_bytes is None:
                raise RuntimeError(
                    "TikTok não informou "
                    "uploaded_bytes após HTTP 416."
                ) from exc

            uploaded_bytes = int(
                uploaded_bytes
            )

            if (
                uploaded_bytes < 0
                or uploaded_bytes > total_size
            ):
                raise RuntimeError(
                    "uploaded_bytes inválido: "
                    f"{uploaded_bytes}"
                ) from exc

            if uploaded_bytes == total_size:
                enviados = total_size

                print(
                    "TikTok já confirmou "
                    "todos os bytes."
                )

                break

            enviados = uploaded_bytes

            print(
                "Retomando upload a partir "
                f"do byte {enviados}."
            )

    if enviados != total_size:
        raise RuntimeError(
            f"O tamanho enviado ({enviados}) "
            f"não corresponde ao esperado "
            f"({total_size})."
        )

    print()
    print(
        f"Upload concluído: "
        f"{enviados} bytes."
    )


def consultar_status(token: str, publish_id: str) -> dict:
    return api_post(STATUS_URL, token, {"publish_id": publish_id})


def main():
    video_path = encontrar_video()
    video_name = os.path.basename(video_path)
    task_id = extrair_task_id(video_path)
    video_size = os.path.getsize(video_path)

    print("==============================================")
    print("       TIKTOK - DIRECT POST")
    print("==============================================")
    print()
    print(f"Vídeo       : {video_name}")
    print(f"Tarefa      : {task_id}")
    print(f"Tamanho     : {video_size / 1024 / 1024:.2f} MB")
    print(f"Privacidade : {PRIVACY_LEVEL}")
    print()

    try:
        token = carregar_token()
        print("Inicializando publicação...")

        try:
            resposta = inicializar_publicacao(token, video_path)
        except RuntimeError as exc:
            # Fallback único para revogação/expiração inesperada.
            if "HTTP 401" not in str(exc):
                raise
            print(
                "TikTok rejeitou o access token. "
                "Executando refresh único..."
            )
            token = carregar_token(force_refresh=True)
            resposta = inicializar_publicacao(token, video_path)

        erro = resposta.get("error", {})
        if erro.get("code") != "ok":
            raise RuntimeError(
                "TikTok recusou a inicialização: "
                f"{erro.get('code')} - {erro.get('message')}"
            )

        data = resposta.get("data", {})
        publish_id = data.get("publish_id")
        upload_url = data.get("upload_url")

        if not publish_id:
            raise RuntimeError("TikTok não retornou publish_id.")
        if not upload_url:
            raise RuntimeError("TikTok não retornou upload_url.")

        print("Publicação inicializada.")
        print(f"Publish ID: {publish_id}")
        print()
        print("Enviando vídeo para o TikTok...")

        enviar_video(
            upload_url,
            video_path,
            token,
            publish_id,
        )

        print()
        print("Upload concluído.")
        print("Aguardando processamento...")
        print()

        for tentativa in range(1, MAX_POLLS + 1):
            resposta_status = consultar_status(token, publish_id)
            erro = resposta_status.get("error", {})

            if erro.get("code") != "ok":
                raise RuntimeError(
                    "Erro consultando status: "
                    f"{erro.get('code')} - {erro.get('message')}"
                )

            data = resposta_status.get("data", {})
            status = data.get("status", "UNKNOWN")
            print(f"[{tentativa:02d}] Status: {status}")

            if status == "PUBLISH_COMPLETE":
                print("\nPUBLICAÇÃO CONFIRMADA PELO TIKTOK")
                print("Notificando o Watcher...")

                confirmacao = api_watcher_post(
                    task_id,
                    "confirm-publication",
                )

                if not confirmacao.get("ok"):
                    raise RuntimeError(
                        "Watcher não confirmou a publicação: "
                        f"{confirmacao}"
                    )

                print("Watcher confirmou: PUBLICADO")
                print("Solicitando exclusão...")

                exclusao = api_watcher_post(
                    task_id,
                    "confirm-deletion",
                )

                if not exclusao.get("ok"):
                    raise RuntimeError(
                        "Watcher não confirmou a exclusão: "
                        f"{exclusao}"
                    )

                print("Watcher confirmou: DELETADO")
                print("\n==============================================")
                print("     FLUXO CONCLUÍDO COM SUCESSO")
                print("==============================================")
                print("TikTok       : PUBLICADO")
                print("Arquivo      : DELETADO")
                print("==============================================")
                return

            if status == "FAILED":
                motivo = data.get("fail_reason", "não informado")
                print("\nPUBLICAÇÃO FALHOU")
                print(f"Motivo: {motivo}")
                try:
                    api_watcher_post(task_id, "error")
                except Exception as exc:
                    print("Aviso: não foi possível notificar o Watcher:")
                    print(exc)
                return

            time.sleep(POLL_INTERVAL)

        raise RuntimeError(
            "Timeout de monitoramento da publicação."
        )

    except Exception as exc:
        print("\nERRO NO FLUXO DE PUBLICAÇÃO")
        print(f"{type(exc).__name__}: {exc}")
        try:
            api_watcher_post(task_id, "error")
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
