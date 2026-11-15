# Contexto do Projeto Final — Banco de Dados 2 (ARQDBA2)
**Curso:** Tecnologia em Sistemas para Internet (TSI) — IFSP Câmpus Araraquara  
**Disciplina:** ARQDBA2 — Banco de Dados 2  
**Docente:** Profª Renata Maria Porto Vanni  
**Peso na Média Semestral:** 30% (3 etapas de peso igual: Checkpoint 1, Checkpoint 2 e Entrega Final)

---

## 1. Visão Geral e Tema Escolhido

- **Tema:** **Sistema de Agendamento e Ordens de Serviço para Barbearia**
- **Problema Real:** Dificuldade de barbearias e profissionais autônomos em gerenciar a agenda diária, evitar choque de horários (double-booking), controlar serviços realizados por múltiplos barbeiros, calcular comissões e consolidar o faturamento diário com integridade transacional.
- **Público-alvo / Usuários:**
  - **Clientes:** Agendam serviços, consultam histórico e status.
  - **Barbeiros:** Consultam sua agenda, marcam início/conclusão de serviços.
  - **Administrador / Dono da Barbearia:** Gerencia serviços, preços, comissões, relatórios de faturamento e auditoria.

---

## 2. Divisão da Equipe por Etapas e Entregas

A equipe optou pela divisão modular de responsabilidade por etapa do projeto, garantindo liderança clara em cada ciclo de entrega, mantendo o alinhamento conjunto para a defesa oral final.

```
       [Etapa 1: Checkpoint 1]               [Etapa 2: Checkpoint 2]              [Etapa 3: Entrega Final]
         Líder: ENDREW                         Líder: IAGO                          Líder: FELIPE
      📅 Prazo: 16/11/2026                  📅 Prazo: 30/11/2026                 📅 Prazo: 07/12/2026
 ┌───────────────────────────────┐     ┌───────────────────────────────┐    ┌───────────────────────────────┐
 │ • Proposta & Escopo Escrito   │     │ • DDL & Dados de Teste Carga  │    │ • Pacote SQL/PLSQL Completo   │
 │ • Modelagem DER (Conc./Lóg.)  │ ──> │ • Stored Procedures/Functions │ ──>│ • Aplicação / Interface       │
 │ • Script DDL Inicial (Oracle) │     │ • Tratamento de Exceções      │    │ • Relatório Técnico Final     │
 │ • Normalização 3FN            │     │ • Testes & Vídeo do Protótipo │    │ • Slides & Defesa Oral        │
 └───────────────────────────────┘     └───────────────────────────────┘    └───────────────────────────────┘
```

### Detalhamento das Responsabilidades

| Integrante | Etapa Liderada | Prazo | O que deve ser entregue (Moodle + Git) |
| :--- | :--- | :---: | :--- |
| **Endrew Gomes** | **Parte 1: Checkpoint 1** *(Proposta e Modelagem)* | **16/11/2026** | 1. **Documento de 1 a 2 páginas:** Descrição do problema, dores reais, usuários, escopo do sistema e papéis da equipe.<br>2. **Diagramas DER:** Modelo Conceitual e Lógico completo (pelo menos 6 tabelas em 3FN com PKs, FKs e cardinalidades).<br>3. **Script DDL inicial (`01_ddl.sql`):** Script reexecutável no Oracle (`DROP`/`CREATE`), sequences/identity, constraints (`NOT NULL`, `UNIQUE`, `CHECK`).<br>4. **Repositório Git configurado:** Link enviado no Moodle com as primeiras versões. |
| **Iago** | **Parte 2: Checkpoint 2** *(Protótipo Funcional e PL/SQL)* | **30/11/2026** | 1. **DDL e Dados Atualizados (`02_dados.sql`):** Script com massa de dados de teste realistas inserindo clientes, barbeiros, serviços e agendamentos.<br>2. **Regras de Negócio em PL/SQL (`04_plsql.sql`):** Implementação de pelo menos 1 procedure/function funcional com parâmetros IN/OUT, cursores/FOR loops.<br>3. **Tratamento de Exceções & Transações:** Predefinidas e definidas pelo usuário (`RAISE_APPLICATION_ERROR`), uso de `COMMIT` e `ROLLBACK`.<br>4. **Script de Testes (`05_testes_plsql.sql`):** Casos de teste que chamam os blocos PL/SQL e mostram validações funcionando.<br>5. **Demonstração do Protótipo:** Gravação de vídeo curto ou prints comprovando chamadas reais ao banco Oracle. |
| **Felipe** | **Parte 3: Entrega Final** *(Aplicação, Relatório e Defesa)* | **07/12/2026** | 1. **Completude Técnica Total:** 6+ tabelas, 5 consultas complexas com JOIN/agregação, 2 views, 2 procedures, 2 functions, triggers, package e segurança (usuário/roles).<br>2. **Aplicação / Interface Cliente (`app/`):** Interface (Web, CLI interativo ou Notebook) conectada ao Oracle executando o fluxo completo.<br>3. **Relatório Técnico Oficial:** Documento cobrindo arquitetura, decisões técnicas, limitações e a **Declaração formal de uso de IA**.<br>4. **Material de Apresentação:** Slides organizados (15 min de apresentação) e preparação da equipe para a **Defesa Oral Individual** (10 min de arguição com a docente).<br>5. **Autoavaliação e Avaliação por Pares:** Submissão dos formulários exigidos pelo edital no Moodle. |

> **Atenção sobre a Defesa Oral Individual (Docente Sorteará Trechos de Código):**  
> Embora cada um lidere uma parte, o edital prevê que a nota individual depende do domínio que cada estudante demonstra sobre todo o código. Todos devem acompanhar e testar as entregas uns dos outros.

---

## 3. Modelo do Banco de Dados — Barbearia (Proposta Inicial)

Para cumprir a exigência de **ao menos 6 tabelas em 3FN** com regras reais de negócio:

```
[TB_CLIENTE] 1 ──── < N [TB_AGENDAMENTO] N > ──── 1 [TB_BARBEIRO]
                               │
                               │ 1
                               │
                               ▼ N
                     [TB_ITEM_AGENDAMENTO] N > ──── 1 [TB_SERVICO]
                               │
                               │ 1 (opcional / 1:1 com status concluído)
                               ▼
                       [TB_PAGAMENTO]
```

### Tabelas Principais (3FN):
1. `TB_CLIENTE`:
   * `id_cliente` (PK, Number)
   * `nome` (Varchar2(100), Not Null)
   * `telefone` (Varchar2(20), Not Null, Unique)
   * `email` (Varchar2(100), Unique)
   * `data_cadastro` (Date, Not Null)
2. `TB_BARBEIRO`:
   * `id_barbeiro` (PK, Number)
   * `nome` (Varchar2(100), Not Null)
   * `telefone` (Varchar2(20), Not Null)
   * `percentual_comissao` (Number(5,2), Check entre 0 e 100)
   * `ativo` (Char(1), Check 'S' ou 'N')
3. `TB_SERVICO`:
   * `id_servico` (PK, Number)
   * `nome` (Varchar2(80), Not Null, Unique)
   * `descricao` (Varchar2(255))
   * `preco` (Number(8,2), Check > 0)
   * `duracao_minutos` (Number(4), Check > 0)
4. `TB_AGENDAMENTO`:
   * `id_agendamento` (PK, Number)
   * `id_cliente` (FK -> TB_CLIENTE)
   * `id_barbeiro` (FK -> TB_BARBEIRO)
   * `data_hora_inicio` (Date / Timestamp, Not Null)
   * `data_hora_fim` (Date / Timestamp, Not Null)
   * `status` (Varchar2(20), Check em: 'AGENDADO', 'EM_ANDAMENTO', 'CONCLUIDO', 'CANCELADO')
   * `observacoes` (Varchar2(255))
5. `TB_ITEM_AGENDAMENTO`:
   * `id_item` (PK, Number)
   * `id_agendamento` (FK -> TB_AGENDAMENTO)
   * `id_servico` (FK -> TB_SERVICO)
   * `preco_cobrado` (Number(8,2), Not Null)
6. `TB_PAGAMENTO`:
   * `id_pagamento` (PK, Number)
   * `id_agendamento` (FK -> TB_AGENDAMENTO, Unique)
   * `valor_total` (Number(8,2), Check > 0)
   * `valor_desconto` (Number(8,2), Default 0)
   * `valor_final` (Number(8,2), Check > 0)
   * `forma_pagamento` (Varchar2(30), Check em: 'PIX', 'DINHEIRO', 'CARTAO_DEBITO', 'CARTAO_CREDITO')
   * `data_pagamento` (Date, Not Null)
7. *(Desejável/Auditoria)* `TB_LOG_AUDITORIA`:
   * `id_log` (PK, Number)
   * `tabela_afetada` (Varchar2(30))
   * `operacao` (Varchar2(10))
   * `usuario_oracle` (Varchar2(50))
   * `data_hora` (Date)
   * `detalhes` (Varchar2(500))

---

## 4. Mapeamento das Rotinas PL/SQL (Para Checkpoint 2 e Final)

* **Procedures Obrigatórias:**
  1. `PRC_CRIAR_AGENDAMENTO`: Verifica conflito de horário para o mesmo barbeiro; insere o cabeçalho e calcula término com base na duração dos serviços. Dispara exceção com `RAISE_APPLICATION_ERROR(-20001, 'Horário indisponível para este barbeiro.')`.
  2. `PRC_CONCLUIR_ATENDIMENTO`: Valida se o agendamento existe e está 'AGENDADO' ou 'EM_ANDAMENTO', calcula o total dos itens, aplica descontos, registra o pagamento e atualiza status para 'CONCLUIDO' com `COMMIT`.
* **Functions Obrigatórias:**
  1. `FNC_CALCULAR_TOTAL_AGENDAMENTO(p_id_agendamento)`: Cursor percorrendo `TB_ITEM_AGENDAMENTO` para calcular e retornar a soma dos serviços.
  2. `FNC_CALCULAR_COMISSAO_BARBEIRO(p_id_barbeiro, p_mes, p_ano)`: Calcula o montante de comissão devida ao barbeiro em determinado período.
* **Views Obrigatórias:**
  1. `VW_AGENDA_DO_DIA`: Lista os agendamentos do dia atual com nomes do cliente, barbeiro, serviços e status formatado.
  2. `VW_FATURAMENTO_MENSAL_BARBEIRO`: Visão agregada com `SUM`, `COUNT` e `GROUP BY` por profissional e mês.

---

## 5. Log de Atualizações e Decisões

| Data | Autor | Descrição da Atualização |
| :--- | :--- | :--- |
| **15/11/2026** | Antigravity | Criação do arquivo de contexto com base no edital oficial obtido via Google Drive. |
| **15/11/2026** | Antigravity / Endrew | Definição do tema oficial (**Barbearia**) e mapeamento das responsabilidades por etapa: **Endrew** (Checkpoint 1), **Iago** (Checkpoint 2) e **Felipe** (Checkpoint 3 / Final). |
