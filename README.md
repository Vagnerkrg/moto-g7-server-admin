# 🛰️ Moto G7 Personal Server — Remote Administration & Video Automation Control

![PowerShell](https://img.shields.io/badge/PowerShell-5391FE?logo=powershell&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-0078D6?logo=windows&logoColor=white)
![SSH](https://img.shields.io/badge/SSH-Key%20Auth-black?logo=openssh&logoColor=white)
![Tailscale](https://img.shields.io/badge/Tailscale-Private%20Network-black?logo=tailscale&logoColor=white)
![Android](https://img.shields.io/badge/Android-3DDC84?logo=android&logoColor=white)
![Termux](https://img.shields.io/badge/Termux-000000?logo=gnu-bash&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![TikTok](https://img.shields.io/badge/TikTok-000000?logo=tiktok&logoColor=white)
![Git](https://img.shields.io/badge/Git-F05032?logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?logo=github&logoColor=white)

> Administração remota de um servidor pessoal Android via Tailscale e SSH por chave — e, sobre essa mesma base, orquestração de uma suíte de automação de vídeos com fila por Tiers, monitor de observabilidade e estado persistente.

---

## 📌 Contexto do Projeto

Este repositório nasceu de um objetivo simples: transformar um celular Android antigo (**Moto G7**) em um servidor pessoal, acessível remotamente, sem depender de infraestrutura paga, com caminho de migração futura para Raspberry Pi, mini PC ou VPS sem perder o código já desenvolvido.

A partir dessa base de administração remota, o projeto incorporou uma segunda frente: uma suíte completa de **automação de produção e publicação de vídeos** (Video Automation), com pesquisa de tendências, fila por Tiers, geração de vídeo e publicação no TikTok.

Este repositório — `moto-g7-server-admin` — **não é o servidor em si**. Ele é a ferramenta de administração remota e o painel de controle que roda no Windows/PC, para dois subsistemas distintos que vivem (ou viverão) no Moto G7.

---

## 🧩 Arquitetura Conceitual — Três Frentes Distintas

| | `moto-g7-server-admin` (este repositório) | Video Automation (subsistema já ativo) | `personal-ai-server` (futuro, repositório próprio) |
|---|---|---|---|
| Onde roda o controle | Windows / PC | Windows / PC (controle) + Moto G7 (execução) | — (ainda não criado) |
| Onde roda a execução | — | Moto G7 (`~/video_automation/`) | Moto G7 |
| Função | Administrar o servidor e orquestrar a automação remotamente | Produção e publicação automatizada de vídeos | Ser o servidor genérico (API, agentes, serviços pessoais) |
| Status | ✅ Ativo | ✅ Estrutura funcional, testes em andamento | 🔮 Futuro, não iniciado |

**Importante:** Video Automation e `personal-ai-server` são iniciativas **separadas**, não uma evolução uma da outra. Video Automation já está implementada e integrada a este repositório; `personal-ai-server` continua sendo um projeto futuro e independente, exatamente como planejado originalmente.

---

## 🏗️ Arquitetura Atual — Administração Base

```text
Windows PC
   │
   │  Tailscale (rede privada)
   │
   ├──> SSH :8022  ──> Termux ──> Ubuntu (proot)
   │
   └──> HTTP :8080 ──> FastAPI (protótipo pessoal) ──> SQLite
```

**Lado PC:**
- VS Code
- PowerShell
- Scripts administrativos (`admin.ps1`, `health-check.ps1`)
- Chave SSH privada (`moto_g7_auto`)

**Lado Moto G7:**
- Android
- Termux
- Ubuntu (via proot)
- FastAPI (porta 8080) — protótipo pessoal da Etapa 1, base para o futuro `personal-ai-server`
- SQLite
- Termux:Boot (inicialização automática)

> ⚠️ **Atenção a não confundir:** este FastAPI (porta 8080, rodando **no Moto G7**) é o protótipo de servidor pessoal da Etapa 1. Ele é diferente da API do **MoneyPrinterTurbo**, que também usa a porta 8080, mas roda **no PC Windows**, como parte da Video Automation. São dois serviços distintos, em hosts distintos, que coincidem apenas no número da porta.

## 🏗️ Arquitetura Atual — Video Automation

```text
Windows PC
   │
   │  Tailscale (rede privada)
   │
   └── SSH :8022
         │
         ▼
      Moto G7
         │
         └── Termux
               │
               └── video_automation/
                     ├── bin/
                     ├── pesquisa/
                     ├── state/
                     ├── logs/
                     ├── backup/
                     └── archive/
```

**Princípio central:** Windows controla e monitora a automação; o Moto G7 executa a automação principal (pesquisa, fila, geração de vídeo).

---

## ✅ Etapa 1 — Servidor Local (CONCLUÍDA)

Stack funcionando de ponta a ponta dentro do próprio celular:

- Android + Termux + Ubuntu (proot)
- FastAPI rodando na porta `8080`
- SQLite como banco local
- Termux:Boot configurado — o servidor sobe sozinho após reinicialização do celular
- Acesso local validado anteriormente na rede local, sem publicar endere�os reais

**Descoberta confirmada durante os testes:** o processo do servidor continua rodando dentro do Moto G7/Termux/Ubuntu mesmo quando o terminal `SERVER` do VS Code é fechado. O PC/VS Code **não hospeda** o servidor — ele apenas o acessa. O servidor vive de fato no celular.

---

## ✅ Etapa 2 — Acesso Remoto Privado (CONCLUÍDA)

**Objetivo:** acessar o servidor de qualquer rede, sem abrir portas no roteador, sem expor IP público, mantendo a API privada e permitindo administração remota completa.

### Opções avaliadas

| Opção | Decisão |
|---|---|
| Abrir porta 8080 no roteador | ❌ Rejeitada — insegura |
| Cloudflare Tunnel | ⏸️ Não escolhida nesta fase |
| **Tailscale** | ✅ **Escolhida** |

**Justificativa:** rede privada mesh, simples de configurar, adequada para uso pessoal, não exige exposição pública da API e atende ao objetivo de administração remota segura.

### Estado real — endereços Tailscale

| Dispositivo | Tailscale IP |
|---|---|
| Windows (PC) | `100.XXX.XXX.XXX` |
| Moto G7 | `100.XXX.XXX.XXX` |

> ⚠️ IPs mascarados neste documento por segurança. Endereços Tailscale podem mudar e não devem ser tratados como valores permanentes da arquitetura — sempre confira o IP atual no painel do Tailscale caso a conexão falhe.

### Testes comprovados

| Teste | Comando | Resultado |
|---|---|---|
| Ping via Tailscale | `ping <moto-tailscale-ip>` | 4 enviados / 4 recebidos / 0% perda / ~104 ms |
| Porta SSH aberta | `Test-NetConnection <ip> -Port 8022` | `TcpTestSucceeded = True` |
| Porta FastAPI aberta | `Test-NetConnection <ip> -Port 8080` | `TcpTestSucceeded = True` |
| SSH manual (senha) | `ssh -p 8022 <MOTO_USER>@<ip>` | Autenticado, shell `~ $` confirmado |
| SSH por chave | `ssh -i "$env:USERPROFILE\.ssh\moto_g7_auto" -o IdentitiesOnly=yes -p 8022 <MOTO_USER>@<ip>` | Entrada automática, sem senha, sem passphrase |

> ✅ Conectividade TCP com a porta 8080 validada via Tailscale. A validação de endpoint HTTP da aplicação (Etapa 1) fica registrada como pendente de aprofundamento futuro.

---

## ⚙️ Video Automation

### Fluxo de pesquisa

```text
Pesquisa
   ↓
google_trends / tiktok_trends
   ↓
topic_engine / topic_filter / trend_ranker
   ↓
tier_list.json
   ↓
queue_manager
   ↓
produção
```

### Fila por Tiers

`queue_manager.py` é o componente central da automação. Ele:

- controla tarefas e Tiers;
- controla estados;
- alimenta o monitoramento;
- registra erros;
- gerencia a transição entre etapas;
- atualiza os arquivos de estado;
- aciona a geração de vídeo.

### Persistência de estado

Estado, histórico e pesquisa são deliberadamente separados em arquivos distintos:

| Arquivo | Papel |
|---|---|
| `queue_state.json` | Estado da fila de produção |
| `monitor_state.json` | Estado oficial consumido pelo monitor Windows |
| `history_state.json` | Histórico acumulado |
| `research_state.json` | Estado da pesquisa |
| `tier_list.json` | Lista de prioridades/tópicos |

### Modos de Reset

| Modo | Efeito |
|---|---|
| `operational` | Limpa a execução operacional e preserva o histórico |
| `history` | Limpa apenas o histórico |
| `full` | Reset completo: fila, monitor, histórico, estados da pesquisa e resíduos da sessão |

**FULL RESET = ponto de partida limpo** para uma nova sessão de operação.

---

## 🔄 End-to-End Workflow (Video Automation)

```text
START
  │
  ▼
controle da pipeline
  │
  ▼
Scheduler (Moto G7)
  │
  ▼
pesquisa → tier_list.json
  │
  ▼
queue_manager (Tiers)
  │
  ▼
geração de vídeo (MoneyPrinterTurbo)
  │
  ▼
vídeo pronto
  │
  ▼
Watcher (Windows)
  │
  ▼
fila de publicação
  │
  ▼
Publisher → TikTok
  │
  ▼
confirmação / registro de estado
```

---

## 📁 Estrutura Atual do Projeto (Windows)

```text
C:\Projetos\moto-g7-server-admin\
├── .vscode\
│   └── tasks.json
│
├── ARCHIVE\
│   └── 2026-08-25\
│       ├── fixes\
│       ├── legacy-data\
│       ├── old-monitor-backups\
│       ├── publicacao-logs\
│       └── video_automation_impl_v2\
│
├── BAT\
│   ├── health-check.bat
│   ├── launch-admin.bat
│   ├── monitor.bat
│   ├── Pesquisa-Manual.bat
│   └── pipeline-on-off.bat
│
├── DADOS\
│   └── CONTROL\
│       └── logs\
│
├── scripts\
│   ├── admin.ps1
│   ├── health-check.ps1
│   ├── monitor.ps1
│   └── pipeline-control.ps1
│
├── VIDEO_AUTOMATION\
│   ├── automation_state.json
│   ├── research_state.json
│   ├── CODIGOS\
│   │   ├── MONITOR\
│   │   ├── PESQUISA\
│   │   ├── PIPELINE\
│   │   ├── TIKTOK\
│   │   └── WATCHER\
│   ├── CREDENCIAIS\
│   ├── DADOS\PESQUISA\
│   └── VIDEO_PIPELINE\
│       ├── VIDEO_PRONTO\
│       ├── PUBLICACAO\
│       └── PUBLICADO\
│
├── ESTRUTURA_DO_ADMIN.txt
└── README.md
```

> A pasta `ARCHIVE/2026-08-25/` reúne código, logs e backups de monitor descontinuados durante a reorganização, preservados por rastreabilidade em vez de simplesmente apagados.

---

## 📱 Moto G7 Structure

A raiz operacional da Video Automation no Moto G7 foi reorganizada para `~/video_automation/`:

```text
~/video_automation/
├── ESTRUTURA_DA_SUITE.txt
│
├── bin/
│   ├── gerar_video.py
│   ├── pipeline_reset.py
│   ├── queue_manager.py
│   ├── reset_total.py
│   └── status.py
│
├── pesquisa/
│   ├── ciclo_diario.py
│   ├── research_state.py
│   ├── history/
│   ├── research_schedule.json
│   ├── research_state.json
│   ├── tier_list.json
│   └── top_topics_latest.json
│
├── state/
│   ├── history_state.json
│   ├── monitor_state.json
│   └── queue_state.json
│
├── logs/
│   └── video_automation_manual.log
│
├── backup/
│   └── 2026-08-25/final/
│
└── archive/
    └── 2026-08-25/
```

### Significado de cada camada

- **`bin/`** — execução/controle: fila, criação de vídeo, reset e status.
- **`pesquisa/`** — pesquisa e preparação: ciclo, estado, Tier List, tópicos e histórico.
- **`state/`** — estado operacional: fila, monitor, histórico e contadores.
- **`logs/`** — observabilidade da execução.
- **`backup/`** — cópias controladas de segurança.
- **`archive/`** — histórico e componentes legados.

> Esta estrutura documenta especificamente a Video Automation. O protótipo FastAPI + SQLite da Etapa 1 continua rodando no Moto G7 via Termux:Boot; sua estrutura de diretórios não foi detalhada neste documento por não ter sido reconfirmada durante a reorganização de 25/08.

---

## ⚙️ Componentes de Administração

### `scripts/admin.ps1`

Script central de administração. Conexão configurada com Moto Host, usuário `<MOTO_USER>`, porta SSH `8022`, autenticação via `C:\\Users\\<WINDOWS_USER>\\.ssh\moto_g7_auto`.

```powershell
.\scripts\admin.ps1
```

### `BAT\launch-admin.bat`

Inicia um PowerShell, executa `admin.ps1` e conecta automaticamente ao Moto G7 — sem precisar abrir o VS Code. Também existe um atalho na Área de Trabalho. **Testado e funcionando.**

```text
launch-admin.bat → admin.ps1 → SSH → Tailscale → Moto G7
```

### `scripts/health-check.ps1` / `BAT\health-check.bat`

Testa três camadas em sequência: conectividade Tailscale com o Moto, porta SSH `8022` e porta FastAPI `8080`. **Não executa uma chamada HTTP à API** — a verificação da porta 8080 é apenas de conectividade TCP.

```text
OK - Moto G7 acessivel
OK - SSH disponivel
OK - FastAPI / porta 8080 acessivel
```

Também possui atalho na Área de Trabalho. **Testado e funcionando.**

### `scripts/pipeline-control.ps1` / `BAT\pipeline-on-off.bat`

Controla ON/OFF da pipeline de Video Automation, STATUS, Scheduler, serviços locais e resets operacionais. Menu do BAT:

```text
[1] LIGAR PIPELINE
[2] DESLIGAR PIPELINE
[3] RESETAR MONITOR
[4] SAIR
```

### `BAT\Pesquisa-Manual.bat`

Dispara o ciclo de pesquisa manualmente no Moto G7. Ajustado para iniciar o processo remotamente via SSH, executar em background no Moto G7, fechar automaticamente a janela no Windows e manter a pesquisa em execução independente da sessão local. **Testado e confirmado funcionando.**

### Monitor (`scripts/monitor.ps1` / `BAT\monitor.bat`)

**Somente leitura.** Apresenta status geral, pipeline, Ollama, MoneyPrinter, Watcher, Scheduler, tarefa atual, tema, processo, publicação, filas, erros, horário e atualização.

**Fonte oficial do estado exibido:** `~/video_automation/state/monitor_state.json`, no Moto G7.

O monitor **não inicia processos, não para processos e não altera estado** — apenas consulta e exibe.

---

## 🖥️ Atalhos da Área de Trabalho

| Atalho | Função | Status |
|---|---|---|
| `MOTO G7 - ADMIN` | Conecta diretamente ao Moto via SSH/Tailscale | ✅ Testado |
| `MOTO G7 - HEALTH CHECK` | Verifica Tailscale + SSH + FastAPI | ✅ Testado |
| `CONTROL ON/OFF PIPELINE` | Liga/desliga a pipeline de Video Automation | ✅ Testado |
| `MONITORAMENTO` | Painel de observabilidade em tempo real | ✅ Testado |

---

## 🌐 FastAPI (protótipo pessoal — Etapa 1)

Roda **no Moto G7**, na porta `8080`.

**Acesso remoto privado (via Tailscale):**
```text
http://<moto-tailscale-ip>:8080
```

> Tratar como endpoint interno da rede Tailscale — não é uma URL pública. Anteriormente o acesso era feito apenas pela rede local, o que exigia estar na mesma Wi-Fi do Moto G7; o acesso via Tailscale eliminou essa dependência.

✅ Conectividade TCP com a porta 8080 validada via Tailscale. A validação de endpoint HTTP da aplicação segue como próximo passo.

---

## 📡 Publish Watcher, TikTok e Video Pipeline

### Publish Watcher

`VIDEO_AUTOMATION/CODIGOS/WATCHER/publish_watcher.py` roda no **lado Windows** (não no Moto G7). Monitora vídeos prontos, observa o `VIDEO_PIPELINE`, controla a transição entre estados, aciona `tiktok_publish.py`, registra logs e movimenta arquivos entre etapas.

### TikTok

`VIDEO_AUTOMATION/CODIGOS/TIKTOK/` contém autenticação (`tiktok_auth.py`) e publicação (`tiktok_publish.py`). Credenciais em `VIDEO_AUTOMATION/CREDENCIAIS/tiktok_tokens.json` — arquivo sensível, fora do controle de versão.

### Video Pipeline (Windows)

```text
VIDEO_PIPELINE/
├── VIDEO_PRONTO/   → vídeo renderizado, aguardando fila de publicação
├── PUBLICACAO/     → em processo de upload/confirmação
└── PUBLICADO/      → publicação confirmada pela plataforma
```

> Uma fila `ERRO` existiu historicamente nas primeiras versões da suíte, mas não faz parte da estrutura atual. Ocorrências de erro hoje são registradas no monitor e nos logs, não em uma fila de arquivos dedicada.

---

## 🌐 Web & Portfolio Infrastructure (preparado, não implementado)

O Moto G7 também será utilizado, futuramente, como infraestrutura de hospedagem de projetos web pessoais. A estrutura já foi criada, mas **os sites ainda não estão implementados**:

```text
~/Web/
├── Site/
└── portifolio/
```

- **`Web/Site`** — reservado para o site pessoal/profissional principal.
- **`Web/portifolio`** — reservado para o portfólio técnico.

Objetivo: transformar o Moto G7 em infraestrutura multifuncional — automações **e** hospedagem web — mantendo essa camada independente da Video Automation.

---

## 🔐 Segurança

**"Sem senha no prompt" não significa "servidor sem segurança".** O Moto G7 ainda possui autenticação SSH por senha habilitada — o que existe é uma camada adicional de autenticação por chave. O atalho automático usa a chave `moto_g7_auto`; por isso a senha não é solicitada nesse fluxo, mas ela **não foi removida** do servidor.

### Camadas de segurança atuais

1. **Tailscale** — acesso ao Moto G7 apenas através da rede privada; não há necessidade de abrir portas no roteador nem expor APIs publicamente.
2. **SSH** — usuário `<MOTO_USER>`, porta `8022`, autenticação por chave.
3. **Chave privada** — armazenada localmente em `C:\\Users\\<WINDOWS_USER>\\.ssh\moto_g7_auto`. Esta é uma chave privada do Windows e **não deve, em nenhuma hipótese**: ser adicionada ao Git, ser colocada dentro deste repositório, ser enviada ao GitHub, ser compartilhada, ou aparecer em README, documentação pública ou screenshots. O projeto versiona apenas a **referência ao caminho** da chave — nunca a chave em si.
4. **Chave pública** — instalada em `~/.ssh/authorized_keys` no Moto G7.
5. **IPs Tailscale** — mascarados neste documento; endereços de rede privada não são publicados nem tratados como permanentes.

> A chave `moto_g7_auto` foi criada **sem passphrase** deliberadamente, para permitir conexão automática via duplo clique no atalho. Isso aumenta a responsabilidade de proteger o Windows e a própria chave privada — é um trade-off consciente entre conveniência e segurança para uso pessoal, não uma configuração "100% segura".

Durante a configuração inicial também foi criada uma chave chamada `moto_g7_admin`, que **não participa** da automação atual; a chave em uso é `moto_g7_auto`.

### 🔜 Próximas melhorias de segurança (ainda não implementadas)

- Desabilitar autenticação SSH por senha (manter apenas chave).
- ACLs adicionais do Tailscale.
- Rotação automática de chaves.
- Uso de SSH agent.
- Passphrase na chave usada pela automação (`moto_g7_auto`).

---

## 🚫 Regras de Segurança do Git

**Nunca subir para o GitHub:** senhas, tokens, API keys, credenciais SSH/chave privada, arquivos pessoais, dados de clientes, banco SQLite com dados reais, documentos processados, qualquer secret, tokens do TikTok.

**Pode subir:** código, scripts, documentação, `.env.example`, arquivos de configuração sem segredos.

---

## 🧹 Organization & Hygiene

Trabalho de reorganização realizado em 25/08/2026:

**Moto G7:**
- criação de `~/video_automation/`, com separação em `bin`, `pesquisa`, `state`, `logs`, `backup`, `archive`;
- migração dos scripts ativos e atualização dos caminhos internos;
- atualização dos BATs e scripts PowerShell do lado Windows para os novos caminhos;
- remoção de scripts soltos legados na HOME, arquivos `.bak`, patches temporários e `__pycache__`;
- remoção das estruturas legadas `~/pesquisa` e `~/dados` (substituídas pela nova organização);
- preservação de um backup final antes da limpeza;
- criação de `ESTRUTURA_DA_SUITE.txt`;
- criação da estrutura `~/Web/Site` e `~/Web/portifolio`.

**Windows:**
- criação de `ARCHIVE/2026-08-25/`;
- arquivamento do `video_automation_impl_v2`, de `fix_queue_manager_tier_transition.py` e de logs históricos de publicação;
- consolidação de backups antigos do monitor;
- remoção de MP4s históricos associados a erros de publicação;
- documentação da estrutura em `ESTRUTURA_DO_ADMIN.txt`;
- limpeza de arquivos temporários de deploy/reset.

> Esta seção documenta os resíduos identificados e tratados neste projeto — não é uma afirmação de limpeza geral da máquina.

---

## 🧪 Testes Realizados (Validation)

**Administração base:**
- ✅ Ping via Tailscale (~104 ms, 0% perda)
- ✅ TCP 8022 (SSH)
- ✅ TCP 8080 (FastAPI — conectividade, não validação HTTP de endpoint)
- ✅ SSH manual (senha) e SSH com chave
- ✅ `admin.ps1`, `launch-admin.bat`
- ✅ `health-check.ps1`, `health-check.bat`
- ✅ Atalhos da Área de Trabalho

**Video Automation:**
- ✅ `py_compile` dos scripts reorganizados (validação de sintaxe)
- ✅ FULL RESET executado com sucesso, monitor zerado
- ✅ Pipeline ON/OFF, Scheduler, MoneyPrinter e Watcher validados individualmente
- ✅ Disparo de pesquisa manual pelo BAT, com fechamento automático da janela
- ✅ Pesquisa entrando na fila e Tiers avançando corretamente
- ✅ Geração de vídeo e atualização do monitor em tempo real
- ✅ Execuções válidas com zero erros registrados

**Falha real observada e tratada:**
Durante os testes, uma execução registrou falha na etapa de publicação — o monitor exibiu `ERROS 1`, apontando `Tier 1 — Publicação`, com a mensagem `Erro informado pelo publicador`. Mesmo com a falha, a fila avançou corretamente para a próxima tarefa/Tier; o erro foi tratado como dado de diagnóstico, e a suíte foi resetada (FULL RESET) para iniciar um novo ciclo limpo.

> Esta seção documenta observabilidade e tratamento de falhas reais — não uma pipeline isenta de erros. A publicação no TikTok funciona, mas segue sendo validada continuamente.

---

## 📊 Current Status

| Componente | Status |
|---|---|
| Termux | ✅ |
| Ubuntu (proot) | ✅ |
| FastAPI (protótipo Etapa 1) | ✅ |
| SQLite | ✅ |
| Termux:Boot | ✅ |
| Tailscale | ✅ |
| SSH remoto / por chave | ✅ |
| `admin.ps1` / `health-check.ps1` | ✅ |
| Atalhos Admin / Health Check (`.bat`) | ✅ |
| VS Code Task (`tasks.json`) | ⚠️ Não concluído — task não reconhecida pelo VS Code |
| Pipeline ON/OFF (Video Automation) | ✅ |
| Full Reset | ✅ |
| Manual Research Trigger | ✅ |
| Queue Manager / Tier processing | ✅ |
| Video Generation | ✅ |
| Windows Watcher | ✅ |
| TikTok Publisher | ✅ / validação contínua |
| Monitoring / Logs (Video Automation) | ✅ |
| End-to-End Pipeline (Video Automation) | 🧪 Validado em testes |
| Portfolio Web (`~/Web/`) | 🚧 Preparação |
| `personal-ai-server` | 🔮 Futuro, não iniciado |
| GitHub CI/CD | 🔮 Futuro |

> A task `MOTO G7 - ADMIN` existe em `tasks.json`, mas não foi reconhecida pelo VS Code durante a configuração — pendente de troubleshooting futuro. O acesso via `.\scripts\admin.ps1` e via `launch-admin.bat` funciona perfeitamente e é o método recomendado por enquanto.

---

## 🧠 Engineering Decisions

1. **Windows separado da execução principal** — o controlador não é o worker.
2. **Moto G7 como worker/núcleo** da Video Automation.
3. **SSH por chave para automação**, necessário para operação não-assistida via BAT/PowerShell.
4. **Tailscale escolhido sobre port-forwarding e Cloudflare Tunnel** para acesso privado sem exposição pública.
5. **Monitor somente leitura** — observabilidade nunca deve poder alterar o estado que observa.
6. **Estado persistente separado do histórico** (`queue_state`, `monitor_state`, `history_state` como arquivos distintos).
7. **FULL RESET** como caminho explícito para zerar a suíte, em vez de depurar estado acumulado.
8. **Estrutura organizada por camadas** (`bin`, `pesquisa`, `state`, `logs`, `backup`, `archive`).
9. **Arquivamento antes de remoção** — código e dados descontinuados vão para `ARCHIVE/`/`archive/` antes de descarte definitivo.
10. **Separação deliberada entre administração, Video Automation e o futuro `personal-ai-server`** — três responsabilidades, três ciclos de vida.

---

## 💼 Portfolio Value

Este projeto demonstra, na prática: automação de processos ponta a ponta; administração remota de infraestrutura (SSH, Tailscale); arquitetura distribuída com separação de responsabilidades; observabilidade dedicada; processamento assíncrono e fila com lógica de Tiers; tratamento e registro de falhas em produção; automação operacional via PowerShell/BAT; integração com serviços externos (MoneyPrinterTurbo, TikTok); reaproveitamento de hardware para infraestrutura pessoal.

Este é um projeto técnico de engenharia e portfólio — não um produto comercial.

---

## 🗺️ Roadmap

```text
Fase 1 — Servidor pessoal Android/Termux                 ✅ CONCLUÍDA
Fase 2 — Acesso remoto seguro (Tailscale + SSH)           ✅ CONCLUÍDA
Fase 3 — Video Automation                                 ✅ estrutura funcional, testes em andamento
Fase 4 — Higienização, organização e documentação         ✅ CONCLUÍDA
Fase 5 — End-to-end hardening (retry, métricas, auditoria) 🚧 FUTURA
Fase 6 — Portfólio / apresentação pública (~/Web/)         🚧 FUTURA
Fase 7 — personal-ai-server (gateway/API, bots, agentes)   🔮 FUTURA
Fase 8 — CI/CD (GitHub → testes → build → deploy)          🔮 FUTURA
Fase 9 — Migração para Raspberry Pi / mini PC / VPS        🔮 FUTURA
```

> Este roadmap funde os dois planejamentos existentes (administração base e Video Automation) em uma única linha do tempo. A Fase 7 corresponde ao antigo "Etapa 3 — Infraestrutura pessoal" do README original — ainda não iniciada.

---

## 🚀 Projeto Futuro — `personal-ai-server`

Repositório independente, ainda não criado, planejado para conter o servidor genérico propriamente dito:

```text
personal-ai-server/
├── app/
│   ├── api/
│   ├── agents/
│   ├── tools/
│   ├── services/
│   └── main.py
├── scripts/
├── tests/
├── docs/
├── .env.example
├── .gitignore
├── Dockerfile
├── requirements.txt
└── README.md
```

Este projeto será **independente** do `moto-g7-server-admin` e também da Video Automation — um cuida da aplicação genérica, os outros da administração e da automação de vídeos, respectivamente.

---

## ⚡ Comandos Rápidos

```powershell
# Administração remota
.\scripts\admin.ps1
.\BAT\launch-admin.bat

# Health check
.\scripts\health-check.ps1
.\BAT\health-check.bat

# Video Automation
.\BAT\monitor.bat
.\BAT\Pesquisa-Manual.bat
.\BAT\pipeline-on-off.bat
.\scripts\pipeline-control.ps1

# SSH manual
ssh -p 8022 <MOTO_USER>@<MOTO_TAILSCALE_IP>

# SSH com chave automática
ssh -i "$env:USERPROFILE\.ssh\moto_g7_auto" -o IdentitiesOnly=yes -p 8022 <MOTO_USER>@<MOTO_TAILSCALE_IP>

# FastAPI (protótipo Etapa 1, rede Tailscale)
http://<moto-tailscale-ip>:8080
```

---

## 🛠️ Troubleshooting

| Sintoma | Onde investigar |
|---|---|
| Moto G7 não responde | Rodar `health-check.bat` para isolar em qual camada está a falha |
| SSH não conecta | Verificar porta `8022` acessível e Tailscale conectado nos dois dispositivos |
| FastAPI inacessível | Verificar porta `8080` via `Test-NetConnection` |
| Chave SSH não funciona | Verificar se `C:\\Users\\<WINDOWS_USER>\\.ssh\moto_g7_auto` existe e se a chave pública está em `~/.ssh/authorized_keys` no Moto G7 |
| VS Code Task não aparece | Usar `.\scripts\admin.ps1` diretamente no terminal como alternativa |
| Atalho da Área de Trabalho fecha ou não executa | Verificar se aponta para `launch-admin.bat` e se o caminho do projeto está correto |
| Pipeline OFF | Checar `pipeline-on-off.bat` / `pipeline-control.ps1` |
| Scheduler OFF | Verificar processo do scheduler no Moto G7 via SSH |
| Watcher OFF | Verificar se `publish_watcher.py` está em execução no Windows |
| MoneyPrinter OFF | Checar se o serviço/API do MoneyPrinterTurbo está ativo |
| Pesquisa não dispara | Rodar `Pesquisa-Manual.bat` e checar `research_state.json` |
| Fila não avança | Consultar `queue_state.json` e o `queue_manager.py` no Moto G7 |
| Erro de publicação | Consultar bloco de erro do monitor e o log do `tiktok_publish.py` |
| Monitor mostra erro histórico | Confirmar se é atual ou resquício de `monitor_state.json` não resetado; considerar Full Reset |
| Necessidade de reiniciar do zero | Executar reset `full` para limpar fila, monitor, histórico e estados da pesquisa |

---

## ⚠️ Security Notes

Não versionar chaves SSH nem `.env`. Não expor as portas `8022`/`8080` no roteador. Não publicar IPs (públicos ou privados) do Windows ou do Moto G7. Proteger a conta Tailscale (login único de acesso a toda a rede privada). Proteger o Windows — a chave sem passphrase depende da segurança do próprio PC. Fazer backup da configuração importante (scripts, `tasks.json`, referência de chaves, credenciais do TikTok). Considerar rotação/revogação de chaves SSH no futuro.

---

## 🔮 Future Evolution

- Hardening de observabilidade (retry automático, métricas, auditoria) na Video Automation
- Implementação efetiva do site pessoal e do portfólio em `~/Web/`
- Início do `personal-ai-server` como repositório independente
- Pipeline de CI/CD no GitHub
- Avaliação de migração da infraestrutura para Raspberry Pi, mini PC ou VPS
- Desabilitar autenticação SSH por senha, ACLs adicionais do Tailscale, rotação de chaves, SSH agent, passphrase na chave de automação

---

## 👤 Author

<p align="center">
  <strong>Vagner Ferreira</strong><br>
  <sub>Data Scientist · AI/Data Engineer · LLM & Agentic Systems</sub>
</p>

---

*Documentação atualizada em 25/08/2026, fundindo o estado original de administração remota (Etapas 1 e 2) com a evolução para a suíte de Video Automation.*


### 🔮 Future Infrastructure

The Moto G7 is also planned to evolve into a lightweight personal hosting node for a simple personal website and technical portfolio, keeping this layer independent from the Video Automation stack.
