import hashlib
import http.server
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

REDIRECT_URI = "http://127.0.0.1:8085/callback/"
AUTHORIZE_URL = "https://www.tiktok.com/v2/auth/authorize/"
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
ROOT_DIR = Path(__file__).resolve().parents[2]
TOKEN_FILE = ROOT_DIR / "CREDENCIAIS" / "tiktok_tokens.json"

CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY")
CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET")

if not CLIENT_KEY:
    raise RuntimeError("TIKTOK_CLIENT_KEY não está configurada.")

if not CLIENT_SECRET:
    raise RuntimeError("TIKTOK_CLIENT_SECRET não está configurada.")

# Estado e PKCE são renovados a cada execução.
state = secrets.token_urlsafe(32)
code_verifier = secrets.token_urlsafe(64)
code_challenge = hashlib.sha256(
    code_verifier.encode("utf-8")
).hexdigest()

params = {
    "client_key": CLIENT_KEY,
    "scope": "user.info.basic,video.publish",
    "response_type": "code",
    "redirect_uri": REDIRECT_URI,
    "state": state,
    "code_challenge": code_challenge,
    "code_challenge_method": "S256",
}

authorization_url = (
    AUTHORIZE_URL + "?" + urllib.parse.urlencode(params)
)


def trocar_codigo_por_token(code: str) -> dict:
    form = urllib.parse.urlencode(
        {
            "client_key": CLIENT_KEY,
            "client_secret": CLIENT_SECRET,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
            "code_verifier": code_verifier,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        TOKEN_URL,
        data=form,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Cache-Control": "no-cache",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP {exc.code} ao trocar authorization code: {details}"
        ) from exc


def preparar_token_data(token_data: dict) -> dict:
    now = int(time.time())
    token_data["obtained_at"] = now

    if token_data.get("expires_in") is not None:
        token_data["expires_at"] = now + int(token_data["expires_in"])

    if token_data.get("refresh_expires_in") is not None:
        token_data["refresh_expires_at"] = (
            now + int(token_data["refresh_expires_in"])
        )

    return token_data


def salvar_token_data(token_data: dict) -> None:
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    with TOKEN_FILE.open("w", encoding="utf-8") as file:
        json.dump(token_data, file, indent=2, ensure_ascii=False)


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/callback/":
            self.send_response(404)
            self.end_headers()
            return

        query = urllib.parse.parse_qs(parsed.query)
        returned_state = query.get("state", [None])[0]
        code = query.get("code", [None])[0]
        error = query.get("error", [None])[0]
        error_description = query.get("error_description", [None])[0]

        if returned_state != state:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"State invalido.")
            return

        print()
        print("==============================================")
        print("TIKTOK - CALLBACK RECEBIDO")
        print("==============================================")

        if error:
            print("Autorizacao falhou.")
            print(f"Erro: {error}")
            print(f"Descricao: {error_description}")
            self._responder_html("Autorização não concluída.", 400)
            self._encerrar()
            return

        if not code:
            print("Nenhum authorization code recebido.")
            self._responder_html(
                "Authorization code não recebido.", 400
            )
            self._encerrar()
            return

        print("Authorization code recebido.")
        print("Trocando automaticamente por tokens...")

        try:
            token_data = trocar_codigo_por_token(code)

            if not token_data.get("access_token"):
                print("ERRO AO OBTER TOKEN")
                print(json.dumps(token_data, indent=2, ensure_ascii=False))
                self._responder_html(
                    "Erro ao obter token. Veja o PowerShell.", 500
                )
                self._encerrar()
                return

            token_data = preparar_token_data(token_data)
            salvar_token_data(token_data)

            print()
            print("TOKEN OBTIDO COM SUCESSO")
            print("----------------------------------------------")
            print(f"Arquivo: {TOKEN_FILE}")
            print(f"Open ID: {token_data.get('open_id', 'n/d')}")
            print(f"Scopes : {token_data.get('scope', 'n/d')}")
            print(
                "Expira em: "
                f"{token_data.get('expires_in', 'n/d')} segundos"
            )
            print(
                "Refresh expira em: "
                f"{token_data.get('refresh_expires_in', 'n/d')} segundos"
            )
            print("----------------------------------------------")
            print("Access token e refresh token foram")
            print("salvos localmente e NÃO serão exibidos.")
            print("==============================================")

            self._responder_html(
                "Autorização concluída. Os tokens foram armazenados localmente. "
                "Você pode fechar esta janela.",
                200,
            )

        except Exception as exc:
            print()
            print("ERRO AO TROCAR O CODE")
            print(f"{type(exc).__name__}: {exc}")
            self._responder_html(
                "Erro durante a autorização. Veja o PowerShell.", 500
            )
        finally:
            self._encerrar()

    def _responder_html(self, mensagem: str, status: int) -> None:
        html = f"""<!doctype html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Video Automation</title></head>
<body><h2>Video Automation</h2><p>{mensagem}</p></body>
</html>"""
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _encerrar(self) -> None:
        threading.Thread(
            target=self.server.shutdown, daemon=True
        ).start()

    def log_message(self, format, *args):
        return


print("==============================================")
print("       TIKTOK - AUTORIZACAO DESKTOP")
print("==============================================")
print()
print(f"Callback: {REDIRECT_URI}")
print()
print("Abrindo TikTok para autorização...")
print()

server = http.server.HTTPServer(("127.0.0.1", 8085), CallbackHandler)
webbrowser.open(authorization_url)

try:
    server.serve_forever()
finally:
    server.server_close()

print()
print("Servidor de autorizacao encerrado.")
