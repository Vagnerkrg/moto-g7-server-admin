import os
import shutil
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
VIDEO_PRONTO_DIR = os.path.join(ROOT_DIR, "VIDEO_PIPELINE", "VIDEO_PRONTO")
PUBLICACAO_DIR = os.path.join(ROOT_DIR, "VIDEO_PIPELINE", "PUBLICACAO")


def arquivo_estavel(caminho, checks=3, intervalo=2):
    if not os.path.isfile(caminho):
        return False
    tamanho_anterior = -1
    estaveis = 0
    for _ in range(checks):
        try:
            tamanho = os.path.getsize(caminho)
        except OSError:
            return False
        if tamanho <= 0:
            estaveis = 0
        elif tamanho == tamanho_anterior:
            estaveis += 1
        else:
            estaveis = 1
        tamanho_anterior = tamanho
        if estaveis >= checks:
            return True
        time.sleep(intervalo)
    return False


def mover(video_nome):
    origem = os.path.join(VIDEO_PRONTO_DIR, video_nome)
    destino = os.path.join(PUBLICACAO_DIR, video_nome)
    os.makedirs(VIDEO_PRONTO_DIR, exist_ok=True)
    os.makedirs(PUBLICACAO_DIR, exist_ok=True)

    if not arquivo_estavel(origem):
        raise RuntimeError("video_nao_estavel_ou_invalido")

    temp = destino + ".part"
    shutil.copy2(origem, temp)

    tamanho_origem = os.path.getsize(origem)
    tamanho_temp = os.path.getsize(temp)
    if tamanho_origem != tamanho_temp or tamanho_temp <= 0:
        try:
            os.remove(temp)
        except OSError:
            pass
        raise RuntimeError("falha_na_validacao_da_copia")

    os.replace(temp, destino)
    os.remove(origem)
    return destino


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python move_to_publication.py NOME_DO_VIDEO.mp4")
        raise SystemExit(2)
    print(mover(sys.argv[1]))
