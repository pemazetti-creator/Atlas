#Interface do Terminal Atlas
import asyncio
import math
import os
import sys
import threading
import time

import discord
from colorama import Fore
from discord.ext import commands
from dotenv import load_dotenv

import ARQUIVOS

load_dotenv()

DC_TOKEN = os.getenv("DISCORD_TOKEN")
if not DC_TOKEN:
    raise RuntimeError("Variável de ambiente DISCORD_TOKEN não configurada.")

# Nível de acesso do usuário (talvez tenha login futuramente)
NIVEL_ACESSO = int(os.getenv("NIVEL_ACESSO", "3"))
USUARIO = os.getenv("USUARIO_ATLAS", "SEKI")

CATEGORIAS = {
    1: "INFORMATIVO",
    2: "DENSO",
    3: "SENSÍVEL",
    4: "RESTRITO",
    5: "SELADO",
}

#Bot Discord rodando em thread separada
intents = discord.Intents.all()
intents.message_content = True
bot = commands.Bot("!", intents=intents)

bot_pronto = threading.Event()


@bot.event
async def on_ready():
    print("CARREGADO")
    bot_pronto.set()


def iniciar_bot():
    bot.run(DC_TOKEN)


def chamar_no_bot(coro):
    #Executa uma corrotina no event loop do bot e aguarda o resultado
    future = asyncio.run_coroutine_threadsafe(coro, bot.loop)
    return future.result()



#Utilitários de terminal
def limpar_terminal():
    os.system("cls" if os.name == "nt" else "clear")


def typing(texto, delay=0.09):
    for caractere in texto:
        sys.stdout.write(caractere)
        sys.stdout.flush()
        time.sleep(delay)
    print()


def formatar_texto(texto, pagina, linhas_por_pagina=20):
    linhas = texto.splitlines()
    inicio = (pagina - 1) * linhas_por_pagina
    fim = pagina * linhas_por_pagina
    qntd_paginas = max(1, math.ceil(len(linhas) / linhas_por_pagina))
    return "\n".join(linhas[inicio:fim]), qntd_paginas


def pedir_inteiro(prompt, minimo=None, maximo=None):
    while True:
        valor = input(prompt).strip()
        if valor.lower() in ("s", "sair", "b", "voltar"):
            return None
        try:
            numero = int(valor)
        except ValueError:
            print("Entrada inválida, digite um número.")
            continue
        if minimo is not None and numero < minimo:
            continue
        if maximo is not None and numero > maximo:
            continue
        return numero


# Interface / autorização


def interface(nivel, usuario):
    print("ACERVO CENTRAL")
    print("SISTEMA: UMBRO - V1.0.O")
    print("STATUS: OPERACIONAL")
    print("INTERFACE: ATLAS")
    print(f"NIVEL DE ACESSO: {nivel}")
    print(f"USUARIO: {usuario}")
    print()

    maximo_visivel = min(nivel + 1, 5)
    for numero, nome in CATEGORIAS.items():
        if numero <= maximo_visivel:
            print(f"[{numero}] {nome}")
        else:
            print("[-] REDACTED")


def categoria_liberada(nivel_usuario: int, categoria: int) -> bool:
    return categoria <= min(nivel_usuario + 1, 5)


def acesso(comando: int):
    if not categoria_liberada(NIVEL_ACESSO, comando):
        limpar_terminal()
        typing(Fore.RED + "ACESSO NEGADO.\nATLAS REJEITOU.\nTENTATIVA REGISTRADA")
        return None
    return chamar_no_bot(ARQUIVOS.listar_arquivos(bot, comando))



def tela_categoria(comando: int, pagina_lista: int = 1, itens_lista=None):
    nome = CATEGORIAS.get(comando, "?")

    if itens_lista is None:
        itens_lista = acesso(comando)
        if not itens_lista:
            input("\nNenhum item encontrado (ou acesso negado). ENTER para voltar...")
            limpar_terminal()
            tela_principal()
            return

    ITENS_POR_PAGINA = 20
    total_paginas = max(1, math.ceil(len(itens_lista) / ITENS_POR_PAGINA))
    pagina_lista = max(1, min(pagina_lista, total_paginas))

    inicio = (pagina_lista - 1) * ITENS_POR_PAGINA
    fim = inicio + ITENS_POR_PAGINA
    itens_pagina = itens_lista[inicio:fim]

    for i, item in enumerate(itens_pagina):
        print(f"[{i + 1}] {item['titulo']}")

    print("\n<< ENTRADA NECESSÁRIA >>\n")
    print("[S] >> SAIR\n"
          "[B] >> VOLTAR ATRÁS\n"
          "[P] >> PROXIMA PAGINA\n"
          "[A] >> PAGINA ANTERIOR\n"
          f"[1]-[{len(itens_pagina)}] >> SUA ESCOLHA")
    print(f"pagina: {pagina_lista}/{total_paginas}")

    escolha = input("\n>_ ").strip().lower()

    if escolha in ("s", "sair"):
        limpar_terminal()
        tela_principal()
        return
    elif escolha in ("b", "voltar"):
        limpar_terminal()
        tela_principal()
        return
    elif escolha == "p":
        limpar_terminal()
        tela_categoria(comando, pagina_lista + 1 if pagina_lista < total_paginas else pagina_lista, itens_lista)
        return
    elif escolha == "a":
        limpar_terminal()
        tela_categoria(comando, pagina_lista - 1 if pagina_lista > 1 else pagina_lista, itens_lista)
        return

    try:
        numero = int(escolha)
    except ValueError:
        limpar_terminal()
        tela_categoria(comando, pagina_lista, itens_lista)
        return

    if numero < 1 or numero > len(itens_pagina):
        limpar_terminal()
        tela_categoria(comando, pagina_lista, itens_lista)
        return

    id_mensagem = itens_pagina[numero - 1]["id_message"]
    limpar_terminal()

    try:
        resultado = chamar_no_bot(ARQUIVOS.baixar_arquivo(bot, comando, id_mensagem))
    except Exception as e:
        print("Erro ao baixar/descriptografar arquivo:", e)
        input("\nENTER para voltar...")
        limpar_terminal()
        tela_categoria(comando)
        return

    pagina = 1
    while True:
        conteudo, total = formatar_texto(resultado, pagina)
        print(conteudo)
        print("\n<< ENTRADA NECESSÁRIA >>\n")
        print("[S] >> SAIR\n"
              "[B] >> VOLTAR ATRÁS\n"
              "[P] >> PROXIMA PAGINA\n"
              "[A] >> PAGINA ANTERIOR")
        print(f"pagina: {pagina}/{total}")
        h = input("\n>_ ").strip().lower()

        if h in ("s", "sair"):
            limpar_terminal()
            tela_principal()
            return
        elif h in ("b", "voltar"):
            limpar_terminal()
            tela_categoria(comando)
            return
        elif h == "p":
            limpar_terminal()
            if pagina < total:
                pagina += 1
        elif h == "a":
            limpar_terminal()
            if pagina > 1:
                pagina -= 1


def tela_principal():
    limpar_terminal()
    interface(NIVEL_ACESSO, USUARIO)

    comando = pedir_inteiro("\n>_ ", minimo=1, maximo=5)
    if comando is None:
        typing("\nSaindo...")
        return

    if comando in CATEGORIAS:
        limpar_terminal()
        tela_categoria(comando)
    else:
        typing("\nComando Invalido\n")
        typing("Tolo...")
        limpar_terminal()
        tela_principal()



if __name__ == "__main__":
    threading.Thread(target=iniciar_bot, daemon=True).start()

    print("Conectando ao Discord...")
    if not bot_pronto.wait(timeout=30):
        raise RuntimeError("Bot não conectou em 30s. Verifique o DISCORD_TOKEN.")

    tela_principal()