# Data Shredder

**Kit de remoção de dados pessoais *local-first*, com interface de terminal (TUI).**
Gratuito, transparente e sem servidor próprio — inspirado no modelo do
[DeleteMe](https://joindeleteme.com): encontrar exposições reais, solicitar remoções
aos corretores de dados e re-varrer a cada trimestre.

> Projeto independente e comunitário, **sem qualquer relação** com a DeleteMe / Abine, Inc.
> "DeleteMe" é marca registrada de seus donos; o Data Shredder apenas se inspira no
> modelo de trabalho (scan → opt-out → re-scan trimestral).

---

## Índice

1. [O que é (e o que NÃO é)](#1-o-que-é-e-o-que-não-é)
2. [Recursos](#2-recursos)
3. [Requisitos](#3-requisitos)
4. [Instalação](#4-instalação)
5. [Primeira execução — o assistente de perfil](#5-primeira-execução--o-assistente-de-perfil)
6. [Visão geral da interface](#6-visão-geral-da-interface)
7. [F1 — Dashboard](#7-f1--dashboard)
8. [F2 — Live Scan](#8-f2--live-scan)
9. [F3 — Opt-Out Tracker](#9-f3--opt-out-tracker)
10. [F4 — Reports](#10-f4--reports)
11. [Fluxo de trabalho recomendado (o ciclo trimestral)](#11-fluxo-de-trabalho-recomendado-o-ciclo-trimestral)
12. [Atalhos de teclado (completos)](#12-atalhos-de-teclado-completos)
13. [A chave do HaveIBeenPwned](#13-a-chave-do-haveibeenpwned)
14. [Onde seus dados ficam](#14-onde-seus-dados-ficam)
15. [Privacidade — o que exatamente sai da sua máquina](#15-privacidade--o-que-exatamente-sai-da-sua-máquina)
16. [Como o score de risco é calculado](#16-como-o-score-de-risco-é-calculado)
17. [Catálogo dos 37 corretores de dados](#17-catálogo-dos-37-corretores-de-dados)
18. [As 22 plataformas do footprint scan](#18-as-22-plataformas-do-footprint-scan)
19. [As consultas do dork pack](#19-as-consultas-do-dork-pack)
20. [Exemplo de relatório](#20-exemplo-de-relatório)
21. [FAQ](#21-faq)
22. [Solução de problemas](#22-solução-de-problemas)
23. [Limitações honestas](#23-limitações-honestas)
24. [Estrutura do projeto](#24-estrutura-do-projeto)
25. [Licença](#25-licença)
26. [Plugins — consultas de outras regiões (Brasil etc.)](#26-plugins--consultas-de-outras-regiões-brasil-etc)

---

## 1. O que é (e o que NÃO é)

O Data Shredder é um **assistente manual de privacidade** que roda 100% no seu
terminal. Ele **não simula nada**: cada verificação faz requisições HTTP de verdade
contra serviços públicos (HaveIBeenPwned, Pwned Passwords, perfis públicos de 22
plataformas) e o catálogo de corretores traz **URLs reais de opt-out** de 37
empresas que agregam e vendem dados pessoais — mais o que os **plugins** da sua
instalação adicionarem (o app já vem com o **Brasil Pack**: +12 removíveis BR,
dorks de nome/CPF/telefone e a plataforma TabNews no footprint — veja a seção 26).

**O que ele faz de verdade:**

- consulta se seu e-mail aparece em vazamentos conhecidos (milhares de breaches);
- testa se uma senha já apareceu em corpora de vazamentos (sem nunca enviá-la);
- varre 22 plataformas atrás de perfis públicos com o seu handle;
- gera e abre no seu navegador as mesmas buscas avançadas (Google dorks) que
  pesquisadores de privacidade usam para achar o que corretores expõem sobre você;
- organiza o trabalho de remoção: 37 corretores com URL de opt-out, dificuldade,
  verificação exigida e tempo médio, com controle de status um a um;
- calcula um score de exposição 0–100 a partir dos seus achados reais;
- gera relatórios Markdown, exporta o estado em JSON e lembra do re-scan trimestral.

**O que ele NÃO faz (de propósito):**

- **não envia opt-outs automaticamente** — os formulários dos corretores exigem
  e-mail de confirmação, código de telefone, CAPTCHA e, às vezes, documento.
  É exatamente esse trabalho humano que o DeleteMe cobra para fazer por você.
  O Data Shredder te dá o mapa, abre as páginas e guarda o histórico; o clique
  final é seu;
- **não tem servidor, conta ou telemetria** — nunca soube quem você é;
- **não é aconselhamento jurídico** — direitos CCPA/GDPR/LGPD variam por jurisdição.

## 2. Recursos

| Módulo | O que acontece de real |
|---|---|
| **Breach exposure** (F2) | Consulta real da sua conta de e-mail na API v3 do [HaveIBeenPwned](https://haveibeenpwned.com) (requer sua própria chave de API paga). O catálogo público de 1.000+ breaches (~17,8 bilhões de contas) é baixado de graça para o dashboard. |
| **Password exposure** (F2) | Verificação real de senha no [Pwned Passwords](https://haveibeenpwned.com/Passwords) com **k-anonymity**: apenas os 5 primeiros caracteres do hash SHA-1 saem da sua máquina. A senha nunca é armazenada nem exibida. |
| **Username footprint** (F2) | Varredura real do seu handle em 22 plataformas (GitHub, Reddit, Steam, Telegram, Medium, Patreon…), ao vivo no terminal. Plugins podem adicionar plataformas regionais (Brasil Pack: TabNews → 23). |
| **Self-OSINT dork pack** (F2) | Gera e abre no seu navegador 7 buscas avançadas (Google dorks) para descobrir o que corretores e sites expõem sobre você. Com o Brasil Pack: dorks BR de nome/CPF/telefone somam-se às 7. |
| **Opt-Out Tracker** (F3) | Catálogo curado de **37 corretores de dados reais** (Spokeo, BeenVerified, Whitepages, Radaris, MyLife, Truecaller, ZoomInfo, Apollo, Google "Results about you"…) com URL real de opt-out, dificuldade, verificação exigida e tempo médio. Você controla o status de cada um: exposto → solicitado → removido. **Plugins regionais** (o Brasil Pack vem instalado) adicionam corretores locais — BR fica com **49 removíveis** no total. |
| **Plugins regionais** | Arquivos `.py` soltos em `plugins/` (projeto) ou `~/.data_shredder/plugins/` (pessoais) que adicionam corretores, plataformas de footprint e dorks de uma região — sem tocar no código. Guia completo: [PLUGINS.md](PLUGINS.md). |
| **Score & relatórios** (F1/F4) | Score de exposição 0–100 calculado dos seus achados reais, ciclo trimestral de re-varredura (como o DeleteMe), relatório Markdown + exportação JSON. |
| **Wipe** (F4) | Apagamento físico de todos os dados locais (perfil, scans, tracker, relatórios) com confirmação. |

## 3. Requisitos

| Requisito | Detalhe |
|---|---|
| Python | **3.10 ou superior** (`python --version` para conferir) |
| Bibliotecas | `textual` (interface) e `httpx` (requisições) — instaladas pelo `requirements.txt` |
| Terminal | Um terminal razoavelmente moderno, com pelo menos **~90 colunas × 28 linhas** |
| Internet | Necessária para os scans e para baixar o catálogo de breaches; o app funciona offline para consultar histórico, tracker e relatórios |
| Chave HIBP | **Opcional** — só para a consulta de breaches por e-mail (ver seção 13) |

## 4. Instalação

### 4.1 Passo a passo recomendado (com ambiente virtual)

```bash
# 1. entre na pasta do projeto
cd data_shredder

# 2. crie e ative um ambiente virtual
python3 -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows (cmd)
# .venv\Scripts\Activate.ps1     # Windows (PowerShell)

# 3. instale as dependências (2 pacotes, sem dependências pesadas)
pip install -r requirements.txt

# 4. rode o app
python run.py
```

### 4.2 Sem ambiente virtual

Se preferir instalar direto no Python do sistema:

```bash
cd data_shredder
pip install -r requirements.txt
python run.py
```

### 4.3 Outras formas de iniciar

```bash
python -m shredder       # equivalente a python run.py
```

### 4.4 Verificação rápida

Se tudo estiver certo, o terminal abre a interface **DATA SHREDDER** com o
assistente de perfil na primeira execução (ver seção 5). Para testar sem instalar
nada além das dependências:

```bash
python - <<'PY'
from shredder import brokers, checks
print("brokers:", len(brokers.BROKERS), "| plataformas:", len(checks.PLATFORMS))
PY
# saída esperada: brokers: 49 | plataformas: 23   (37+12 BR · 22+1 BR com o Brasil Pack ativo)
# sem nenhum plugin na pasta:                    brokers: 37 | plataformas: 22
```

## 5. Primeira execução — o assistente de perfil

Na primeira execução (ou depois de um wipe), o app abre o modal
**"Set up your privacy profile"**. Ele também pode ser reaberto a qualquer momento
com a tecla **E** no dashboard ou o botão **Edit profile [E]**.

> Tudo o que você digitar aqui fica **apenas no seu arquivo local**
> (`~/.data_shredder.json`). Nada é enviado para "a nuvem do app" — ele não tem uma.

| Campo | Obrigatório? | Para que serve |
|---|---|---|
| **Full name** | não | Dorks de busca (nome + cidade, nome em sites de people-search) |
| **Email address** | **sim** (validado) | Consulta de breaches no HaveIBeenPwned; dorks de e-mail |
| **Phone** (com código do país) | não | Dorks de busca por telefone |
| **CPF** | não | Dorks BR do Brasil Pack (nome+CPF, CPF em vazamentos); fica só no arquivo local |
| **City** | não | Refina o dork "nome + cidade" |
| **State / region** | não | Aparece no relatório (localização) |
| **Username / handle** | não | Varredura de footprint nas 22 plataformas |
| **HIBP API key** | não | Só é usada para a consulta de breaches (seção 13) |

Regras do formulário:

- o e-mail precisa ser válido (formato `x@y.z`); senão, o app avisa e não salva;
- **Save profile** grava e fecha; **Cancel** (ou **Esc**) fecha sem salvar;
- os campos vêm preenchidos com os valores atuais ao reeditar o perfil.

## 6. Visão geral da interface

O app é um shell de **4 abas** com tema claro (azul corporativo, estilo "clean minimal"):

```
┌──────────────────────────────────────────────────────────────┐
│ DATA SHREDDER          local-first personal data removal …   │  ← cabeçalho + relógio
├──────────────────────────────────────────────────────────────┤
│  Dashboard  │  Live Scan  │  Opt-Out Tracker  │  Reports     │  ← abas (F1–F4)
├──────────────────────────────────────────────────────────────┤
│                                                              │
│              conteúdo da aba ativa                           │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│ F1 Dashboard · F2 Live Scan · F3 Opt-Out Tracker · F4 …  Q   │  ← rodapé de atalhos
└──────────────────────────────────────────────────────────────┘
```

- **F1–F4** trocam de aba a partir de qualquer lugar (inclusive de dentro dos modais, não);
- o rodapé sempre mostra os atalhos disponíveis no contexto atual;
- **Ctrl+P** abre a paleta de comandos do Textual (permite, por exemplo, trocar o tema
  para escuro durante a sessão);
- a versão instalada pode ser conferida com `python -c "import shredder; print(shredder.__version__)"`.

## 7. F1 — Dashboard

![Dashboard](screenshots/1-dashboard.svg)

Painel de visão geral, montado a partir dos seus dados locais de scan e tracker.

| Card / elemento | O que mostra |
|---|---|
| **PROFILE** | Nome, e-mail, localização, handle e se a chave HIBP está configurada. Botão **Edit profile [E]**. |
| **EXPOSURE RISK** | Score atual **0–100** com faixa (Low / Moderate / High / Critical), barra visual e a decomposição por componentes (breaches / passwords / footprint / brokers). |
| **BREACHES** | Quantos vazamentos o seu e-mail aparece (última consulta HIBP). Verde quando zero, vermelho quando > 0. |
| **PASSWORDS EXPOSED** | Quantas senhas testadas aparecem em corpora de vazamentos ("X / Y tested"). |
| **PLATFORMS FOUND** | Em quantas das plataformas verificadas o seu handle tem perfil público. |
| **OPT-OUTS DONE** | Quantos dos 37 corretores foram marcados como **Removed**. |
| **BREACH CATALOG — HAVEIBEENPWNED** | Estatísticas do catálogo público (quantidade de breaches, ~contas afetadas, breach mais recente). Baixado em segundo plano na abertura, com cache de 24 h. |
| **QUARTERLY RE-SCAN** | Data do último scan, data do próximo re-scan (90 dias) e contagem regressiva — ou aviso **OVERDUE** quando atrasado. |
| **RECENT ACTIVITY** | Últimos 10 eventos (perfil criado/editado, scans, mudanças de status no tracker, relatórios gerados). |
| Botões inferiores | **Run full scan [F2]**, **Opt-out tracker [F3]**, **New report [F4]** — atalhos de navegação. |

## 8. F2 — Live Scan

![Live Scan](screenshots/2-scan.svg)

É aqui que as verificações reais acontecem. Você escolhe o que rodar, aperta
**Run scan** e acompanha o output ao vivo.

### 8.1 As quatro verificações

| # | Verificação | O que faz | Pré-requisitos | O que envia para a rede |
|---|---|---|---|---|
| 1 | **Breach exposure** | Consulta todos os vazamentos onde seu e-mail aparece, com data, nº de contas e tipos de dados expostos | e-mail no perfil **+ chave HIBP** (seção 13) | seu e-mail + sua chave → `haveibeenpwned.com` |
| 2 | **Password exposure** | Verifica se a senha digitada já apareceu em vazamentos conhecidos (e quantas vezes) | digitar uma senha no campo abaixo das opções | 5 primeiros caracteres do hash SHA-1 → `api.pwnedpasswords.com` |
| 3 | **Username footprint** | Sonda 22 plataformas atrás de perfis públicos com o seu handle | username no perfil | URLs públicas de perfil (ex.: `github.com/seu-handle`) → cada plataforma |
| 4 | **Self-OSINT dork pack** | Abre no seu navegador 7 buscas avançadas para achar exposições | pelo menos nome, e-mail, telefone ou username no perfil | nada (as buscas abrem no **seu** navegador) |

Comportamento quando falta pré-requisito: a etapa é **pulada com aviso** (por exemplo,
sem chave HIBP a etapa 1 loga "Skipped — no HIBP API key…") — o resto do scan roda
normalmente.

### 8.2 Detalhes técnicos das verificações

**Breach exposure** — usa a API v3 `GET /breachedaccount/{email}`. Erros comuns são
tratados com mensagens específicas: chave rejeitada (401/402/403), rate limit (429)
e falha de rede. Conta limpa = HTTP 404 = "No breaches found".

**Password exposure (k-anonymity)** — a senha é hasheada localmente com SHA-1; apenas
o **prefixo de 5 caracteres** do hash é enviado. O servidor responde com todos os
sufixos daquele prefixo (centenas) e a comparação acontece na sua máquina. Nem a
senha, nem o hash completo, nem o resultado saem do arquivo local — só a data, o
booleano e a contagem são gravados.

**Username footprint** — cada plataforma responde: `FOUND` (perfil público existe),
silêncio (não existe) ou `ERROR` (bloqueio/limite — comum em IPs de datacenter).
Heurística estilo Sherlock: 404 → não encontrado; 200 com marcador de erro → não
encontrado; 200 sem marcador → encontrado; 403/429/5xx → error. Resultado: mapa
`plataforma → {found, url}` salvo localmente.

**Dork pack** — abre as 7 consultas da seção 19 no navegador padrão, uma a uma.
Revise os resultados manualmente e marque o que achar no tracker (F3).

### 8.3 Controles da tela

| Controle | Função |
|---|---|
| Switches (4) | Liga/desliga cada verificação para o próximo scan |
| **Password to test** | Campo mascarado; nunca é armazenado nem logado; limpo após o scan |
| **Run scan** | Executa as verificações selecionadas |
| **Cancel** | Cancela o scan em andamento |
| **Clear log** | Limpa o output ao vivo |
| Barra de progresso | Avança por etapa concluída (e por plataforma, no footprint) |
| **LIVE OUTPUT** | Log em streaming com resultados em tempo real |
| **SUMMARY** | Resumo do último scan: breaches, senha, footprint, dorks e score de risco |

**O que é salvo após um scan:** um registro de scan (com breaches encontrados,
resultado da senha, contagem do footprint, dorks abertos e score pós-scan), o mapa
de footprint atualizado, o histórico de verificações de senha e o score recalculado.

## 9. F3 — Opt-Out Tracker

![Opt-Out Tracker](screenshots/3-brokers.svg)

O coração do fluxo de remoção: os **37 corretores reais** (seção 17) numa tabela
com filtro por categoria e status.

### 9.1 A tabela

Colunas: **Broker · Category · Status · Difficulty · Verification · Est. time · Region**

- **Difficulty** — dificuldade esperada do opt-out (Easy / Medium / Hard);
- **Verification** — o que o corretor exige para confirmar (email link, phone code, form…);
- **Est. time** — tempo típico de processamento;
- **Region** — US (indústria concentrada lá) ou Global.

### 9.2 Filtros

Dois dropdowns acima da tabela: **categoria** (People search, Background check,
Public records, Phone directory, Address & property, B2B / professional,
Search engine) e **status** (Pending, Exposed, Requested, Removed, Reappeared,
Clear). A linha de progresso mostra o resumo global:
`X/37 removed · Y exposures open · Z requested · W unchecked · N shown`.

### 9.3 Ciclo de vida de um corretor

```
pending ──e──▶ exposed ──o──▶ (página de opt-out abre no navegador)
   │              │                        │
   │              │                   você envia o formulário
   │              ▼                        │
   │          requested ◀──r───────────────┘
   │              │
   │          perfil some?
   │            │        │
   │           ▼ sim     ▼ não (ainda listado)
   │        removed      (continue como requested / reabra)
   │            │
   │            ▼ voltou a aparecer? (re-importação é comum)
   │        reappeared ◀──b──── você observa o retorno
   │            │
   │            └──▶ solicite de novo (o → r) ──▶ removed …
   │
   └──c──▶ clear (você procurou e não achou nada exposto)
```

### 9.4 Teclas na tabela (precisa de foco — clique ou navegue até ela)

| Tecla | Ação |
|---|---|
| **o** ou **Enter** | Abre a página de opt-out do corretor no navegador |
| **e** | Marca **Exposed** (seus dados estão lá) |
| **r** | Marca **Requested** (opt-out enviado, aguardando) |
| **d** | Marca **Removed** (perfil confirmadamente removido) |
| **b** | Marca **Reappeared** (perfil removido que voltou a aparecer) |
| **c** | Marca **Clear** (procurou, nada encontrado) — oculta |
| **p** | Reseta para **Pending** — oculto |

Cada mudança de status: grava histórico com timestamp, recalcula o score de risco,
salva e registra no activity log. O botão **Open selected opt-out** faz o mesmo que **o**.

Se não houver navegador no ambiente, o app mostra a URL para copiar.

## 10. F4 — Reports

![Reports](screenshots/4-reports.svg)

### 10.1 Quarterly re-scan

Card com a data do último scan, a data do próximo re-scan (90 dias — o mesmo ciclo
do DeleteMe), contagem regressiva e aviso **OVERDUE** quando atrasado. Corretores
re-importam dados constantemente; o re-scan trimestral é o que pega perfis que
"voltaram".

### 10.2 Scan history

Tabela das últimas 20 varreduras: quando, achados (breaches / senha / footprint /
dorks) e o score de risco logo após cada scan.

### 10.3 Export

| Botão | O que gera | Onde salva |
|---|---|---|
| **Generate Markdown report** | Relatório completo (seção 20) com prévia na tela | `~/.data_shredder/reports/report-AAAAMMDD-HHMMSS.md` |
| **Export state (JSON)** | Cópia integral do estado local (perfil incluído) | `~/.data_shredder/reports/state-export-AAAAMMDD-HHMMSS.json` |

### 10.4 Danger zone — Wipe all local data

Apaga **fisicamente** (não só "esquece"): o arquivo de estado `~/.data_shredder.json`
e a pasta `~/.data_shredder/` com todos os relatórios e exportações. Um modal pede
confirmação (**Yes, delete everything** / **No, keep my data**). Sem undo — exporte
o JSON antes se quiser guardar histórico.

## 11. Fluxo de trabalho recomendado (o ciclo trimestral)

1. **Crie o perfil** (wizard da primeira execução) com nome, e-mail, telefone,
   cidade e handle — e a chave HIBP se você tiver.
2. **Rode um scan completo** (F2 → Run scan). Isso estabelece a linha de base:
   breaches, senha, footprint e score.
3. **Revise os dorks** que abriram no navegador. Cada resultado que mostrar seus
   dados num corretor vira um **Exposed** no tracker (F3, tecla **e**).
4. **Ataque os fáceis primeiro** — o relatório e as recomendações destacam os
   corretores com dificuldade *Easy*. Tecla **o** abre a página de opt-out;
   envie o formulário e marque **Requested** (**r**).
5. **Confirme as remoções** depois do tempo estimado (a coluna *Est. time* diz
   quanto esperar). Perfil sumiu → **Removed** (**d**). Ainda lá → reabra e insista.
6. **Gere o relatório** (F4) e acompanhe o score caindo.
7. **A cada ~90 dias**, o dashboard avisa: re-varra (passo 2) e re-conference os
   corretores marcados como removed — quando um voltar, marque **Reappeared** e
   solicite de novo. É o mesmo ciclo que os serviços pagos executam.

## 12. Atalhos de teclado (completos)

### Globais (em qualquer aba)

| Tecla | Ação |
|---|---|
| **F1** | Aba Dashboard |
| **F2** | Aba Live Scan |
| **F3** | Aba Opt-Out Tracker |
| **F4** | Aba Reports |
| **Q** | Sair (salva o estado antes) |
| **Ctrl+P** | Paleta de comandos do Textual (trocar tema etc.) |
| **Tab / Shift+Tab** | Navegar entre widgets (padrão do Textual) |

### Por contexto

| Contexto | Tecla | Ação |
|---|---|---|
| Dashboard | **E** | Abrir o assistente de perfil (edit) |
| Tabela do tracker (focada) | **↑ / ↓** | Mover a seleção de corretor |
| Tabela do tracker (focada) | **o** / **Enter** | Abrir página de opt-out no navegador |
| Tabela do tracker (focada) | **e** | Marcar Exposed |
| Tabela do tracker (focada) | **r** | Marcar Requested |
| Tabela do tracker (focada) | **d** | Marcar Removed |
| Tabela do tracker (focada) | **b** | Marcar Reappeared (perfil removido que voltou) |
| Tabela do tracker (focada) | **c** | Marcar Clear *(oculto)* |
| Tabela do tracker (focada) | **p** | Resetar para Pending *(oculto)* |
| Wizard / diálogos | **Esc** | Cancelar e fechar |
| Rodapé | **cliques** | Todos os botões também são clicáveis |

## 13. A chave do HaveIBeenPwned

A consulta por conta (`/breachedaccount`) exige uma **chave de API paga** porque o
HIBP cobra por requisição para se sustentar (o catálogo completo de breaches e o
Pwned Passwords seguem gratuitos e não exigem chave).

| Item | Detalhe |
|---|---|
| Onde comprar | <https://haveibeenpwned.com/API/Key> |
| Preço típico | ~US$ 3,50/mês |
| Limite | 10 requisições/minuto |
| Onde colar | Wizard do perfil (tecla **E** no dashboard) → campo **HIBP API key** |
| Sem a chave | A etapa 1 do scan é pulada com aviso; **todo o resto funciona normalmente** |

Erros relacionados: *"HIBP rejected the key"* (chave inválida ou assinatura
inativa) e *"Rate limited"* (aguarde um minuto — plano de 10 RPM).

## 14. Onde seus dados ficam

| O quê | Onde |
|---|---|
| Estado completo (perfil, tracker, scans, footprint, score, activity) | `~/.data_shredder.json` — **um único arquivo** JSON legível |
| Relatórios e exportações | `~/.data_shredder/reports/` |
| Diretório base alternativo | defina a variável de ambiente `DATA_SHREDDER_HOME` (ex.: pen drive ou pasta criptografada) |
| Senhas | **nunca salvas** — nem no estado, nem em log; só `{data, exposta?, vezes vista}` |
| Remoção | botão **Wipe all local data** (F4) apaga arquivo + pasta de relatórios fisicamente |

Estrutura do arquivo de estado (para backup/inspeção manual):

```jsonc
{
  "version": 2,
  "profile":  { "name": "…", "email": "…", "phone": "…", "city": "…", "region": "…", "username": "…" },
  "settings": { "hibp_api_key": "…" },
  "brokers":  { "spokeo": { "status": "removed", "updated": "…", "history": [ … ] } },
  "scans":    [ { "ts": "…", "breaches": [ … ], "password_exposed": false, "footprint_found": 5, … } ],
  "password_checks": [ { "ts": "…", "exposed": true, "count": 6421042 } ],
  "footprint":  { "GitHub": { "found": true, "url": "https://github.com/…", "ts": "…" } },
  "hibp_catalog": { "total": 1047, "accounts": 17846550965, "latest": { … }, "fetched": "…" },
  "activity":  [ { "ts": "…", "text": "Scan completed — …" } ],
  "last_scan": "2026-10-26T19:40:00+00:00",
  "risk":      { "score": 29, "band": "Moderate", "components": { … } }
}
```

Limites de retenção embutidos: 25 scans, 25 checagens de senha, 200 eventos de
atividade, 20 transições de status por corretor — o arquivo nunca cresce sem controle.

## 15. Privacidade — o que exatamente sai da sua máquina

| Verificação | Dado transmitido | Para quem |
|---|---|---|
| Catálogo de breaches | nada seu (download público) | haveibeenpwned.com |
| Consulta por e-mail | seu e-mail + sua chave de API | haveibeenpwned.com |
| Senha (k-anonymity) | 5 primeiros caracteres do hash SHA-1 | api.pwnedpasswords.com |
| Footprint | URLs públicas de perfil (ex.: `github.com/seu-handle`) | cada plataforma sondada |
| Dorks | nada (abrem no **seu** navegador) | google.com (você buscando) |
| Perfil, tracker, relatórios, score | **nada** — tudo local | — |

O app não tem telemetria, analytics, atualização automática nem endpoint próprio.
Todas as chamadas de rede estão visíveis e auditáveis num único arquivo:
`shredder/checks.py`.

## 16. Como o score de risco é calculado

O score (0–100) soma quatro componentes, cada uma com teto próprio:

| Componente | Regra | Teto |
|---|---|---|
| **Breaches** | 8 pts pelo primeiro vazamento + 4 pts por vazamento adicional, +6 pts se algum expôs dados sensíveis (senhas, cartões, SSN, contas bancárias…) | 36+6 = 42 |
| **Passwords** | 12 pts por senha testada que apareceu em corpora de vazamentos | 24 |
| **Footprint** | 2 pts por plataforma onde o handle está público | 20 |
| **Brokers** | 5 pts por corretor com status Exposed ou Reappeared | 20 |

Faixas: **0–20 Low** (verde) · **21–45 Moderate** (âmbar) · **46–70 High**
(laranja) · **71–100 Critical** (vermelho).

Exemplo real de composição: 2 breaches (um com senhas) = 12+6 = 18; 1 senha exposta
= 12; 3 plataformas com perfil público = 6; 2 corretores expostos = 10 →
**46/100 — High**. Marcar os dois corretores como removed derruba o score para 36
(Moderate). É assim que você vê o app "premiando" o trabalho de opt-out.

## 17. Catálogo dos corretores de dados

São **37 corretores no core** + os que os plugins ativos adicionarem. Com o
Brasil Pack ativo: **49 no total** — os 37 abaixo + 12 BR (seção 26.3).

Como ler: **Difficulty** (dificuldade do opt-out) · **Verification** (o que exigem)
· **Est. time** (tempo típico). URLs mudam com o tempo; entradas apontando para a
página de privacidade devem ser seguidas até o formulário atual de opt-out /
"do not sell".

### People search (14)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| Spokeo | Easy | Email link | 1-3 dias | <https://www.spokeo.com/optout> |
| TruePeopleSearch | Easy | Email link | 24-48h | <https://www.truepeoplesearch.com/removal> |
| FastPeopleSearch | Easy | Email link | 1-3 dias | <https://www.fastpeoplesearch.com/removal> |
| Whitepages | Medium | Phone code | 1-2 dias | <https://www.whitepages.com/suppression-requests> |
| Radaris | Medium | Account + email | 7-14 dias | <https://radaris.com/pg/o/remove> |
| MyLife | Hard | Email (may need ID) | 7-30 dias | <https://www.mylife.com/ccpa> |
| PeopleFinders | Easy | Email link | 3-7 dias | <https://www.peoplefinders.com/opt-out> |
| That'sThem | Easy | Email link | 1-7 dias | <https://thatsthem.com/opt-out> |
| Nuwber | Easy | Email link | 3-10 dias | <https://nuwber.com/removal/link> |
| PeekYou | Easy | Email link | 2-15 dias | <https://www.peekyou.com/optout/> |
| SearchPeopleFREE | Easy | Email link | 3-7 dias | <https://www.searchpeoplefree.com/opt-out/> |
| UnMask | Easy | Email link | 3-7 dias | <https://unmask.com/opt-out> |
| Veripages | Easy | Email link | 3-7 dias | <https://veripages.com/opt-out> |
| Addresses.com | Medium | Email link | 7-14 dias | <https://www.addresses.com/optout.php> |

### Background check (9)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| BeenVerified | Easy | Email link | 2-7 dias | <https://www.beenverified.com/app/optout/search> |
| TruthFinder | Medium | Email / phone | 7-10 dias | <https://www.truthfinder.com/opt-out/> |
| Intelius | Medium | Email link | 7-10 dias | <https://www.intelius.com/opt-out/> |
| Instant Checkmate | Medium | Email link | 3-7 dias | <https://www.instantcheckmate.com/opt-out/> |
| PeopleLooker | Easy | Email link | 3-7 dias | <https://www.peoplelooker.com/opt-out/> |
| US Search | Medium | Email link | 3-7 dias | <https://www.ussearch.com/opt-out/> |
| CheckPeople | Medium | Email link | ~7 dias | <https://checkpeople.com/opt-out> |
| FastBackgroundCheck | Easy | Email link | 2-4 semanas | <https://www.fastbackgroundcheck.com/opt-out> |
| InfoTracer | Medium | Email link | 7-10 dias | <https://infotracer.com/optout/> |

### Public records (1)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| StateRecords.org | Easy | Email link | 7-14 dias | <https://www.staterecords.org/removal> |

### Phone directory (3)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| Truecaller | Easy | Phone / in-app | ~24h | <https://www.truecaller.com/unlisting> |
| SpyDialer | Easy | Email link | 1-5 dias | <https://www.spydialer.com/optout.aspx> |
| National Cellular Directory | Medium | Email to support | ~30 dias | <https://www.nationalcellulardirectory.com/privacy-policy/> |

### Address & property (3)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| ClustrMaps | Easy | Email link | 2-7 dias | <https://clustrmaps.com/removal> |
| NeighborWho | Easy | Email link | 3-7 dias | <https://www.neighborwho.com/opt-out/> |
| PropertyShark | Medium | Form | ~30 dias | <https://www.propertyshark.com/privacy/> |

### B2B / professional (5)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| ZoomInfo | Medium | Form + email | ~30 dias | <https://www.zoominfo.com/privacy> |
| Apollo.io | Medium | Form | ~30 dias | <https://www.apollo.io/privacy> |
| Lusha | Medium | Form | ~30 dias | <https://www.lusha.com/privacy-policy/> |
| PeopleSmart | Medium | Form (CCPA) | ~30 dias | <https://www.peoplesmart.com/privacy> |
| RocketReach | Hard | Email to support | ~30 dias | <https://rocketreach.co/privacy> |

### Search engine (2)

| Corretor | Difficulty | Verification | Est. time | Opt-out |
|---|---|---|---|---|
| Google "Results about you" | Easy | Google account | dias-semanas | <https://support.google.com/websearch/answer/12719076> |
| Microsoft / Bing privacy | Medium | Form | ~30 dias | <https://privacy.microsoft.com> |

Dicas por corretor (o que fazer em cada página) aparecem como notificação ao
abrir o opt-out com **o**, e o campo `notes` de cada entrada pode ser conferido em
`shredder/brokers.py`.

## 18. As 22 plataformas do footprint scan

GitHub · GitLab · Reddit · Hacker News · Medium · Dev.to · CodePen · Keybase ·
Steam · Tumblr · SoundCloud · Bandcamp · Pinterest · Behance · Dribbble · Telegram ·
Vimeo · Flickr · SlideShare · About.me · Goodreads · Patreon

Cada plataforma é sondada com uma URL pública de perfil (`github.com/{handle}`,
`t.me/{handle}` etc.). Plataformas que retornam 200 mesmo sem perfil (Steam, Tumblr,
Telegram…) usam marcadores de texto no corpo da resposta para distinguir
"existe" de "não existe".

## 19. As consultas do dork pack

Geradas a partir do seu perfil e abertas no navegador:

| Consulta | Requer no perfil | Busca |
|---|---|---|
| Name + city (exact match) | nome (+ cidade refina) | `"Nome" "Cidade"` |
| Name across people-search sites | nome | `"Nome" (site:truepeoplesearch.com OR site:spokeo.com OR …)` — 10 sites |
| Name in exposed documents | nome | `"Nome" (filetype:pdf OR filetype:doc OR filetype:docx OR filetype:xlsx)` |
| Email address | e-mail | `"email@exemplo.com"` |
| Email near leak keywords | e-mail | `"email@exemplo.com" (password OR dump OR leak)` |
| Phone number | telefone | `"+55 …"` |
| Username / handle | username | `"handle"` |

**Dorks do Brasil Pack** (adicionados quando os campos existem no perfil):
BR · Nome (+ cidade) · BR · Nome em sites de consulta (escavador/jusbrasil/
consultasdtr/telelistas) · BR · Nome com CPF em documentos · BR · CPF em
vazamentos/documentos · BR · Telefone em sites de consulta reversa
(tellows/qualempresameligou). O campo **CPF** do wizard alimenta os dois dorks
de CPF (e nada mais — fica só no seu arquivo local).

Os 10 sites de people-search sondados pelo dork: truepeoplesearch.com,
fastpeoplesearch.com, spokeo.com, radaris.com, beenverified.com, thatsthem.com,
nuwber.com, whitepages.com, intelius.com, mylife.com — **+ 6 sites BR do
Brasil Pack**: escavador.com, jusbrasil.com.br, consultasdtr.com.br,
telelistas.net, tellows.com.br, qualempresameligou.com.br.

## 20. Exemplo de relatório

Trecho de um `report-*.md` real gerado pelo app (e-mails são mascarados no relatório):

```markdown
# Data Shredder — Privacy Report

*Generated 2026-10-26 19:40 · all data collected locally*

## Profile
- Name: Jane Doe
- Email: ja********@example.com
- Location: Springfield, IL
- Username: janedoe

## Exposure risk
**46/100 — High**

| Component | Points |
|---|---|
| Breach exposure | 18 |
| Password exposure | 12 |
| Digital footprint | 6 |
| Open broker exposures | 10 |

## Breach exposure (HaveIBeenPwned)
| Breach | Date | Accounts | Data exposed |
|---|---|---|---|
| Example1 | 2020-01-01 | 1,000 | Email addresses, Passwords |

## Data broker opt-out tracker
**1/37 removed** · 2 exposures open · 1 requested · 33 pending

| Status | Broker | Category | Opt-out |
|---|---|---|---|
| EXPOSED | Spokeo | People search | [open opt-out](https://www.spokeo.com/optout) |

## Recommendations
- Passwords were exposed in: Example1. Change those credentials now …
- 2 data-broker exposure(s) are still open — submit their opt-outs …

## Next quarterly re-scan
Last scan 2026-10-26 · next re-scan due **2027-01-24** (90 days).
```

## 21. FAQ

**É gratuito?**
Sim, 100%. A única coisa paga é a chave da API do HaveIBeenPwned (~US$ 3,50/mês),
que é opcional e vendida pelo HIBP, não por nós.

**Alguém vê meus dados?**
Não há servidor, conta nem telemetria. O app só conversa com os serviços públicos
das verificações que você rodar (seção 15).

**A senha que eu testar é enviada?**
Não. O app envia apenas 5 caracteres do hash SHA-1 (k-anonymity); a comparação
final acontece na sua máquina. A senha não é salva nem logada.

**Funciona fora dos EUA?**
Breaches, senha, footprint e dorks funcionam globalmente. O catálogo de corretores
foca nos EUA (onde a indústria está concentrada) + itens globais (Truecaller,
ZoomInfo, Apollo, Google, Microsoft) — **e agora também o Brasil**: o Brasil Pack
adiciona 12 removíveis BR (Escavador, Jusbrasil, TeleListas, tellows, Anatel…),
dorks de nome/CPF/telefone e a plataforma TabNews. Outras regiões: escreva um
plugin (seção 26 + [PLUGINS.md](PLUGINS.md)).

**Por que os opt-outs não são automáticos?**
Cada corretor exige e-mail de confirmação, código SMS, CAPTCHA ou documento —
exatamente o trabalho humano que os serviços pagos cobram para fazer por você.
Automatizar isso quebraria com frequência e poderia validar dados errados.

**Meu perfil foi removido e voltou!**
Normal — corretores re-importam dados de fontes públicas. Quando um perfil
removido reaparecer, marque-o como **Reappeared** com a tecla **b**, solicite o
opt-out de novo (**o** → **r**) e reconfirme depois (**d**). O ciclo trimestral
existe para capturar exatamente isso.

**Posso usar em mais de uma pessoa/máquina?**
O perfil é único por arquivo de estado. Para outra pessoa, use
`DATA_SHREDDER_HOME=/caminho/da/pessoa python run.py` — cada pasta vira um
"perfil" independente.

**Como adiciono um corretor novo?**
Pelo **plugin** (recomendado, sem tocar no core): crie um arquivo em
`plugins/` ou `~/.data_shredder/plugins/` com uma lista `BROKERS` seguindo o
modelo de `plugins/brasil.py` (seção 26 e [PLUGINS.md](PLUGINS.md)) — a tabela,
os filtros e o relatório o pegam automaticamente. Direto no core: edite
`shredder/brokers.py` (lista `BROKERS`) com id, name, category, region,
optout_url, difficulty, verification, days, notes.

**Como faço backup?**
Exporte o JSON (F4) ou copie `~/.data_shredder.json`. Restaurar = colar o arquivo
de volta no lugar.

**O app abre o navegador errado / não abre.**
Ele usa o navegador padrão do sistema (`webbrowser`). Se não houver nenhum no
ambiente (servidor headless), a URL é exibida para copiar.

**Mudei de e-mail/telefone. Como refaço tudo?**
Tecla **E**, atualize o perfil, rode um novo scan. O histórico anterior continua
disponível; se quiser zerar, use o wipe.

## 22. Solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| "HIBP rejected the API key" | chave inválida/cancelada | Confira a chave em <https://haveibeenpwned.com/API/Key> e recole-a no perfil (E) |
| "Rate limited — try again in a minute" | limite de 10 req/min do HIBP | Aguarde ~1 minuto e rode a etapa de novo |
| "Skipped — no HIBP API key" | etapa 1 sem chave | Compre a chave (seção 13) ou ignore: as demais etapas funcionam |
| `ERROR … (HTTP 403/429)` no footprint | IP de datacenter/VPN bloqueado pela plataforma | Rode de uma conexão residencial; o resultado `ERROR` é tratado e não corrompe o scan |
| "No browser available — copy this URL" | ambiente sem navegador padrão | Copie a URL exibida e abra manualmente |
| Catálogo mostra "unavailable (offline)" | sem internet na abertura | Volte ao dashboard depois de reconectar; o cache de 24 h é usado quando válido |
| Estado "perdido" / app começou do zero | arquivo JSON corrompido ou apagado | O app nunca quebra por isso, mas não recupera o que não existe: restaure do export JSON |
| Interface deformada / cortada | terminal pequeno | Use ao menos ~90×28; aumente a janela ou a fonte |
| `ModuleNotFoundError: textual` | dependências não instaladas no ambiente ativo | `pip install -r requirements.txt` no ambiente certo (ative o `.venv`) |
| `python run.py` não faz nada | executado fora da pasta do projeto | `cd data_shredder` antes (o `run.py` precisa da pasta `shredder/` ao lado) |

## 23. Limitações honestas

- **Opt-outs são manuais assistidos.** O DeleteMe tem robôs + pessoas enviando
  solicitações por você; isso é o que você paga. O Data Shredder dá o mapa (URLs
  reais, ordem de dificuldade, verificação exigida), abre as páginas e guarda o
  histórico — mas o clique final é seu. É o mesmo modelo de listas públicas como a
  *Big Ass Data Broker Opt-Out List*, com rastreamento embutido.
- O catálogo foca nos **EUA** + itens globais; URLs de opt-out mudam com o tempo.
- Sites bloqueiam IPs de datacenter: algumas plataformas podem dar `ERROR` no
  footprint. Em conexão residencial o resultado é bem melhor.
- O footprint usa heurísticas HTTP (404/200 + marcadores); sites que mudam
  comportamento podem gerar falso-positivo/negativo pontual.
- Nada aqui é aconselhamento jurídico; direitos CCPA/GDPR/LGPD variam por jurisdição.

## 24. Estrutura do projeto

```
data_shredder/
├── run.py                  # ponto de entrada (python run.py)
├── requirements.txt        # textual, httpx
├── README.md              # este documento
├── PLUGINS.md             # guia completo de plugins (como criar, API, contrato)
├── screenshots/            # capturas SVG de cada tela
├── plugins/               # plugins regionais do projeto (brasil.py vem instalado)
└── shredder/               # pacote único e plano — 10 arquivos
    ├── __init__.py         # versão
    ├── __main__.py         # suporte a `python -m shredder`
    ├── app.py              # shell: abas, tema, wizard (com CPF), confirmação, worker do catálogo
    ├── shredder.tcss       # folha de estilos (visual claro, azul corporativo)
    ├── plugins.py          # loader de plugins: pastas, validação, mesclagem (ACTIVE/ERRORS)
    ├── state.py            # persistência: ~/.data_shredder.json (load/save/wipe)
    ├── brokers.py          # dados: 37 corretores reais + status + merge de plugins
    ├── checks.py           # as ÚNICAS chamadas de rede (HIBP, senha, footprint, dorks) + plugins
    ├── scoring.py          # score de risco, agenda trimestral, recomendações, relatório
    └── screens.py          # os 4 painéis: Dashboard, Scan, Tracker (linha de plugins), Reports
```

Arquitetura em uma frase: **`state.py` guarda, `checks.py` pergunta à internet,
`scoring.py` interpreta, `screens.py` mostra, `app.py` costura.** Dependências
unidirecionais (dados ← serviços ← interface), sem ciclos.

## 25. Licença

MIT — use, estude, modifique e compartilhe.

## 26. Plugins — consultas de outras regiões (Brasil etc.)

> **Guia completo em [PLUGINS.md](PLUGINS.md)** — pastas, contrato de validação,
> API do loader, receita mínima, teste. Aqui fica o essencial.

### 26.1 Como funciona

Um plugin é **um arquivo `.py`** solto em `plugins/` (projeto) ou
`~/.data_shredder/plugins/` (pessoal, sobrevive a updates). Ele pode
adicionar, tudo opcional: **corretores** no tracker, **plataformas** no
footprint, **sites** no dork de people-search e **dorks** próprios (fixos ou
gerados a partir do perfil). Sem plugins, o app fica exatamente como antes
(37 corretores, 22 plataformas, 10 sites de dork).

```python
# ~/.data_shredder/plugins/portugal.py — receita mínima
ID    = "portugal"
LABEL = "Portugal"
BROKERS = [
    dict(id="paginas-amarelas-pt", name="Páginas Amarelas", category="Phone directory",
         region="PT", optout_url="https://…/privacidade", difficulty="Easy",
         verification="Form", days="dias", notes="o que fazer na página"),
]
```

Reinicie o app: o tracker mostra o novo corretor, a linha de plugins no F3
assina `Plugins: Portugal (+1 broker(s))` e o relatório também.

### 26.2 O Brasil Pack (`plugins/brasil.py`) — já vem instalado

| Adiciona | Detalhe |
|---|---|
| **12 corretores/diretórios BR** | Escavador · Jusbrasil · TeleListas · tellows BR · Qual Empresa Me Ligou (Anatel) · Truecaller BR · Não Me Perturbe (Anatel) · Não Me Ligue (Procon-SP) · CNPJ Biz · Casa dos Dados · Google "Results about you" · Fala.br (CGU) — todos com canal de remoção/consulta verificado (LGPD art. 18, VI onde aplicável) |
| **Dorks BR em português** | nome+cidade · nome em sites de consulta BR · nome+CPF em documentos · CPF em vazamentos · telefone reverso (tellows/qualempresameligou) — alimentados pelo novo campo **CPF opcional** do wizard |
| **+6 sites BR** | no dork "name across people-search sites" (escavador, jusbrasil, consultasdtr, telelistas, tellows, qualempresameligou) |
| **1 plataforma BR** | TabNews no footprint scan (AVISO: sites BR costumam dar 403 para IP de datacenter — ERROR é esperado fora de conexão residencial) |

### 26.3 O que muda na prática (com o Brasil Pack ativo)

- Tracker (F3): **49 removíveis** — 37 core + 12 BR com duas categorias novas
  (`Do-not-call list` e `LGPD enforcement`).
- Wizard (E): campo **CPF opcional** — só alimenta os dorks BR, fica no
  arquivo local como o resto do perfil.
- Live Scan (F2): banner do scan anuncia `Plugins: Brasil (+12 broker(s) ·
  1 platform(s))`; footprint sonda 23 plataformas; dork pack abre até 12
  buscas (7 core + 5 BR) quando nome/CPF/telefone existirem.
- Relatório (F4): assinatura `Plugins: Brasil (+12 broker(s) · 1 platform(s))`
  no topo e os 12 removíveis BR na tabela do tracker.

### 26.4 Escrevendo o seu (a resposta curta)

1. Copie `plugins/brasil.py` para `plugins/sua-regiao.py` (ou
   `~/.data_shredder/plugins/`) e edite `ID`/`LABEL`.
2. Troque as entradas `BROKERS` pelas da sua região (**verifique cada URL de
   remoção — nunca invente**), ajuste `DORKS(profile)` e `DORK_SITES`.
3. Teste (PLUGINS.md §9): loader sem `ERRORS`, contadores, dorks por perfil,
   `python run.py`.
4. Desative apagando o arquivo — o app volta ao estado puro sem nenhum
   resíduo de estado.
