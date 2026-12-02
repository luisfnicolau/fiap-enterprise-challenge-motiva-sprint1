# CMA – Centro Inteligente de Monitoramento de Ativos Rodoviários

**Challenge 2026 – Motiva + FIAP · Sprint 1 (pesquisa e documentação)**

| Equipe | Integrante | RM |
| --- | --- | --- |
| Equipe Aurora (Grupo 14 – 1CCOS) | Luis Felipe Moraes Nicolau | RM575826 |

> **Pergunta central:** como transformar dados de condição de ativos rodoviários em decisões de manutenção preditiva, rastreáveis e orientadas por risco?
>
> **Nossa resposta em uma frase:** o CMA reúne as leituras e os alarmes de cada equipamento e calcula um **índice de saúde de 0 a 100**. A partir dele, classifica o ativo em **normal, atenção ou crítico** e usa **regressão linear** para medir a tendência de degradação. Por fim, combina condição, tendência e **criticidade do local** numa **fila de manutenção priorizada**, com ação e prazo para cada ativo. A decisão final continua sendo humana, e cada recomendação fica registrada com o motivo.

## Sumário

1. [Contexto e problema](#1-contexto-e-problema)
2. [Frente 1 – Contexto e problema](#2-frente-1--contexto-e-problema)
3. [Frente 2 – Base técnica e organização dos dados](#3-frente-2--base-técnica-e-organização-dos-dados)
4. [Frente 3 – Arquitetura e inteligência de decisão](#4-frente-3--arquitetura-e-inteligência-de-decisão)
5. [Dados e indicadores do CMA](#5-dados-e-indicadores-do-cma)
6. [Painel operacional](#6-painel-operacional)
7. [Papel da análise computacional e da IA](#7-papel-da-análise-computacional-e-da-ia)
8. [Plano para a Sprint 2](#8-plano-para-a-sprint-2)
9. [Protótipo de validação (opcional)](#9-protótipo-de-validação-opcional)
10. [Decisões técnicas e limitações](#10-decisões-técnicas-e-limitações)
11. [Fontes consultadas](#11-fontes-consultadas)

**Opções de aprofundamento escolhidas:**

| Frente | Opções desenvolvidas |
| --- | --- |
| Frente 1 | **A** (análise de equipamentos) e **C** (cenários operacionais) |
| Frente 2 | **A** (estruturação dos dados), **B** (algoritmo de classificação) e **C** (índice de saúde) |
| Frente 3 | **A** (regras de diagnóstico e priorização), **B** (tendência por regressão) e **C** (arquitetura) |

---

## 1. Contexto e problema

A Motiva é o novo nome do Grupo CCR, adotado em abril de 2025, e é o maior grupo de infraestrutura de mobilidade do Brasil [1]. Opera mais de 4 mil km de rodovias concedidas [2]. Em rodovias concedidas, os contratos (os Programas de Exploração da Rodovia, PER) exigem sistemas como CFTV, Sistema de Análise de Tráfego (SAT), Detecção Automática de Incidentes e serviços de atendimento ao usuário [3]. Os Painéis de Mensagem Variável (PMV) aparecem entre os itens fiscalizados pela ANTT [4].

O problema não é a falta de dados, e sim a **dispersão** e a **falta de critério para priorizar**. As leituras dos equipamentos, os alarmes, as ordens de serviço e as planilhas ficam em sistemas separados. Daí surgem três erros típicos:

1. **Excesso de alarmes sem risco real.** Um equipamento que dispara muitos alarmes leves, como aviso de temperatura, recebe atenção desproporcional.
2. **Degradação silenciosa.** Um equipamento "aparentemente estável" perde desempenho aos poucos, ninguém percebe e ele falha justamente num momento crítico (neblina na serra, acidente no túnel).
3. **Priorização sem contexto.** Uma câmera parada numa reta de baixo movimento e uma câmera parada dentro de um túnel recebem o mesmo tratamento.

O CMA ataca os três: mede a **condição** (índice de saúde), a **velocidade de piora** (tendência) e a **importância do local** (criticidade).

---

## 2. Frente 1 – Contexto e problema

### 2.1 Equipamentos e sua contribuição para a segurança

Os principais equipamentos tecnológicos de uma rodovia concedida e o papel de cada um:

- **CFTV (câmeras):** vigilância contínua da pista, base para detectar incidentes e acionar socorro.
- **PMV (painéis de mensagem variável):** avisam o motorista de acidentes, neblina, obras e congestionamento à frente.
- **SAT (sensores de tráfego):** contam veículos e medem velocidade e ocupação, alimentando a gestão do tráfego.
- **SCA (estações meteorológicas):** medem chuva, visibilidade, vento e temperatura, que disparam restrições operacionais.
- **Callbox (telefones de emergência):** canal direto do usuário com o centro de controle, essencial em trechos sem sinal de celular.

Juntos, eles formam a cadeia **detectar → informar → atender**. A falha de um elo enfraquece a cadeia inteira. Uma câmera parada atrasa a detecção do acidente. Um PMV apagado deixa de avisar quem vem atrás, o que pode gerar um segundo acidente.

### 2.2 Falhas, sinais e impactos

| Tipo de falha | Sinais que permitem identificar | Impacto da indisponibilidade |
| --- | --- | --- |
| Perda de comunicação | Equipamento sem resposta ao *ping*/SNMP, alarme "sem comunicação" | O centro de controle fica "cego" naquele ponto |
| Degradação de componente (LED, lente, sensor) | Aumento gradual de alarmes leves, leituras incoerentes | Informação errada ou incompleta para o operador e o usuário |
| Falha de energia (fonte, bateria, nobreak) | Alarmes de tensão, bateria baixa, quedas intermitentes | Parada total, geralmente à noite ou em tempestade |
| Condição ambiental (calor, umidade, vandalismo) | Alarmes de temperatura, porta aberta, imagem obstruída | Falhas repetidas no mesmo ativo (reincidência) |
| Desgaste por idade | Idade próxima da vida útil, corretivas cada vez mais frequentes | Custo de manutenção crescente e risco de falha súbita |

### 2.3 Corretiva × preventiva × preditiva

A NBR 5462 é a norma que padroniza os termos de manutenção no Brasil e distingue três tipos [5][6]:

| Tipo | Quando age | Vantagem | Limitação |
| --- | --- | --- | --- |
| **Corretiva** | Depois da falha | Simples, sem planejamento | Parada inesperada, atendimento emergencial e mais caro |
| **Preventiva** | Em intervalos fixos (ex.: a cada 90 dias) | Reduz falhas previsíveis | Pode trocar peça boa e não pega o que piora entre visitas |
| **Preditiva** | Quando a condição medida indica risco | Age só quando precisa e antes de falhar | Exige dados contínuos e critérios claros |

**Benefício do acompanhamento contínuo:** a preditiva troca o calendário fixo pela **condição real**. Com a tendência do índice de saúde, o CMA estima **quantos dias faltam** para um ativo cruzar o limite crítico. A equipe pode então agrupar visitas por trecho e chegar antes da falha. Essa ideia é desenvolvida na seção 4.2.

### 2.4 Opção A – análise de equipamentos rodoviários

| Equipamento | Função | Problemas comuns | Dados a monitorar | Consequência da falha |
| --- | --- | --- | --- | --- |
| **CFTV** | Imagem contínua da pista para detectar incidentes | Perda de vídeo, aquecimento, lente suja, falha no PTZ (movimento) | Disponibilidade do *stream*, temperatura interna, alarmes de perda de vídeo, taxa de quadros | Incidente não visto ou visto com atraso; socorro mais lento |
| **PMV** | Informar condições da via a quem se aproxima | Módulos de LED queimados, falha de fonte, perda de comunicação | % de pixels operantes, tensão da fonte, confirmação de mensagem exibida, alarmes | Motorista sem aviso de acidente ou neblina; risco de colisão em cadeia |
| **SAT** | Contar e classificar veículos, medir velocidade | Laço indutivo rompido, sensor desalinhado, contagem zerada | Contagem por faixa, coerência com sensores vizinhos, disponibilidade | Gestão de tráfego "às cegas" e indicadores contratuais incorretos |
| **SCA** | Medir visibilidade, chuva, vento e temperatura | Sensor de visibilidade sujo, bateria, falha de transmissão | Leituras por sensor, desvio em relação a estações próximas, bateria | Operação comboio/neblina acionada tarde ou sem necessidade |
| **Callbox** | Contato direto do usuário com o centro de controle | Sem comunicação, bateria, vandalismo | Teste automático de linha, bateria, alarmes de porta | Usuário sem canal de socorro em trecho sem celular |

### 2.5 Opção C – cenários operacionais

Os cenários abaixo usam os dados simulados do protótipo. Os valores de IS (índice de saúde) são calculados pela fórmula da seção 3.4.

| Cenário | Ativo | Dados associados | Risco | Ação recomendada |
| --- | --- | --- | --- | --- |
| **Normal** | SAT-0208, SP-330 km 88, planície | Disponibilidade 99,5% · nenhum alarme em 7 dias · preventiva há 20 dias · IS **96,2** · tendência estável | Baixo | **Monitorar** |
| **Atenção** | SCA-0007, SP-348 km 120, serra | Disponibilidade 93% · alarmes repetidos do sensor de visibilidade · preventiva no fim do prazo · IS **67,8** e caindo 0,67 ponto/dia (cruza 50 em ~27 dias) | Médio, mas em trecho de serra sujeito a neblina | **Programar manutenção em até 48 h** (limpeza e calibração do sensor de visibilidade) |
| **Crítico** | PMV-0031, SP-348 km 112, serra | Disponibilidade 88% · módulos de LED e fonte com alarmes de severidade 3 · preventiva atrasada · 2 corretivas em 90 dias · IS **44,3**, caindo 1,5 ponto/dia | Alto: painel pode apagar no trecho de serra | **Atendimento prioritário (equipe em até 4 h)** e avaliação de substituição (9 de 10 anos de vida útil) |

---

## 3. Frente 2 – Base técnica e organização dos dados

### 3.1 Cadastro e histórico do equipamento

| Grupo | Atributos | Observação |
| --- | --- | --- |
| Identificação | código único (ex.: `PMV-0031`), tipo, fabricante, modelo, nº de série | Código serve de chave em todas as tabelas |
| Localização | rodovia, km, sentido, latitude/longitude, tipo de trecho (planície, serra, túnel, praça de pedágio) | O tipo de trecho entra na criticidade |
| Ciclo de vida | data de instalação, vida útil esperada, garantia | Base do indicador de desgaste |
| Condição operacional | status (online/offline), disponibilidade, última leitura, índice de saúde | Atualizado a cada leitura |
| Ocorrências | alarmes (data/hora, código padronizado, severidade 1–3), ordens de serviço (tipo, causa, peças, tempo de reparo) | Histórico completo, nunca apagado |
| Criticidade | nível 1–3 (tipo do ativo + local + volume de tráfego) | Revisada quando o trecho muda |
| Manutenção | data da última preventiva, intervalo recomendado, próxima prevista | Base do indicador de atraso |

### 3.2 Opção A – estruturação dos dados

A organização foi pensada para crescer sem retrabalho: no protótipo usamos estruturas de Python, e na Sprint 2 elas viram tabelas de banco.

| Estrutura | Uso | Por quê |
| --- | --- | --- |
| **Dicionário** `{codigo: registro}` | Acesso a um equipamento pelo código | Busca direta em tempo constante, como uma tabela hash |
| **Tupla** `(tipo, rodovia, km, sentido, trecho)` | Cadastro fixo | Dados que não mudam no dia a dia ficam protegidos contra alteração acidental |
| **Lista de tuplas** `[(alarme, severidade), ...]` | Alarmes dos últimos 7 dias | Mantém a ordem de chegada e permite somar e contar |
| **Lista** `historico_is` | Série diária do índice de saúde | Entrada da regressão linear |
| **Lista de dicionários** (resultado) | Fila de manutenção | Permite ordenar e filtrar por qualquer campo |

Exemplo de registro simulado (do `prototipo/cma_prototipo.py`):

```python
"PMV-0031": {
    "cadastro": ("PMV", "SP-348", 112.5, "Sul", "serra"),
    "disponibilidade_30d": 0.88,
    "alarmes_7d": [("modulo_led", 2)] * 4 + [("comunicacao", 3), ("fonte", 3)],
    "dias_desde_preventiva": 150, "intervalo_preventiva": 120,
    "corretivas_90d": 2,
    "idade_anos": 9, "vida_util_anos": 10,
    "online": True,
    "historico_is": [64, 62, 61, 59, 58, 56, 55, 53, 52, 50, 49, 47, 46, 44],
}
```

**Consulta e atualização:**
- **Consultar um ativo:** `EQUIPAMENTOS["PMV-0031"]`.
- **Filtrar:** busca linear por um campo do cadastro (ex.: todos os ativos em trecho de serra, todos os CFTV de uma rodovia).
- **Ordenar a fila:** por prioridade, com ordenação por inserção. Para milhares de ativos, a Sprint 2 usa o `sorted` do Python ou um `ORDER BY` no banco.
- **Atualizar:** cada nova leitura **acrescenta** um registro ao histórico e recalcula os indicadores. Os valores antigos nunca são sobrescritos, o que garante a rastreabilidade.

### 3.3 Algoritmos, condicionais, repetições e funções

- **Funções** separam as responsabilidades: `indice_saude()`, `classificar()`, `regressao_linear()`, `prioridade()`, `buscar()`, `ordenar_por_prioridade()`.
- **Repetições** percorrem todos os ativos a cada ciclo e somam as severidades dos alarmes.
- **Condicionais** implementam as regras de classificação e de ação (fluxograma da seção 3.4 e tabela da seção 4.1).
- **Busca e ordenação** montam a fila de atendimento e as consultas do painel.

### 3.4 Opções B e C – algoritmo de classificação e índice de saúde

**Índice de saúde (IS), de 0 a 100:**

$$IS = 100 \times \left[0{,}35\,D + 0{,}25\,(1-A) + 0{,}15\,(1-M) + 0{,}15\,(1-R) + 0{,}10\,(1-V)\right]$$

| Variável | Significado | Cálculo (limitado entre 0 e 1) | Peso | Por que esse peso |
| --- | --- | --- | --- | --- |
| **D** | Disponibilidade | tempo online nos últimos 30 dias ÷ 30 dias | 35% | É o que o usuário sente: equipamento parado não protege ninguém |
| **A** | Carga de alarmes | soma das severidades (1, 2 ou 3) em 7 dias ÷ 20 | 25% | Severidade pesa mais que a quantidade: 9 avisos leves (9) pesam menos que 4 alarmes graves (12) |
| **M** | Atraso da preventiva | dias desde a última preventiva ÷ intervalo recomendado | 15% | Equipamento sem visita acumula risco |
| **R** | Reincidência | corretivas em 90 dias ÷ 3 | 15% | Falhas repetidas indicam causa não resolvida |
| **V** | Desgaste | idade ÷ vida útil | 10% | Peso menor: idade sozinha não significa falha |

**Faixas:** IS ≥ 75 = normal · 50 ≤ IS < 75 = atenção · IS < 50 = crítico.

**Duas regras de segurança antes das faixas:**
1. Equipamento **fora do ar** é sempre crítico, qualquer que seja o índice.
2. Um alarme de **severidade 3** com IS abaixo de 75 também classifica como crítico.

**Aplicação em equipamentos simulados:**

| Ativo | D | A | M | R | V | **IS** | Classe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SAT-0208 | 0,995 | 0,00 | 0,11 | 0,00 | 0,20 | **96,2** | Normal |
| CFTV-0150 | 0,99 | 0,45 | 0,67 | 0,00 | 0,38 | **74,7** | Atenção |
| SCA-0007 | 0,93 | 0,25 | 0,83 | 0,33 | 0,60 | **67,8** | Atenção |
| PMV-0031 | 0,88 | 0,70 | 1,00 | 0,67 | 0,90 | **44,3** | Crítico |
| CALL-0415 | 0,61 | 0,65 | 1,00 | 1,00 | 0,92 | **30,9** | Crítico (e fora do ar) |

Conta do PMV-0031: 100 × [0,35·0,88 + 0,25·0,30 + 0,15·0 + 0,15·0,33 + 0,10·0,10] = 100 × [0,308 + 0,075 + 0 + 0,05 + 0,01] = **44,3**.

**Fluxograma de classificação:**

![Fluxograma de classificação](docs/img/fluxograma_classificacao.png)

---

## 4. Frente 3 – Arquitetura e inteligência de decisão

### 4.1 Opção A – regras de diagnóstico e priorização

A recomendação combina **condição** (IS), **tendência** (inclinação da reta, seção 4.2) e **criticidade operacional**.

**Criticidade (1 a 3)** = nível base do tipo + 1 se o trecho for túnel ou serra (máximo 3).
- Nível base 1: SAT (impacto indireto na segurança).
- Nível base 2: CFTV, PMV e SCA (informam e protegem o usuário).
- Nível base 3: Callbox (é o próprio canal de socorro).

**Pontuação de prioridade:**

$$P = (100 - IS) \times w_{crit} + b_{tend}$$

- **w<sub>crit</sub>:** 1,0 para criticidade 1; 1,5 para criticidade 2; 2,0 para criticidade 3.
- **b<sub>tend</sub>:** +15 se a tendência cai 1 ponto/dia ou mais; +5 se cai 0,3 ponto/dia ou mais; 0 se estável.
- **Ativo fora do ar:** P mínimo de 90.

| Pontuação P | Ação recomendada | Prazo |
| --- | --- | --- |
| P ≥ 90 | **Atendimento prioritário** | Equipe em até 4 h |
| 60 ≤ P < 90 | **Programar manutenção** | Até 48 h |
| 35 ≤ P < 60 | **Inspecionar** | Até 7 dias |
| P < 35 | **Monitorar** | Próximo ciclo |

Fila gerada pelo protótipo com os dados simulados:

| Ativo | Local | IS | Classe | Crit. | Tendência | P | Ação |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CALL-0415 | SP-348 km 98,1 (serra) | 30,9 | Crítica | 3 | −2,45/dia | 153,2 | Atendimento prioritário |
| PMV-0031 | SP-348 km 112,5 (serra) | 44,3 | Crítica | 3 | −1,51/dia | 126,4 | Atendimento prioritário |
| SCA-0007 | SP-348 km 120,3 (serra) | 67,8 | Atenção | 3 | −0,67/dia | 69,4 | Programar manutenção |
| CFTV-0142 | SP-330 km 47,2 (túnel) | 76,0 | Normal | 3 | −0,51/dia | 53,0 | Inspecionar |
| CFTV-0150 | SP-330 km 52,9 (planície) | 74,7 | Atenção | 2 | −0,02/dia | 37,9 | Inspecionar |
| SAT-0208 | SP-330 km 88,0 (planície) | 96,2 | Normal | 1 | 0,00/dia | 3,8 | Monitorar |

**Dois casos que mostram por que a regra combina as três dimensões:**
- **CFTV-0150** está em "atenção" por causa de 9 alarmes leves de temperatura, mas o índice não cai e o local é de baixa criticidade. Por isso fica só em inspeção, sem tirar a equipe de casos mais graves. Esse é o "muitos alarmes sem risco imediato" do enunciado.
- **CFTV-0142** ainda está "normal" (IS 76), mas fica em túnel e perde meio ponto por dia. Pela tendência, cruza o limite crítico em cerca de 52 dias. Por isso entra na fila de inspeção antes de piorar. Esse é o "aparentemente estável com sinais de degradação".

### 4.2 Opção B – tendência e previsão com regressão linear simples

- **Variáveis:** x = dia da leitura (0, 1, 2, …); y = índice de saúde no dia.
- **Modelo:** y = a + b·x, ajustado por mínimos quadrados sobre os últimos 14 dias:

$$b = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sum (x_i - \bar{x})^2}, \qquad a = \bar{y} - b\,\bar{x}$$

**Interpretação:**
- **b (inclinação):** é a velocidade de degradação em pontos por dia. Por exemplo, b = −0,67 no SCA-0007.
- **Previsão do limite crítico:** igualando a + b·x a 50, o CMA estima em que dia o ativo cruza o limite. Para o SCA-0007, faltam cerca de 27 dias. Isso permite agendar a visita junto com outras do mesmo trecho, em vez de esperar a falha.
- **Ativo estável:** quando b ≈ 0 (SAT-0208), não há tendência de degradação e nenhuma ação é antecipada.

![Tendência do índice de saúde](docs/img/tendencia_indice_saude.png)

**Cuidados com o modelo:**
- A reta só é confiável para horizontes curtos.
- Uma troca de peça "quebra" a série, então o histórico é reiniciado após cada manutenção.
- Com poucos pontos ou muita oscilação, o CMA mostra a tendência como "inconclusiva" em vez de prever. Na Sprint 2, isso será decidido pelo R² e pelo número mínimo de leituras.

### 4.3 Opção C – arquitetura da solução

![Arquitetura do CMA](docs/img/arquitetura_cma.png)

| Camada | Responsabilidade | Como os dados chegam e saem |
| --- | --- | --- |
| 1. Aquisição | Coletar leituras, alarmes e ordens de serviço | Protocolos dos equipamentos (SNMP, MQTT, Modbus), exportações do sistema de manutenção e planilhas legadas |
| 2. Integração | Padronizar códigos de alarme, validar, remover duplicados, carimbar data/hora | Fila de mensagens desacopla a coleta do processamento |
| 3. Armazenamento | Guardar cadastro, séries temporais, histórico de OS e trilha de auditoria | Banco relacional para o cadastro e série temporal para as leituras |
| 4. Diagnóstico | Calcular IS, classe, tendência e (no futuro) anomalias | Roda a cada nova leitura e a cada ciclo diário |
| 5. Decisão | Aplicar criticidade e regras de prioridade; gerar ação e prazo | Cada recomendação guarda os valores e a regra que a geraram (rastreabilidade) |
| 6. Painel | Mostrar ao gestor do CCO a frota, o mapa, as tendências e a fila | Gestor aprova, adia ou rejeita, registrando o motivo |
| 7. Execução e retorno | Ordem de serviço para a equipe; técnico registra diagnóstico e peças | O desfecho volta ao armazenamento e realimenta os indicadores |

---

## 5. Dados e indicadores do CMA

| Indicador | Fórmula | Para que serve |
| --- | --- | --- |
| Disponibilidade (D) | tempo online ÷ tempo total (30 dias) | Componente principal do IS; indicador contratual |
| Carga de alarmes (A) | Σ severidades em 7 dias ÷ 20 | Mede gravidade, não só quantidade |
| Atraso de preventiva (M) | dias desde a preventiva ÷ intervalo | Identifica ativos sem visita |
| Reincidência (R) | corretivas em 90 dias ÷ 3 | Sinaliza causa raiz não resolvida |
| Desgaste (V) | idade ÷ vida útil | Apoia decisão de substituir em vez de consertar |
| **Índice de saúde (IS)** | combinação ponderada (seção 3.4) | Condição única e comparável entre tipos diferentes |
| Tendência (b) | inclinação da regressão do IS | Velocidade de degradação |
| Dias até o limite crítico | (50 − a) ÷ b − hoje | Antecipação da manutenção |
| Prioridade (P) | (100 − IS)·w<sub>crit</sub> + b<sub>tend</sub> | Ordem da fila de atendimento |
| MTBF e MTTR por tipo | tempo médio entre falhas e para reparar | Avaliar fornecedores e o efeito da preditiva (Sprint 3) |

Todos os dados usados nesta sprint são **simulados**, como o enunciado permite. Eles foram escolhidos para representar os três cenários (normal, degradação e crítico) e casos difíceis, como muitos alarmes leves e degradação silenciosa.

---

## 6. Painel operacional

O painel é para o gestor do Centro de Controle Operacional (CCO) e responde a quatro perguntas:
- Como está a frota?
- Onde estão os problemas?
- O que está piorando?
- O que atender primeiro?

![Wireframe do painel](docs/img/painel_wireframe.png)

| Componente | Conteúdo | Pergunta que responde |
| --- | --- | --- |
| Resumo da frota | Quantidade de ativos por classe e IS médio | Como está a frota agora? |
| Mapa por rodovia e km | Cada ativo colorido pela classe; filtro por tipo e trecho | Onde estão os problemas? Há concentração num trecho? |
| Comparação de índices | Barras do IS com as linhas de 50 e 75 | Quais ativos estão mais próximos do limite? |
| Gráfico de tendência | Série do IS e reta de regressão de cada ativo selecionado | Está piorando? Quando cruza o limite? |
| Fila priorizada | Ativo, classe, IS, prioridade, ação, prazo e motivo | O que fazer primeiro e por quê? |

---

## 7. Papel da análise computacional e da IA

| Etapa | O que faz agora (Sprints 1 e 2) | Onde entra a IA (Sprint 3 em diante) |
| --- | --- | --- |
| Integração | Regras fixas de padronização dos alarmes | Classificar alarmes em texto livre de sistemas diferentes |
| Diagnóstico | Fórmula do IS e regressão linear: transparentes e fáceis de auditar | Detecção de anomalias em leituras (ex.: sensor de visibilidade com desvio em relação às estações vizinhas) |
| Previsão | Tendência linear de curto prazo | Modelos de classificação (ex.: regressão logística) treinados com o histórico de OS para estimar a probabilidade de falha em 7 dias |
| Decisão | Regras de prioridade explícitas | Ajuste dos pesos do IS a partir dos desfechos reais |

**Princípio adotado:** começar com regras **explicáveis** e usar IA só quando houver histórico suficiente para medir se ela acerta mais que as regras. A recomendação final é sempre revisada por um gestor. Cada decisão automática registra os dados de entrada, a regra aplicada e o resultado, o que garante a rastreabilidade pedida no desafio.

---

## 8. Plano para a Sprint 2

**Objetivo:** transformar a proposta em um MVP funcional com dados simulados maiores, de cerca de 200 ativos e 90 dias de histórico.

| Ordem | Entrega | Tecnologia |
| --- | --- | --- |
| 1 | Gerador de dados simulados (cadastro, leituras diárias, alarmes, OS) com os três perfis de condição | Python |
| 2 | Banco de dados com as tabelas `ativo`, `leitura`, `alarme`, `ordem_servico`, `recomendacao` | SQLite (migrável para PostgreSQL) |
| 3 | Módulo de indicadores: IS, classe, tendência (com R² mínimo) e prioridade, com testes automatizados | Python + `pytest` |
| 4 | API para consultar ativos, fila e histórico | FastAPI |
| 5 | Painel com mapa, comparação, tendência e fila | Streamlit + Plotly (mapa por coordenadas) |
| 6 | Registro de decisões do gestor (aprovar, adiar, rejeitar, com motivo) | Tabela `recomendacao` + tela no painel |
| 7 | Validação: testar as regras nos cenários da Frente 1 e ajustar pesos e limites | Notebook de análise |

**Critério de pronto da Sprint 2:**
- O painel roda localmente a partir do repositório.
- A fila muda quando um ativo é simulado como degradando.
- Cada recomendação mostra o motivo.

---

## 9. Protótipo de validação (opcional)

Esta sprint não exige código. Mesmo assim, escrevemos um script curto em Python puro para **testar se as regras propostas produzem decisões coerentes**. Todas as tabelas deste README com IS, tendência e prioridade saíram dele.

```bash
python prototipo/cma_prototipo.py
```

A saída completa está em [`prototipo/saida_exemplo.txt`](prototipo/saida_exemplo.txt).

---

## 10. Decisões técnicas e limitações

**Decisões técnicas:**
- **Índice único de 0 a 100:** permite comparar equipamentos de tipos diferentes numa mesma fila. Os pesos privilegiam a disponibilidade (o que o usuário sente) e a gravidade dos alarmes, não a quantidade.
- **Criticidade separada da condição:** o mesmo defeito tem urgências diferentes num túnel e numa reta. Misturar as duas coisas no IS esconderia o motivo da prioridade.
- **Regressão linear simples:** é transparente, exige poucos dados e responde à pergunta prática "quando cruza o limite?". Modelos mais complexos ficam para quando houver histórico real de falhas.
- **Regras de segurança acima das faixas:** ativo fora do ar ou com alarme grave nunca fica em "normal", mesmo com índice alto.

**Limitações:**
- Pesos, limites (50/75) e faixas de prioridade são uma **proposta inicial**, calibrada em dados simulados. Precisam ser validados com o histórico real da Motiva.
- Não foram consultados dados reais de equipamentos da Motiva. A apresentação oficial do Challenge não foi usada como fonte deste documento.
- A tendência linear não captura falhas súbitas, como uma descarga elétrica. Por isso a regra de "fora do ar" existe independentemente do índice.

---

## 11. Fontes consultadas

1. NeoFeed. *A CCR agora é Motiva, mas isso vai além de um rebranding*. https://neofeed.com.br/brand-stories/apresentado-por-motiva/a-ccr-agora-e-motiva-mas-isso-vai-alem-de-um-rebranding
2. Gazeta do Povo. *CCR muda de nome, vende aeroportos e intensifica negócios em rodovias*. https://www.gazetadopovo.com.br/brasil/ccr-muda-de-nome-vende-aeroportos-intensifica-negocios-em-rodovias/
3. ANTT. *Programa de Exploração da Rodovia – Volume I (BR-040 GO/MG)*: itens SAT, DAI, CFTV e SAU. https://www.gov.br/antt/pt-br/assuntos/rodovias/novos-projetos-em-rodovias/br-040-go-mg-rota-dos-cristais/arquivos-para-download/edital-e-anexos/programa-de-exploracao-da-rodovia-volume-i
4. ANTT. *Manual de Fiscalização SUROD – rev. 2* (lista de siglas, incluindo PMV). https://www.gov.br/antt/pt-br/assuntos/rodovias/normativos-surod/manuais/manual-de-fiscalizacao/manual_fiscalizacao_surod___rev2.pdf
5. FM2S. *NBR 5462: tipos de manutenção e aplicações na indústria*. https://www.fm2s.com.br/blog/nbr-5462
6. USP – e-Disciplinas. *Engenharia da Qualidade III – Manutenção corretiva, preventiva e preditiva (NBR 5462)*. https://edisciplinas.usp.br/mod/resource/view.php?id=3453861
7. FIAP – 1CCOS 2026. Materiais das fases 2 a 4: estruturas de dados em Python, busca e ordenação, regressão linear simples e múltipla, regressão logística e grafos.

---

*Ferramentas de IA (Claude) foram usadas para apoiar a pesquisa, a organização do texto e a geração dos diagramas, como o enunciado permite. As escolhas de arquitetura, indicadores e regras de decisão foram revisadas e são de responsabilidade do integrante.*
