# Relatório Técnico Final — Sistema de Agendamento e Ordens de Serviço para Barbearia

**Curso:** Tecnologia em Sistemas para Internet (TSI) — IFSP Câmpus Araraquara  
**Disciplina:** Banco de Dados 2 (ARQDBA2)  
**Docente:** Profª Renata Maria Porto Vanni  
**Data:** 07/12/2026  
**Repositório:** [EndrewGomess/ARQDBA2](https://github.com/EndrewGomess/ARQDBA2)

---

## 1. Identificação da Equipe e Divisão de Papéis

| Integrante | Liderança | Etapa | Principais Entregas |
| :--- | :--- | :---: | :--- |
| **Endrew Gomes** | Checkpoint 1 | 16/11/2026 | Proposta do problema, modelagem conceitual e lógica (DBML/DER em 3FN) e script DDL reexecutável (`01_ddl.sql`). |
| **Iago** | Checkpoint 2 | 30/11/2026 | Carga de dados fictícia (`02_dados.sql`), regras iniciais em PL/SQL (`PRC_CRIAR_AGENDAMENTO`, `PRC_CONCLUIR_ATENDIMENTO`, `FNC_CALCULAR_TOTAL_AGENDAMENTO`), suíte de 91 testes (`05_testes_plsql.sql`), demo e testes de concorrência (`08`/`09`). |
| **Felipe** | Entrega Final | 07/12/2026 | Segunda function (`FNC_CALCULAR_COMISSAO_BARBEIRO`), 2 views e consultas analíticas (`03_consultas_views.sql`), triggers DML e package (`PKG_BARBEARIA`), script de segurança por roles (`10_seguranca.sql`), aplicação Web/CLI (`app/`), testes finais (`11_testes_entrega_final.sql`), relatório, manual e slides. |

> Conforme previsto no edital, todos os integrantes revisaram e dominam a arquitetura completa para a defesa oral individual.

---

## 2. Problema Real, Usuários e Escopo

Barbearias de pequeno e médio porte costumam operar com agendas em papel ou mensagens informais, gerando quatro dores principais:
1. **Choque de horários (*double-booking*):** marcações sobrepostas para o mesmo barbeiro.
2. **Imprecisão de tempo e preço:** dificuldade para calcular o horário de término e o valor quando o cliente combina múltiplos serviços.
3. **Cálculo manual de comissões:** divergências no fechamento mensal entre o proprietário e os barbeiros.
4. **Falta de rastreabilidade:** ausência de histórico financeiro confiável e de trilha de auditoria.

### Perfis de Usuários
- **Clientes:** contratam um ou mais serviços e acompanham seus horários.
- **Barbeiros:** visualizam a agenda do dia, iniciam e concluem atendimentos e acompanham suas comissões.
- **Administrador / Proprietário:** gerencia catálogo, taxas de comissão, quitações de pagamento, relatórios analíticos e auditoria.

---

## 3. Arquitetura da Solução

A solução adota arquitetura centrada no banco de dados Oracle, concentrando regras de integridade transacional, cálculos financeiros e auditoria diretamente em SQL e PL/SQL:

1. **Camada de Estrutura e Dados (`sql/01_ddl.sql`, `sql/02_dados.sql`):** 8 tabelas em 3FN, constraints (`PK`, `FK`, `UNIQUE`, `CHECK`, `NOT NULL`), colunas `GENERATED ALWAYS AS IDENTITY`, 3 índices justificados e massa coerente com data-base `2026-11-30`.
2. **Camada Analítica (`sql/03_consultas_views.sql`):** 2 views (`VW_AGENDA_DO_DIA` e `VW_FATURAMENTO_MENSAL_BARBEIRO`) e 6 consultas cobrindo `JOIN`, `LEFT OUTER JOIN`, agregações (`GROUP BY`, `HAVING`), subconsultas escalares e `NOT EXISTS`, além de operador de conjunto (`UNION ALL`).
3. **Camada de Regras de Negócio (`sql/04_plsql.sql`):**
   - **`PKG_BARBEARIA`:** pacote que centraliza toda a lógica operacional (`PRC_CRIAR_AGENDAMENTO`, `PRC_INICIAR_ATENDIMENTO`, `PRC_CANCELAR_ATENDIMENTO`, `PRC_CONCLUIR_ATENDIMENTO`, `FNC_CALCULAR_TOTAL_AGENDAMENTO`, `FNC_CALCULAR_COMISSAO_BARBEIRO`, `PRC_REGISTRAR_ERRO_LOG`).
   - **Rotinas Standalone:** wrappers para `FNC_CALCULAR_TOTAL_AGENDAMENTO`, `FNC_CALCULAR_COMISSAO_BARBEIRO`, `PRC_CRIAR_AGENDAMENTO` e `PRC_CONCLUIR_ATENDIMENTO`, mantendo compatibilidade direta com SQL e com os contratos do CP2.
   - **Triggers DML:** `TRG_AUDITORIA_AGENDAMENTO` e `TRG_AUDITORIA_PAGAMENTO`, populando `TB_LOG_AUDITORIA` automaticamente em operações de `INSERT`, `UPDATE` e `DELETE`.
4. **Camada de Segurança (`sql/10_seguranca.sql`):** roles `RL_BARBEARIA_LEITURA` e `RL_BARBEARIA_OPERACAO` aplicando separação de perfis e princípio do menor privilégio.
5. **Camada de Aplicação (`app/`):** aplicação Web (`app/server.py` + `app/static/index.html`) e interface CLI (`app/cli_demo.py`) em Python com `python-oracledb` (modo Thin), além de instalador automatizado (`app/setup_db.py`).

---

## 4. Modelagem Final e Decisões de Normalização (3FN)

O modelo completo encontra-se em [docs/der/barbearia.dbml](der/barbearia.dbml) e [docs/der/README.md](der/README.md), composto por 8 tabelas:

| Tabela | Papel no Domínio | Chave Primária | Relacionamentos Principais |
| :--- | :--- | :--- | :--- |
| `TB_CLIENTE` | Cadastro de clientes | `id_cliente` | - |
| `TB_BARBEIRO` | Profissionais e `%` de comissão | `id_barbeiro` | - |
| `TB_CATEGORIA_SERVICO` | Categorias do catálogo | `id_categoria` | - |
| `TB_SERVICO` | Preço base e duração | `id_servico` | `FK -> TB_CATEGORIA_SERVICO` |
| `TB_AGENDAMENTO` | Ordem de serviço e reserva | `id_agendamento` | `FK -> TB_CLIENTE`, `TB_BARBEIRO` |
| `TB_ITEM_AGENDAMENTO` | Serviços por atendimento (N:N) | `id_item` | `FK -> TB_AGENDAMENTO`, `TB_SERVICO` |
| `TB_PAGAMENTO` | Quitação financeira (0..1) | `id_pagamento` | `FK + UK -> TB_AGENDAMENTO` |
| `TB_LOG_AUDITORIA` | Trilha de auditoria e erros | `id_log` | - |

### Conformidade até a 3FN e Decisões de Projeto
- **1FN:** Todos os atributos são atômicos; múltiplos serviços por visita foram normalizados em `TB_ITEM_AGENDAMENTO`.
- **2FN:** Todas as tabelas adotam PK simples via `GENERATED ALWAYS AS IDENTITY`, eliminando dependências parciais.
- **3FN:** `TB_CATEGORIA_SERVICO` separa nome e descrição da categoria de `TB_SERVICO`. Em `TB_ITEM_AGENDAMENTO`, a coluna `preco_cobrado` congela o preço vigente no momento da reserva, evitando que reajustes futuros em `TB_SERVICO.preco` alterem o histórico financeiro.
- **Datas e Durações:** Horários são armazenados como `DATE` e a duração em minutos é convertida por `minutos / 1440`.
- **Índices Justificados:** `IDX_AGEND_BARBEIRO_DATA` otimiza a checagem de conflitos de agenda; `IDX_AGEND_CLIENTE_DATA` otimiza o histórico por cliente; `IDX_PAGAMENTO_DATA` acelera relatórios e comissões mensais.

---

## 5. Decisões Técnicas: PL/SQL, Concorrência, Exceções e Segurança

### Controle Transacional e Concorrência
- **Serialização por profissional (`SELECT ... FOR UPDATE`):** Em `PRC_CRIAR_AGENDAMENTO`, o banco bloqueia a linha do barbeiro em `TB_BARBEIRO` **antes** de consultar sobreposição de intervalos (`p_inicio < data_hora_fim AND v_fim > data_hora_inicio` com `status <> 'CANCELADO'`). Sob isolamento `READ COMMITTED`, uma segunda sessão concorrente aguarda o `COMMIT` ou `ROLLBACK` da primeira e, ao prosseguir, enxerga a reserva confirmada (validado com duas sessões independentes).
- **Atomicidade com `SAVEPOINT` e `COMMIT` no chamador:** As procedures estabelecem `SAVEPOINT` na entrada (`sp_cp2_criar`, `sp_cp2_concluir`, `sp_pkg_iniciar`, `sp_pkg_cancelar`) e executam `ROLLBACK TO` em qualquer exceção antes de propagá-la. Nenhum `COMMIT` ocorre dentro das procedures de negócio, permitindo compor operações e preservar alterações anteriores do chamador.
- **Auditoria Transacional vs. Log Autônomo:** As triggers `TRG_AUDITORIA_AGENDAMENTO` e `TRG_AUDITORIA_PAGAMENTO` participam da transação normal (se a operação sofrer rollback, o log não registra falso positivo). Já `PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG` utiliza `PRAGMA AUTONOMOUS_TRANSACTION` para persistir erros ocorridos na aplicação mesmo após o `ROLLBACK` da transação principal.

### Tratamento de Exceções
- **Predefinidas Oracle:** `NO_DATA_FOUND` (cadastros inexistentes), `COLLECTION_IS_NULL` (lista de serviços nula) e `DUP_VAL_ON_INDEX` (violação de unicidade).
- **Definida pelo usuário:** `e_conflito` declarada em `PRC_CRIAR_AGENDAMENTO`, disparada por `RAISE e_conflito` e convertida via `RAISE_APPLICATION_ERROR(-20001, ...)`.
- **Faixa de erros de negócio (`-20001` a `-20020`):** Mapeada e validada nas suítes `05_testes_plsql.sql` (91 asserções) e `11_testes_entrega_final.sql` (16 asserções).

### Segurança e Privilégios Mínimos
- `sql/10_seguranca.sql` cria duas roles sem armazenar nenhuma senha no repositório:
  - `RL_BARBEARIA_LEITURA`: apenas `SELECT` nas tabelas/views e `EXECUTE` nas functions de cálculo.
  - `RL_BARBEARIA_OPERACAO`: herda leitura e adiciona `INSERT`/`UPDATE` cadastral e `EXECUTE` nas procedures e em `PKG_BARBEARIA`, bloqueando `DROP`, `ALTER` e `DELETE` direto em registros financeiros e de auditoria.

---

## 6. Limitações Conhecidas e Evolução para Produção

1. **Bloqueio de DML direto:** Em ambiente acadêmico usando o usuário dono do esquema, um `INSERT`/`UPDATE` manual fora das procedures pode contornar a validação de sobreposição de agenda; em produção, os usuários finais devem operar exclusivamente via `RL_BARBEARIA_OPERACAO` (sem DML direto em `TB_AGENDAMENTO`, `TB_ITEM_AGENDAMENTO` e `TB_PAGAMENTO`).
2. **Regras de calendário e expediente:** O modelo atual não cadastra turnos de trabalho, intervalos de almoço ou feriados por barbeiro, nem bloqueia agendamentos retroativos por regra de negócio.
3. **Autenticação na camada Web:** A aplicação Web (`app/server.py`) foca na demonstração operacional integrada ao banco; em produção exigiria login por perfil, HTTPS e controle de sessão.
4. **Duração fixa na criação:** Alteração de serviços após o agendamento criado não possui API de edição de itens (exige cancelamento e nova reserva).

---

## 7. Declaração Formal de Uso de Inteligência Artificial

Em conformidade com a Seção 2 do edital da disciplina ARQDBA2, a equipe declara o uso das seguintes ferramentas de apoio:

| Etapa | Ferramenta de IA | Finalidade do Uso |
| :--- | :--- | :--- |
| **Checkpoint 1** | Antigravity (Google DeepMind / Gemini) | Apoio na estruturação conceitual do modelo DER em DBML, revisão de normalização até 3FN e boas práticas de DDL Oracle (registrado em [proposta_checkpoint1.md](proposta_checkpoint1.md)). |
| **Checkpoint 2** | Codex (OpenAI) | Apoio na implementação e revisão das rotinas PL/SQL iniciais, construção da suíte de testes (`05_testes_plsql.sql`), validação de concorrência e documentação do CP2 (registrado em [checkpoint2.md](checkpoint2.md)). |
| **Entrega Final** | Antigravity (Google DeepMind / Gemini) | Apoio na implementação da segunda function (`FNC_CALCULAR_COMISSAO_BARBEIRO`), views e consultas analíticas (`03_consultas_views.sql`), triggers/package (`PKG_BARBEARIA`), script de roles (`10_seguranca.sql`), aplicação Web/CLI (`app/`), testes finais (`11_testes_entrega_final.sql`) e consolidação do relatório e roteiro de apresentação. |

Todos os scripts SQL/PLSQL, consultas, regras transacionais e códigos da aplicação foram executados, testados em Oracle Database real e revisados pelos integrantes da equipe, que assumem integralmente a autoria técnica e a explicação na defesa oral individual.
