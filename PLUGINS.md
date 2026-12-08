# Plugins do Data Shredder — guia completo

Um plugin do Data Shredder é **um único arquivo Python** solto numa pasta
`plugins/`. Ele adiciona consultas e removíveis de uma região ou tema
(ex.: Brasil, Portugal, números de telefone) sem tocar no código do app:
você solta o arquivo, reinicia o app, e as coisas aparecem no lugar certo
(tracker, footprint, dorks, relatório).

O app já vem com um exemplo completo e funcionando: **`plugins/brasil.py`**
(o "Brasil Pack") — 12 corretores/diretórios BR, dorks de nome/CPF/telefone e
a plataforma TabNews no footprint. Use-o como modelo.

> **Nomes de campos do plugin em inglês** (`ID`, `BROKERS`…), mas o conteúdo
> (labels, notes, dorks) no idioma da região — o app inteiro é em inglês,
> o material regional fica no idioma local.

---

## Índice

1. [Onde o app procura plugins](#1-onde-o-app-procura-plugins)
2. [Anatomia de um plugin (tudo que ele pode ter)](#2-anatomia-de-um-plugin-tudo-que-ele-pode-ter)
3. [A receita mínima (5 linhas)](#3-a-receita-mínima-5-linhas)
4. [`BROKERS` — adicionar corretores/diretórios ao Opt-Out Tracker](#4-brokers--adicionar-corretoresdiretórios-ao-opt-out-tracker)
5. [`PLATFORMS` — adicionar plataformas ao footprint scan](#5-platforms--adicionar-plataformas-ao-footprint-scan)
6. [`DORK_SITES` — incluir sites no dork de people-search](#6-dork_sites--incluir-sites-no-dork-de-people-search)
7. [`DORKS` — novas consultas Google (fixas ou por perfil)](#7-dorks--novas-consultas-google-fixas-ou-por-perfil)
8. [Contrato de validação — o que o loader rejeita](#8-contrato-de-validação-o-que-o-loader-rejeita)
9. [Como testar seu plugin](#9-como-testar-seu-plugin)
10. [Anatomia do Brasil Pack (estudo de caso real)](#10-anatomia-do-brasil-pack-estudo-de-caso-real)
11. [API do loader (`shredder/plugins.py`) para uso avançado](#11-api-do-loader-shredderpluginspy-para-uso-avançado)
12. [Regras de ouro](#12-regras-de-ouro)

---

## 1. Onde o app procura plugins

Em ordem de prioridade (todas são lidas; um `ID` repetido entre pastas é
ignorado com aviso):

| Pasta | Quem usa | Sobrevive a updates do app? |
|---|---|---|
| `plugins/` ao lado do pacote (`data_shredder/plugins/`) | o projeto em si | você controla (é a pasta onde o `brasil.py` oficial vive) |
| `~/.data_shredder/plugins/` | qualquer usuário, plugins pessoais | **sim** — fica na sua home |
| pastas extra no env `DATA_SHREDDER_PLUGINS` (separadas por `:`) | experimentos | enquanto o env existir |

Detalhes:

- Arquivos `_*.py` (ex.: `_rascunho.py`) são **ignorados** — útil para
  trabalho em andamento.
- A home segue `DATA_SHREDDER_HOME` como o resto do app: com
  `DATA_SHREDDER_HOME=/tmp/perfil2 python run.py`, os plugins pessoais são
  lidos de `/tmp/perfil2/.data_shredder/plugins/`.
- **Sem plugins = app idêntico ao de sempre** (o core nunca depende de um).

```bash
# instalar um plugin pessoal sem tocar no projeto:
mkdir -p ~/.data_shredder/plugins
cp meu_plugin.py ~/.data_shredder/plugins/
python run.py   # pronto
```

## 2. Anatomia de um plugin (tudo que ele pode ter)

```python
ID     = "brasil"        # obrigatório: minúsculo, [a-z0-9-], único
LABEL  = "Brasil"        # nome humano (UI e relatório)
NOTES  = "o que adiciona"  # opcional: aparece na documentação do pack

BROKERS     = [...]      # opcional: corretores (seção 4)
PLATFORMS   = [...]      # opcional: plataformas de footprint (seção 5)
DORK_SITES  = [...]      # opcional: sites p/ o dork de people-search (seção 6)
DORKS       = ...        # opcional: dorks próprios (seção 7)
```

Tudo exceto `ID` é opcional. Um plugin pode ter só `BROKERS`, só `DORKS`,
ou tudo junto.

## 3. A receita mínima (5 linhas)

```python
ID    = "portugal"
LABEL = "Portugal"
BROKERS = [
    dict(id="paginas-amarelas-pt", name="Páginas Amarelas", category="Phone directory",
         region="PT", optout_url="https://…/privacidade", difficulty="Easy",
         verification="Form", days="dias", notes="…"),
]
```

Solte em `~/.data_shredder/plugins/portugal.py`, reinicie o app: o
Opt-Out Tracker (F3) passa a mostrar **38 corretores** e o relatório
assina `Plugins: Portugal (+1 broker(s))`.

## 4. `BROKERS` — adicionar corretores/diretórios ao Opt-Out Tracker

Cada entrada é um `dict` com **todos** os campos abaixo (a ausência de
qualquer um rejeita o plugin — veja a seção 8):

| Campo | Tipo | Exemplo | Onde aparece |
|---|---|---|---|
| `id` | str, único no app todo | `"escavador"` | chave do tracker no `~/.data_shredder.json` |
| `name` | str | `"Escavador"` | tabela F3, notificações, relatório |
| `category` | str | `"People search"` | filtro de categoria (F3) |
| `region` | str | `"BR"` | coluna Region (F3) |
| `optout_url` | str http(s) | `"https://…"` | tecla **o** abre no navegador; link no relatório |
| `difficulty` | `Easy`/`Medium`/`Hard` | `"Medium"` | coluna Difficulty; recomendações |
| `verification` | str | `"Form na página"` | coluna Verification |
| `days` | str | `"7-14 days"` | coluna Est. time |
| `notes` | str | dica do que fazer na página | notificação ao abrir (**o**); relatório |

Regras:

- **`id` duplicado** (contra o catálogo core **ou** outro plugin) → o
  plugin inteiro é rejeitado com aviso — nunca sobrepõe dados existentes.
- `category` nova (ex.: `"Do-not-call list"`) aparece automaticamente no
  filtro de categorias do F3 — não precisa registrar em lugar nenhum.
- Os campos são texto livre (só `id` tem sintaxe); escreva no idioma da
  região o que for humano (name, notes, verification, days).

## 5. `PLATFORMS` — adicionar plataformas ao footprint scan

Cada entrada é sondada pelo Live Scan (F2) exatamente como as 22 do core:

```python
PLATFORMS = [
    dict(name="TabNews", url="https://www.tabnews.com.br/{u}"),
    # opcional: marcador p/ sites que dão 200 mesmo sem perfil:
    dict(name="ExemploBR", url="https://exemplo.com.br/{u}",
         error_text="página não encontrada"),
]
```

| Campo | Obrigatório | Função |
|---|---|---|
| `name` | sim | label no log/relatório/dashboard |
| `url` | sim | **precisa conter `{u}`** — substituído pelo handle do perfil |
| `error_text` | não | se o corpo da resposta contém esse texto → perfil **não** existe |

Heurística idêntica à do core: `404` → não achou · `200` sem marcador →
achou · `200` com marcador → não achou · qualquer outro código → `ERROR`
(tratado, não quebra o scan).

> Sites brasileiros (TabNews incl.) costumam dar **403 para IP de
> datacenter** — o mesmo comportamento já visto com GitLab/HN. O resultado
> aparece como `ERROR` e é esperado fora de conexão residencial.

## 6. `DORK_SITES` — incluir sites no dork de people-search

Lista de domínios que entram **no OR** do dork "Name across people-search
sites" (o app já concatena os 10 do core):

```python
DORK_SITES = ["escavador.com", "jusbrasil.com.br", "telelistas.net"]
```

Efeito: o dork de nome passa a buscar
`"Nome" (site:truepeoplesearch.com OR … OR site:escavador.com OR …)`.

## 7. `DORKS` — novas consultas Google (fixas ou por perfil)

Duas formas:

**(a) fixas** — lista de pares `(title, query)`:

```python
DORKS = [
    ("BR · CPF no Escavador", '"{nome}" site:escavador.com'),  # pares estáticos
]
```

**(b) por perfil (a forma do Brasil Pack)** — uma função que recebe o
dicionário `profile` e devolve os pares:

```python
def DORKS(profile: dict) -> list[tuple[str, str]]:
    pairs = []
    if profile.get("name"):
        pairs.append(("BR · Nome em sites de consulta",
                      f'"{profile["name"]}" (site:escavador.com OR site:jusbrasil.com.br)'))
    if profile.get("cpf"):
        pairs.append(("BR · CPF em vazamentos", f'"{profile["cpf"]}"'))
    return pairs
```

Campos de `profile` disponíveis (todos os que o wizard coleta): `name`,
`email`, `phone`, `cpf` (novo), `city`, `region`, `username`.

- Se a função **levantar exceção** o plugin é pulado silenciosamente — nunca
  derruba o scan.
- Os dorks são **abertos no navegador** do usuário na etapa 4 do scan
  (se ligada). Nunca automatize scraping além de abrir a busca — o pack é
  "self-OSINT assistido".
- As queries vão por `quote_plus` na URL do Google — escreva-as como
  qualquer dork de Google.

## 8. Contrato de validação — o que o loader rejeita

Um plugin inválido **nunca quebra o app** — ele é pulado e o motivo fica
registrado (aparece no F3 em vermelho no lugar da linha de plugins, e em
`plugins.ERRORS` para quem programa). Motivos de rejeição:

| Problema | Efeito |
|---|---|
| `ID` ausente / inválido (não `[a-z0-9-]` minúsculo) | plugin rejeitado |
| `ID` duplicado com outro plugin | o segundo é rejeitado |
| falta qualquer campo obrigatório em um `BROKERS` | plugin rejeitado |
| `id` de corretor duplicado (core ou plugin) | plugin rejeitado |
| `PLATFORMS` sem `name`, sem `url` ou `url` sem `{u}` | plugin rejeitado |
| `DORKS` par com tamanho ≠ 2 | plugin rejeitado |
| qualquer exceção ao importar/executar o arquivo | plugin pulado, erro registrado |

## 9. Como testar seu plugin

```bash
cd data_shredder

# 1. o loader aceita o plugin? (ACTIVE mostra, ERRORS explica rejeição)
python - <<'PY'
from shredder import plugins
print("ACTIVE:", [(p["id"], p["label"]) for p in plugins.ACTIVE])
print("ERRORS:", plugins.ERRORS)
PY

# 2. contadores atualizados?
python - <<'PY'
from shredder import brokers, checks
print("brokers:", len(brokers.BROKERS), "| plataformas:", len(checks.PLATFORMS),
      "| dork sites:", len(checks.PEOPLE_SEARCH_SITES))
PY

# 3. dorks por perfil (o print mostra as queries geradas):
python - <<'PY'
from shredder import checks
for d in checks.build_dorks({"name": "Maria Silva", "phone": "+55 11 90000-0000",
                             "cpf": "123.456.789-00", "city": "São Paulo"}):
    print(f'{d["title"]}: {d["query"]}')
PY

# 4. UI completa (tracker com as linhas novas, scan, relatório):
python run.py
```

## 10. Anatomia do Brasil Pack (estudo de caso real)

`plugins/brasil.py` — tudo junto num arquivo só:

- **`BROKERS`**: 12 entradas reais e verificadas — Escavador, Jusbrasil,
  TeleListas, tellows BR, Qual Empresa Me Ligou (Anatel), Truecaller BR,
  Não Me Perturbe (Anatel), Não Me Ligue (Procon-SP), CNPJ Biz, Casa dos
  Dados, Google "Results about you" e Fala.br (CGU, escalonamento LGPD).
  Duas categorias novas nasceram: `Do-not-call list` e `LGPD enforcement`.
- **`DORKS(profile)`**: 4 dorks dinâmicos (nome+cidade, nome em sites de
  consulta BR, nome+CPF em documentos, CPF em vazamentos) + 1 de telefone
  reverso — só aparecem se o campo do perfil existir.
- **`DORK_SITES`**: 6 domínios BR no dork de people-search.
- **`PLATFORMS`**: TabNews (com aviso honesto no NOTES sobre 403 em
  datacenter).

O que o usuário BR ganha de imediato: catalogo de 37→**49 removíveis**,
dorks em português que passam a apontar para escavador/jusbrasil/tellows,
campo **CPF opcional** no wizard (só usado pelos dorks BR, fica no arquivo
local) e a plataforma TabNews sondada no footprint.

## 11. API do loader (`shredder/plugins.py`) para uso avançado

| Símbolo | O que faz |
|---|---|
| `ACTIVE` | lista dos plugins carregados (`{id, label, notes, file, brokers, platforms, dork_sites, dorks}`) |
| `ERRORS` | motivos de rejeição (strings) — vazio quando tudo ok |
| `load_all(dirs=None)` | re-escaneia as pastas (útil p/ recarregar em testes) |
| `discover_dirs()` | pastas que seriam escaneadas |
| `scan_file(path, known_ids=None)` | carrega 1 arquivo e devolve o dict de contribuição (levanta `ValueError` no contrato quebrado) |
| `plugin_brokers()` / `plugin_platforms()` / `plugin_dork_sites()` | listas mescladas |
| `plugin_dorks(profile)` | pares (title, query) de todos os plugins |
| `summary_line()` | linha "Plugins: Brasil (+12 broker(s) · 1 platform(s))" |

Fatos de implementação:

- O carregamento acontece **uma vez no import** do pacote (`brokers.py` e
  `checks.py` pedem as listas no fim do próprio import) — sem I/O extra em
  cada scan.
- `plugins.py` **não importa nada do pacote** — não há ciclo de imports.
- Plugins são módulos Python comuns: podem importar a stdlib (`urllib`,
  `re`…), mas **não devem** importar o app (`shredder.*`) — o contrato é só
  de dados/funções puras.

## 12. Regras de ouro

1. **Nada de URLs inventadas.** Cada `optout_url` deve ser aberta e
   verificada antes de virar plugin — URLs de remoção mudam com o tempo.
2. **Opt-outs são assistidos, nunca automatizados.** O plugin fornece o
   mapa (URL, dificuldade, verificação, prazo); o clique é do usuário.
3. **A pena é sua, o risco também.** Um plugin pode executar código Python
   no seu processo — só instale plugins que você leu (o mesmo critério de
   qualquer `.py` que você roda).
4. **Idioma**: nomes de variáveis em inglês; conteúdo no idioma da região.
5. **Mantenha o NOTES honesto**: limitações (bloqueio de datacenter,
   captcha, dependência de conta gov.br…) vão no NOTES — o usuário lê isso
   na linha de plugins e no relatório.
6. **Teste antes de espalhar**: seção 9, quatro comandos.
