# 📡 AdRadar FM — Inteligência Comercial e Auditoria de Mídia em Radiodifusão

Sistema automatizado de captação, transcrição e auditoria de emissoras de rádio baseado em Inteligência Artificial (**Silero VAD + OpenAI Whisper + API Gemini**). Desenvolvido para monitorar as **29 emissoras de Fortaleza e Região Metropolitana**, transformando horas de áudio bruto em **diretórios de leads comerciais** e **relatórios de auditoria OPEC** (com detecção de choque de concorrência).

> Projeto desenvolvido para a disciplina de **Inovação e Startups (AV2)** — Curso de **Engenharia de Software**.

---

## 🎯 Problema e Solução

Monitorar manualmente as 29 emissoras de Fortaleza 24 horas por dia exigiria **696 horas de escuta humana diária**. Os players nacionais existentes têm alto custo, não oferecem cobertura integral das rádios regionais e entregam apenas auditoria isolada do cliente contratante.

O **AdRadar FM** resolve essa dor com um pipeline automatizado de ponta a ponta:
1. **Captação Contínua (`SISTEMA DE CENSURA.py`):** Grava simultaneamente os streams das emissoras em blocos sincronizados de 3 minutos, com proteção contra travamento de sinal e limpeza automática por tempo de retenção.
2. **Filtragem e Transcrição (`Transcritor_Whisper_VAD.ipynb`):** Descarta trechos puramente musicais ou silenciosos usando **Silero VAD** e transcreve apenas locuções e intervalos comerciais em português via **OpenAI Whisper** com aceleração por GPU.
3. **Inteligência e Auditoria (API Gemini):** Normaliza distorções fonéticas do ASR, classifica marcas e segmentos, identifica **choques de concorrência** na mesma janela de break e consolida os relatórios finais em PDF.

---

## 🛠️ Tecnologias Utilizadas

* **Linguagem:** Python 3.10+ (com suporte a Python 3.14 via `audioop_lts`)
* **Captação de Áudio:** `FFmpeg`, `threading`, `subprocess`
* **Detecção de Voz (VAD):** [Silero VAD](https://github.com/snakers4/silero-vad) (PyTorch Hub — amostragem 16 kHz, `threshold=0.35`)
* **Transcrição (ASR):** [OpenAI Whisper](https://github.com/openai/whisper) (`tiny`, `base`, `small` com `fp16` em CUDA)
* **Processamento Assíncrono e Interface:** `asyncio`, `nest_asyncio`, `ipywidgets`, `tqdm`, `pydub`
* **Auditoria Semântica:** Google Gemini API
* **Armazenamento / Execução:** Google Drive + Google Colab (GPU T4/L4)

---

## 📂 Estrutura do Repositório

```text
├── SISTEMA DE CENSURA.py             # Motor local multi-thread de gravação sincronizada (29 emissoras)
├── Transcritor_Whisper_VAD.ipynb     # Notebook Colab com Silero VAD, Whisper, checkpoint e backup duplo
├── exemplos_relatorios/              # PDFs reais gerados pela auditoria de 20/11/2026
├── docs/                             # Prints das telas do sistema e dos relatórios
└── README.md                         # Documentação do projeto
```

---

## 🚀 Como Instalar e Rodar

### Módulo 1 — Captação Contínua das Emissoras (Local / Windows)

#### Pré-requisitos
* Python 3.10+ instalado.
* **FFmpeg** instalado e adicionado ao `PATH` do sistema.
* Caso utilize Python 3.13/3.14, instale a biblioteca de compatibilidade:
  ```bash
  pip install audioop-lts
  ```

#### Configuração
1. Crie o diretório raiz das gravações e ajuste a variável `PASTA_RAIZ` no arquivo `SISTEMA DE CENSURA.py` para o caminho desejado (sincronizado com o Google Drive).
2. Crie o arquivo `PARAMETROS_RADIOS .txt` dentro da pasta raiz seguindo o formato abaixo para cada emissora:
   ```text
   NOME DA RÁDIO: Rádio Jangadeiro 88.9 FM
   LINK DE STREAMING: https://seu-link-de-streaming-aqui
   QUALIDADE DE GRAVAÇÃO: 64k
   DURAÇÃO: 180
   TEMPO DE ARQUIVO: 7
   ```
3. Execute o gravador multi-emissoras:
   ```bash
   python "SISTEMA DE CENSURA.py"
   ```
> O script sincroniza automaticamente o relógio nos múltiplos exatos da duração (ex.: `00h00m`, `00h03m`, `00h06m`), reinicia o FFmpeg em caso de queda de sinal (`timeout` de 15s) e apaga pastas mais antigas que o limite de retenção em segundo plano.

---

### Módulo 2 — Transcrição Otimizada com VAD + Whisper (Google Colab)

1. Abra o arquivo `Transcritor_Whisper_VAD.ipynb` no **Google Colab**.
2. Ative a aceleração por GPU em: **Ambiente de execução > Alterar tipo de ambiente de execução > GPU (T4 ou L4)**.
3. Verifique se a variável `CAMINHO_RAIZ` aponta para a pasta do Google Drive onde os áudios estão sincronizados (`/content/drive/MyDrive/RÁDIOS - FORTALEZA`).
4. Execute a célula principal:
   * As dependências (`openai-whisper`, `pydub`, `nest_asyncio`) são instaladas automaticamente.
   * Autorize a montagem do Google Drive.
   * Na interface interativa (`ipywidgets`), escolha o modelo Whisper (`small`, `base` ou `tiny`) e selecione até **3 rádios/datas** para processamento simultâneo.
   * Clique em **Processar Seleções**.
5. Os arquivos `.txt` consolidados são salvos continuamente no Google Drive (e em backup local na VM), com sistema de **checkpoint** para retomar exatamente de onde parou caso a sessão desconecte.

---

## 📊 Resultados Validados em Produção (20/11/2026)

Auditoria real executada sobre 3 emissoras de Fortaleza durante 24 horas (blocos de 3 minutos):

| Emissora Auditada | Blocos 3-min (24h) | Anunciantes Únicos | Inserções Comerciais | Falhas Técnicas |
| :--- | :---: | :---: | :---: | :---: |
| **Rádio Jangadeiro 88.9 FM** | 477 | 61 | 256 | 0 |
| **FM 93 (Sistema Verdes Mares)** | 478 | 38 | 100 | 0 |
| **Sol FM 94.3** | 464 | 24 | 83 | 0 |
| **Total (1 dia / 3 rádios)** | **1.419 (72h)** | **123 registros** | **439 inserções** | **0 erros ffmpeg** |

* **Destaque de Auditoria:** Detecção automática de choque de concorrência entre supermercados/atacarejos (Assaí, Mix Mateus, Pão de Açúcar e Atacadão) na mesma janela de break comercial.
* **Normalização Semântica:** Correção automática de ruídos fonéticos do ASR via API Gemini (ex.: *"bão de assoca"* → **Pão de Açúcar**; *"obou da gieco"* → **Eurovia Omoda & Jaecoo**).

---

## 🖼️ Prints do Sistema

> *(Suba os prints na pasta `docs/` do repositório com os nomes abaixo para exibição automática)*

### 1. Motor de Captação Sincronizada (`SISTEMA DE CENSURA.py`)
![Motor de Captação](docs/print_captacao.png)

### 2. Interface de Transcrição no Google Colab (Silero VAD + Whisper)
![Interface Colab](docs/print_colab.png)

### 3. Relatório Final de Auditoria e Diretório de Anunciantes (PDF)
![Relatório Final](docs/print_relatorio.png)

---

## 🗺️ Próximos Passos (Roadmap)

* [ ] Migrar a transcrição do Google Colab para estação local com **GPU RTX 3050** (processamento simultâneo das 29 emissoras).
* [ ] Lançar painel web SaaS com busca por marca, alertas de choque de concorrência via WhatsApp e exportação de leads para CRM.
* [ ] Expandir captação para outras capitais do Nordeste.

---

## 👥 Equipe

* **José Roberto**
* **João Praciano**
* **Jusciano Pascoa**