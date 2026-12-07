# Sistema de Barbearia — Banco de Dados 2 (ARQDBA2)

Sistema de Agendamento e Ordens de Serviço para Barbearia com **Oracle Database**, **PL/SQL** e **Aplicação Web/CLI em Python (`python-oracledb`)**. Projeto final da disciplina **ARQDBA2** (Tecnologia em Sistemas para Internet — IFSP Câmpus Araraquara, 2º semestre de 2026). **Docente:** Profª Renata Maria Porto Vanni.

## Equipe e Liderança por Etapa

| Integrante | Liderança | Prazo | Foco |
| :--- | :--- | :---: | :--- |
| **Endrew Gomes** | Checkpoint 1 | 16/11/2026 | Proposta, DER em 3FN (`barbearia.dbml`) e DDL Oracle |
| **Iago** | Checkpoint 2 | 30/11/2026 | Carga de dados, PL/SQL inicial, exceções, testes e concorrência |
| **Felipe** | Entrega Final | 07/12/2026 | Views, consultas SQL, `FNC_CALCULAR_COMISSAO_BARBEIRO`, triggers/package, roles, aplicação Web/CLI, relatório e apresentação |

## Estado das Entregas

| Etapa | Estado | Principais Documentos e Entregáveis |
| :--- | :--- | :--- |
| **CP1** | Concluído | [Proposta](docs/proposta_checkpoint1.md), [DBML](docs/der/barbearia.dbml), [DER/Dicionário](docs/der/README.md), [DDL](sql/01_ddl.sql) |
| **CP2** | Concluído e validado | [Escopo e rubrica](docs/checkpoint2.md), [Suíte CP2 (91 testes)](sql/05_testes_plsql.sql), [Demo](sql/06_demo_checkpoint2.sql) |
| **Entrega Final** | **Concluído e validado no Oracle 23ai Free** | [Relatório Técnico Final](docs/relatorio_tecnico_final.md), [Manual de Execução e Apresentação](docs/manual_apresentacao.md), [Slides](docs/slides_apresentacao.md), [Aplicação Web/CLI](app/) |

## Requisitos Técnicos Atendidos (Edital)

- **Modelagem 3FN:** 8 tabelas com chaves primárias (`IDENTITY`), chaves estrangeiras, `UNIQUE`, `CHECK`, `NOT NULL` e 3 índices justificados ([`01_ddl.sql`](sql/01_ddl.sql)).
- **Consultas e Views ([`03_consultas_views.sql`](sql/03_consultas_views.sql)):** 2 views (`VW_AGENDA_DO_DIA`, `VW_FATURAMENTO_MENSAL_BARBEIRO`) e 6 consultas com `JOIN`, `LEFT OUTER JOIN`, agregação/`HAVING`, subconsultas escalares/`NOT EXISTS` e operador de conjunto (`UNION ALL`).
- **PL/SQL ([`04_plsql.sql`](sql/04_plsql.sql)):**
  - **2 Functions:** `FNC_CALCULAR_TOTAL_AGENDAMENTO` (cursor `FOR` implícito) e `FNC_CALCULAR_COMISSAO_BARBEIRO` (cursor explícito).
  - **2+ Procedures:** `PRC_CRIAR_AGENDAMENTO` (serialização por barbeiro com `FOR UPDATE` e exceção `e_conflito` -> `-20001`), `PRC_CONCLUIR_ATENDIMENTO`, `PRC_INICIAR_ATENDIMENTO`, `PRC_CANCELAR_ATENDIMENTO` e `PRC_REGISTRAR_ERRO_LOG` (`PRAGMA AUTONOMOUS_TRANSACTION`).
  - **Itens Desejáveis:** Package `PKG_BARBEARIA` agrupando a API e triggers DML (`TRG_AUDITORIA_AGENDAMENTO` e `TRG_AUDITORIA_PAGAMENTO`) gravando em `TB_LOG_AUDITORIA`.
- **Segurança ([`10_seguranca.sql`](sql/10_seguranca.sql)):** roles `RL_BARBEARIA_LEITURA` e `RL_BARBEARIA_OPERACAO` com separação de perfis e menor privilégio (nenhuma senha armazenada no repositório).
- **Aplicação Integrada (`app/`):** Interface Web (`app/server.py` + `app/static/index.html`) e CLI (`app/cli_demo.py`) conectadas ao Oracle via `python-oracledb` (modo Thin).

## Como Executar do Zero

Consulte o passo a passo completo (incluindo comando Docker para Oracle local e roteiro cronometrado de 15 min) em **[docs/manual_apresentacao.md](docs/manual_apresentacao.md)**.

### Ordem oficial dos scripts SQL
1. [`sql/01_ddl.sql`](sql/01_ddl.sql) — recria as 8 tabelas, constraints, índices e comentários
2. [`sql/02_dados.sql`](sql/02_dados.sql) — carrega a massa inicial (data-base `2026-11-30`)
3. [`sql/03_consultas_views.sql`](sql/03_consultas_views.sql) — cria as 2 views e executa as 6 consultas analíticas
4. [`sql/04_plsql.sql`](sql/04_plsql.sql) — compila `PKG_BARBEARIA`, functions, procedures e triggers DML
5. [`sql/10_seguranca.sql`](sql/10_seguranca.sql) — aplica as roles `RL_BARBEARIA_LEITURA` e `RL_BARBEARIA_OPERACAO`
6. [`sql/07_verificar_objetos.sql`](sql/07_verificar_objetos.sql) — valida `USER_OBJECTS` e `USER_ERRORS`

Para executar tudo em sequência no `sqlplus`, utilize [`sql/00_instalar_tudo.sql`](sql/00_instalar_tudo.sql), ou rode via Python sem precisar de `sqlplus`:

```bash
python3 -m pip install -r app/requirements.txt
cp app/.env.example app/.env   # preencha usuario, senha e DSN locais
python3 app/setup_db.py --testes
python3 app/server.py                  # abre a aplicacao web padrao em http://127.0.0.1:8080
streamlit run app/streamlit_app.py     # abre a interface em Streamlit (http://127.0.0.1:8501)
```

## Estrutura do Repositório

```text
CONTEXTO.md                          Acompanhamento e log de decisoes
README.md                            Guia principal e ordem de execucao
.streamlit/config.toml               Tema visual escuro e dourado da Barbearia
app/
  .env.example                       Modelo de variaveis de ambiente (sem senhas)
  requirements.txt                   Dependencias Python (oracledb, streamlit, pandas, plotly)
  db.py                              Conexao Thin Mode e parser de erros ORA
  barbearia_service.py               Camada de servicos Oracle PL/SQL e simulador demo
  streamlit_app.py                   Interface Streamlit padrao barbearia
  setup_db.py                        Instalador/executor SQL e testes via Python
  cli_demo.py                        CLI interativo e demonstracao automatizada
  server.py                          Servidor Web e API REST integrada ao Oracle
  static/index.html                  Interface Web da Barbearia para apresentacao
docs/
  relatorio_tecnico_final.md         Relatorio oficial (arquitetura, decisoes e IA)
  manual_apresentacao.md             Manual de execucao, roteiro 15 min e defesa oral
  slides_apresentacao.md             Roteiro slide a slide para o seminario
  proposta_checkpoint1.md            Proposta original (CP1)
  checkpoint2.md                     Contratos, mapa de erros e decisoes (CP2)
  der/                               Modelagem DBML, Mermaid e dicionario 3FN
  edital/                            PDF oficial da avaliacao
sql/
  00_instalar_tudo.sql               Instalador completo oficial da Entrega Final
  00_reset_instalar_checkpoint2.sql  Instalador legado do CP2 (atualizado)
  01_ddl.sql                         8 tabelas, constraints, indices e comentarios
  02_dados.sql                       Massa ficticia (data-base 30/11/2026)
  03_consultas_views.sql             2 views + 6 consultas SQL analiticas
  04_plsql.sql                       PKG_BARBEARIA, 2 functions, 2+ procedures e 2 triggers
  05_testes_plsql.sql                Suite CP2 (91 verificacoes com rollback)
  06_demo_checkpoint2.sql            Prototipo em script PL/SQL
  07_verificar_objetos.sql           Validacao de catalogo (USER_OBJECTS / USER_ERRORS)
  08_concorrencia_sessao_a.sql       Teste concorrente em duas sessoes (A)
  09_concorrencia_sessao_b.sql       Teste concorrente em duas sessoes (B)
  10_seguranca.sql                   Roles de privilegios minimos (leitura e operacao)
  11_testes_entrega_final.sql        Suite da Entrega Final (16 verificacoes)
```
