# Atlas

O Atlas é uma interface de terminal para consulta do acervo catalogado pelo Umbro — ele lê os metadados gerados pelo Umbro (`titulos.json`), busca os arquivos criptografados armazenados nos canais do Discord e os descriptografa sob demanda, exibindo o conteúdo em uma navegação paginada estilo terminal retrô.

Enquanto o Umbro cuida da **entrada** do acervo (classificação, criptografia e catalogação dos arquivos `.txt`), o Atlas cuida da **saída**: consulta, controle de acesso por nível e leitura.

## Funcionamento

O fluxo do Atlas é:

```
Terminal (login/nível) → Seleção de categoria → Bot do Discord → Localiza anexo (titulos.json) → Descriptografia → Exibição paginada
```

1. Ao iniciar, o Atlas conecta um bot do Discord em segundo plano e apresenta a interface de terminal com o nível de acesso e usuário configurados.
2. As categorias exibidas dependem do **nível de acesso** do usuário — categorias acima do permitido aparecem como `[-] REDACTED` e tentativas de acesso são bloqueadas e registradas.
3. Ao escolher uma categoria liberada, o Atlas varre o histórico do canal correspondente no Discord e cruza os anexos encontrados com os registros de `titulos.json`, exibindo os títulos disponíveis em uma lista paginada.
4. Ao escolher um item, o Atlas baixa o anexo, descriptografa o conteúdo com **Fernet** (chave derivada via **PBKDF2-HMAC-SHA256** a partir da senha definida em `.env`) e exibe o texto formatado e paginado no terminal.

> Observação: o Atlas não modifica nem cataloga arquivos — essa parte é responsabilidade do Umbro. O Atlas apenas consome os canais e o `titulos.json` já existentes.

## Níveis de acesso e categorias

O nível de acesso do usuário (`NIVEL_ACESSO`) determina quais categorias ficam visíveis, seguindo a regra `categoria ≤ nível + 1`:

| Categoria | Nome        | Variável de ambiente |
|-----------|-------------|------------------------|
| 1         | INFORMATIVO | `CANAL_1`               |
| 2         | DENSO       | `CANAL_2`               |
| 3         | SENSÍVEL    | `CANAL_3`               |
| 4         | RESTRITO    | `CANAL_4`               |
| 5         | SELADO      | `CANAL_5`               |

Categorias fora do alcance do nível de acesso aparecem como `[-] REDACTED` na interface, e qualquer tentativa de acessá-las diretamente é negada com a mensagem `ACESSO NEGADO. ATLAS REJEITOU. TENTATIVA REGISTRADA`.

## Tecnologias

* **Python 3**
* [discord.py](https://discordpy.readthedocs.io/) — interface com a API do Discord e leitura dos canais/anexos
* `cryptography` — descriptografia simétrica (Fernet + PBKDF2HMAC)
* `python-dotenv` — carregamento de variáveis de ambiente
* `colorama` — formatação de cores no terminal
* JSON — leitura dos metadados gerados pelo Umbro (`titulos.json`)

## Estrutura

```
Atlas/
├── Atlas_Main.py      # Interface de terminal, navegação e controle de acesso
├── ARQUIVOS.py         # Integração com Discord e descriptografia dos arquivos
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Configuração

### 1. Pré-requisitos

- Python 3.10+
- Um bot do Discord criado no [Discord Developer Portal](https://discord.com/developers/applications), com os seguintes **intents privilegiados** habilitados:
  - `Message Content Intent`
  - `Server Members Intent`
  - `Presence Intent`
- Um acervo já catalogado pelo Umbro (ou seja, um `titulos.json` e os canais do Discord com os arquivos criptografados correspondentes)

### 2. Dependências

```bash
pip install -r requirements.txt
```

### 3. Variáveis de ambiente

Copie `.env.example` para `.env` e preencha os valores:

```env
# Token do bot Discord
DISCORD_TOKEN=""

# Senha usada para derivar a chave de descriptografia (Fernet/PBKDF2)
# Deve ser a MESMA senha configurada no Umbro (SENHA_UMBRO), senão a descriptografia falha.
SENHA_UMBRO="troque-por-uma-senha-forte"

# Caminho local do acervo e nome do arquivo de títulos
CAMINHO_ACERVO=""
TITULOS_JSON=titulos.json

# IDs dos canais do Discord, um por categoria (1=Informativo ... 5=Selado)
CANAL_1=1234567890123456789
CANAL_2=1234567890123456789
CANAL_3=1234567890123456789
CANAL_4=1234567890123456789
CANAL_5=1234567890123456789

# Nível de acesso do usuário (1 a 4) e nome exibido na interface
NIVEL_ACESSO=3
USUARIO_ATLAS=SEKI
```

### 4. Executando

```bash
python Atlas_Main.py
```

## Uso

Ao iniciar, o Atlas conecta ao Discord e exibe as categorias liberadas para o `NIVEL_ACESSO` configurado. A navegação é feita por comandos digitados no terminal:

- `[1]`–`[N]` → seleciona uma categoria ou um item da lista
- `[P]` / `[A]` → próxima página / página anterior
- `[B]` → voltar
- `[S]` → sair

## Segurança

- O conteúdo dos arquivos permanece criptografado em repouso — a descriptografia acontece apenas em memória, no momento da leitura.
- A chave de descriptografia é derivada via **PBKDF2-HMAC-SHA256** a partir da `SENHA_UMBRO`, usando o *salt* embutido nos primeiros 16 bytes do próprio anexo. Essa senha precisa ser idêntica à usada pelo Umbro no momento da criptografia.
- O controle de nível de acesso é feito inteiramente no lado do Atlas (cliente) — ele não impede que alguém com acesso direto ao canal do Discord ou ao token do bot baixe os arquivos por fora do Atlas. Trate o `DISCORD_TOKEN` e a `SENHA_UMBRO` como credenciais sensíveis.
- Tokens, chaves e senhas não devem ser incluídos no repositório — todos ficam em `.env`, que é ignorado pelo Git via `.gitignore`.

## Status

O Atlas está em desenvolvimento. A implementação atual cobre navegação por categorias, controle de acesso por nível, listagem de itens a partir de `titulos.json` e descriptografia/leitura paginada dos arquivos.

### Possíveis melhorias futuras
- Autenticação real de usuário (login), em vez do nível de acesso fixo por variável de ambiente.
- Cache local da listagem de arquivos por categoria, para evitar varrer o histórico do canal inteiro a cada acesso.
- Comando de busca por título ou termo-chave, aproveitando o campo `termo` gerado pelo Umbro.
