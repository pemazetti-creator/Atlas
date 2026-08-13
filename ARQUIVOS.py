import base64
import json
import textwrap
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from dotenv import load_dotenv
import os

load_dotenv()

# Configuração (tudo via .env)

CAMINHO_ACERVO = Path(os.getenv("CAMINHO_ACERVO", "."))
TITULOS_JSON = CAMINHO_ACERVO / os.getenv("TITULOS_JSON", "titulos.json")

# Canais do Discord, um por nível/categoria (1 a 5), vindos do .env:
# CANAL_1=... CANAL_2=... CANAL_3=... CANAL_4=... CANAL_5=...
CANAIS = {}
for _n in range(1, 6):
    _valor = os.getenv(f"CANAL_{_n}")
    if _valor:
        CANAIS[_n] = int(_valor)


def _obter_senha() -> bytes:
    senha = os.getenv("SENHA_UMBRO")
    if not senha:
        raise RuntimeError(
            "Variável de ambiente SENHA_UMBRO não configurada. "
            "Defina-a no seu arquivo .env."
        )
    return senha.encode()


def gerar_chave(senha: bytes, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    return base64.urlsafe_b64encode(kdf.derive(senha))


def _canal_por_comando(bot, comando: int):
    #Retorna o objeto Channel correspondente ao número da categoria
    canal_id = CANAIS.get(comando)
    if canal_id is None:
        raise ValueError(f"Categoria {comando} não configurada no .env (CANAL_{comando}).")
    canal = bot.get_channel(canal_id)
    if canal is None:
        raise RuntimeError(
            f"Não foi possível encontrar o canal {canal_id} (bot sem acesso ou ID errado)."
        )
    return canal


async def listar_arquivos(bot, comando: int) -> list:

    #Varre o histórico do canal correspondente à categoria e retorna os itens
    #de titulos.json cujo id bate com o nome de algum anexo encontrado.

    canal = _canal_por_comando(bot, comando)

    with open(TITULOS_JSON, "r", encoding="utf-8") as f:
        titulos = json.load(f)

    encontrados = []
    async for msg in canal.history(limit=None):
        for attachment in msg.attachments:
            nome_arquivo = Path(attachment.filename).stem
            for item in titulos:
                if nome_arquivo in item["id"]:
                    encontrados.append(item)

    return encontrados


async def baixar_arquivo(bot, comando: int, id_mensagem: int) -> str:
    #Baixa o anexo de uma mensagem específica, descriptografa e devolve o
    #texto já formatado (quebra de linha em 80 colunas).

    canal = _canal_por_comando(bot, comando)

    mensagem = await canal.fetch_message(id_mensagem)
    if not mensagem.attachments:
        raise ValueError("Mensagem não possui anexos.")

    anexo = mensagem.attachments[0]
    conteudo = await anexo.read()

    salt = conteudo[:16]
    dados_criptografados = conteudo[16:]

    chave = gerar_chave(_obter_senha(), salt)
    fernet = Fernet(chave)
    dados = fernet.decrypt(dados_criptografados)

    return textwrap.fill(dados.decode(), width=80)


