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
| **Felipe** | **Parte 3: Entrega Final** *(Aplicação, Relatório e Defesa)* | **07/12/2026** | 1. **Completude Técnica Total:** 6+ tabelas, 5 consultas complexas com JOIN/agregação, 2 views, 2 procedures, 2 functions e segurança (usuário/roles). Trigger de DML e package são desejáveis, não obrigatórios (edital, seção 3).<br>2. **Aplicação / Interface Cliente (`app/`):** Interface (Web, CLI interativo ou Notebook) conectada ao Oracle executando o fluxo completo.<br>3. **Relatório Técnico Oficial:** Documento cobrindo arquitetura, decisões técnicas, limitações e a **Declaração formal de uso de IA**.<br>4. **Material de Apresentação:** Slides organizados (15 min de apresentação) e preparação da equipe para a **Defesa Oral Individual** (10 min de arguição com a docente).<br>5. **Autoavaliação e Avaliação por Pares:** Submissão dos formulários exigidos pelo edital no Moodle. |

> **Atenção sobre a Defesa Oral Individual (Docente Sorteará Trechos de Código):**  
> Embora cada um lidere uma parte, o edital prevê que a nota individual depende do domínio que cada estudante demonstra sobre todo o código. Todos devem acompanhar e testar as entregas uns dos outros.

---

## 3. Modelo efetivo e revisão do CP1

O [DDL Oracle](sql/01_ddl.sql) define os nomes e tipos implementados; o [DER e dicionário](docs/der/README.md) e o [DBML](docs/der/barbearia.dbml) representam as mesmas oito tabelas: `TB_CLIENTE`, `TB_BARBEIRO`, `TB_CATEGORIA_SERVICO`, `TB_SERVICO`, `TB_AGENDAMENTO`, `TB_ITEM_AGENDAMENTO`, `TB_PAGAMENTO` e `TB_LOG_AUDITORIA`.

- Horários são `DATE`. Duração em minutos é convertida por divisão por 1440.
- Pagamento usa `valor_bruto`, `valor_desconto` e `valor_pago`; não existem `valor_total` ou `valor_final`.
- Auditoria usa `tabela`, `operacao`, `usuario_oracle`, `data_hora` e `detalhes`; não existe `tabela_afetada`.
- Pagamento referencia diretamente o agendamento, com unicidade de `id_agendamento`. Nome e telefone de barbeiro não são únicos.
- IDs são `GENERATED ALWAYS AS IDENTITY`; obtenção por `RETURNING INTO`, sem valores fixos ou suposição de continuidade.
- Estrutura e constraints permanentes do CP1 foram preservadas. Regras entre tabelas (reserva, itens e pagamento na conclusão) são aplicadas pelas rotinas.

**Feedback da docente:** feedback do CP1 não fornecido. As correções acima resultam de revisão técnica, não de retorno atribuído à docente.

## 4. Estado do CP2 e planejamento da entrega final

**Líder CP2: Iago. Prazo: 30/11/2026.** Carga, duas procedures, uma function, testes e protótipo em modo script implementados e **validados no Oracle local em 29/11/2026**. SQL*Plus executou a instalação, duas rodadas da suíte (91 verificações cada) e duas demos; concorrência foi aprovada com duas conexões python-oracledb independentes. USER_ERRORS vazio; três rotinas VALID; massa final preservada e sem resíduos de testes. Vídeo/prints, revisão pela equipe e Moodle pendentes. [Resultados reais](docs/evidencias/checkpoint2/validacao_oracle.md) e [rubrica](docs/checkpoint2.md).

Rotinas entregues:

1. `FNC_CALCULAR_TOTAL_AGENDAMENTO`: cursor FOR sobre os preços históricos; distingue agendamento inexistente e sem itens; somente leitura.
2. `PRC_CRIAR_AGENDAMENTO`: valida cadastros/coleção, bloqueia a linha do barbeiro, verifica intervalos, insere cabeçalho e itens; conflito `-20001`.
3. `PRC_CONCLUIR_ATENDIMENTO`: bloqueia agendamento, valida status/desconto/forma, grava pagamento e conclui atomicamente.

**Decisão transacional atual:** procedures estabelecem SAVEPOINT, desfazem sua operação com ROLLBACK TO e propagam o erro. O chamador decide COMMIT/ROLLBACK. Substitui o planejamento inicial de COMMIT dentro de `PRC_CONCLUIR_ATENDIMENTO`, permitindo compor operações e preservar trabalho anterior do chamador. Auditoria permanece reservada, sem trigger ou subsistema adicional no CP2.

O mínimo do CP2 no edital é **uma procedure ou function**, com parâmetros, cursor/FOR e exceções. Duas procedures e uma function são escolha desta implementação. O protótipo CP2 contém chamadas reais às rotinas e consultas de seus resultados; a aplicação cliente completa fica para a entrega final.

Pendências finais sob liderança de Felipe (07/12/2026) — **Concluídas e validadas em Oracle 23ai Free em 06/12/2026:**

- Segunda function entregue: `FNC_CALCULAR_COMISSAO_BARBEIRO(p_id_barbeiro, p_mes, p_ano)` com cursor explícito e validação de parâmetros.
- Seis consultas relevantes e duas views entregues em [`sql/03_consultas_views.sql`](sql/03_consultas_views.sql): `VW_AGENDA_DO_DIA` e `VW_FATURAMENTO_MENSAL_BARBEIRO` (cobrindo `JOIN`, `LEFT OUTER JOIN`, `HAVING`, subconsultas e `UNION ALL`).
- Itens desejáveis entregues em [`sql/04_plsql.sql`](sql/04_plsql.sql): package `PKG_BARBEARIA` (incluindo `PRC_INICIAR_ATENDIMENTO`, `PRC_CANCELAR_ATENDIMENTO` e `PRC_REGISTRAR_ERRO_LOG` com `PRAGMA AUTONOMOUS_TRANSACTION`) e triggers DML `TRG_AUDITORIA_AGENDAMENTO` / `TRG_AUDITORIA_PAGAMENTO`.
- Segurança entregue em [`sql/10_seguranca.sql`](sql/10_seguranca.sql): roles `RL_BARBEARIA_LEITURA` e `RL_BARBEARIA_OPERACAO` com menor privilégio e sem credenciais no repositório.
- Aplicação cliente integrada entregue em `app/` (Web App `app/server.py` + `app/static/index.html`, CLI `app/cli_demo.py` e instalador Python `app/setup_db.py`).
- Documentação final entregue: [Relatório Técnico Final](docs/relatorio_tecnico_final.md), [Manual de Apresentação e Execução](docs/manual_apresentacao.md), [Roteiro de Slides](docs/slides_apresentacao.md) e suíte [`sql/11_testes_entrega_final.sql`](sql/11_testes_entrega_final.sql) (16/16 aprovadas + 91/91 do CP2).
- Restam apenas atividades acadêmicas presenciais/Moodle: envio dos arquivos/links, apresentação do seminário (15 min + 10 min defesa oral), autoavaliação e avaliação por pares.

Uso de IA: Antigravity (Google DeepMind / Gemini) no CP1 e na Entrega Final; Codex (OpenAI) no CP2 — tudo formalmente declarado em [docs/relatorio_tecnico_final.md](docs/relatorio_tecnico_final.md).

---

## 5. Log de Atualizações e Decisões

| Data | Autor | Descrição da Atualização |
| :--- | :--- | :--- |
| **15/11/2026** | Antigravity | Criação do arquivo de contexto com base no edital oficial obtido via Google Drive. |
| **15/11/2026** | Antigravity / Endrew | Definição do tema oficial (**Barbearia**) e mapeamento das responsabilidades por etapa: **Endrew** (Checkpoint 1), **Iago** (Checkpoint 2) e **Felipe** (Checkpoint 3 / Final). |
| **29/11/2026** | Iago / Felipe | Implementação e validação do Checkpoint 2 (carga, PL/SQL, 91 testes, demo e concorrência). |
| **06/12/2026** | Antigravity / Equipe | Finalização completa da Entrega Final: views/consultas (`03`), `FNC_CALCULAR_COMISSAO_BARBEIRO`, `PKG_BARBEARIA`, triggers DML, roles (`10`), suíte final (`11`), aplicação Web/CLI (`app/`), relatório técnico, manual de execução e slides. |

