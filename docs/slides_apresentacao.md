# Roteiro de Slides — Seminário Final (15 min)
**Sistema de Agendamento e Ordens de Serviço para Barbearia — ARQDBA2**

---

### Slide 1 — Capa
- **Título:** Sistema de Agendamento e Ordens de Serviço para Barbearia
- **Subtítulo:** Banco de Dados Oracle, PL/SQL e Aplicação Integrada
- **Disciplina:** Banco de Dados 2 (ARQDBA2) — TSI / IFSP Câmpus Araraquara
- **Docente:** Profª Renata Maria Porto Vanni
- **Equipe:** Endrew Gomes (CP1 — Modelagem/DDL) · Iago (CP2 — PL/SQL/Testes) · Felipe (Final — App/Segurança/Relatório)

---

### Slide 2 — O Problema Real (Bloco 1: 3 min)
- Agendas manuais (papel / WhatsApp) em barbearias geram falhas operacionais diárias:
  1. **Double-booking:** dois clientes marcados no mesmo horário com o mesmo barbeiro.
  2. **Preços e tempos imprecisos:** dificuldade ao combinar múltiplos procedimentos (ex.: corte + barba + sobrancelha).
  3. **Comissões sem rastreio:** erros no fechamento mensal entre casa e profissionais.
  4. **Sem histórico nem auditoria:** reajuste no catálogo quebrava cálculos passados.

---

### Slide 3 — A Solução e Público-Alvo (Bloco 1: 3 min)
- **Usuários:** Clientes · Barbeiros · Administrador/Proprietário
- **Arquitetura:**
  - **Banco Oracle (3FN):** 8 tabelas, constraints, índices e integridade referencial.
  - **Camada Analítica:** 2 views + 6 consultas SQL complexas.
  - **Regras em PL/SQL:** Package `PKG_BARBEARIA`, 2 procedures, 2 functions, triggers DML de auditoria e log autônomo de erros.
  - **Segurança:** Roles de leitura (`RL_BARBEARIA_LEITURA`) e operação (`RL_BARBEARIA_OPERACAO`).
  - **Aplicação Web & CLI:** Python + `python-oracledb` conectando diretamente ao Oracle.

---

### Slide 4 — Modelagem: DER Final (Bloco 2: 3 min)
*(Inserir imagem exportada do `docs/der/barbearia.dbml` no dbdiagram.io ou diagrama Mermaid)*
- **8 Tabelas:**
  - Cadastros: `TB_CLIENTE`, `TB_BARBEIRO`, `TB_CATEGORIA_SERVICO`, `TB_SERVICO`
  - Operação: `TB_AGENDAMENTO`, `TB_ITEM_AGENDAMENTO` (N:N)
  - Financeiro e Auditoria: `TB_PAGAMENTO` (0..1 via UK em `id_agendamento`), `TB_LOG_AUDITORIA`

---

### Slide 5 — Normalização até a 3FN e Decisões de Projeto (Bloco 2: 3 min)
- **1FN:** Atributos atômicos; múltiplos serviços normalizados via `TB_ITEM_AGENDAMENTO`.
- **2FN:** PKs simples `GENERATED ALWAYS AS IDENTITY` (sem dependência parcial).
- **3FN:** `TB_CATEGORIA_SERVICO` desacoplada; `TB_ITEM_AGENDAMENTO.preco_cobrado` congela o preço histórico do serviço.
- **Boas decisões:** `DATE + minutos/1440`; índices `IDX_AGEND_BARBEIRO_DATA`, `IDX_AGEND_CLIENTE_DATA`, `IDX_PAGAMENTO_DATA`.

---

### Slide 6 — Camada SQL e Segurança (Bloco 2/3 transição)
- **Views:** `VW_AGENDA_DO_DIA` (`LISTAGG` + `LEFT OUTER JOIN`) e `VW_FATURAMENTO_MENSAL_BARBEIRO` (barbeiros sem movimento preservados).
- **Consultas SQL (`03_consultas_views.sql`):** `JOIN`, `HAVING`, `LEFT OUTER JOIN`, subconsulta escalar, `NOT EXISTS` e `UNION ALL` (receita realizada vs cancelada).
- **Menor Privilégio (`10_seguranca.sql`):** separação entre leitura e operação, sem `DROP`/`DELETE` financeiro direto e sem senhas no Git.

---

### Slide 7 — Arquitetura PL/SQL e Concorrência (Bloco 3: 6 min — introdução rápida)
- **`PKG_BARBEARIA`:** centraliza o ciclo de vida (`PRC_CRIAR_AGENDAMENTO`, `PRC_INICIAR_ATENDIMENTO`, `PRC_CANCELAR_ATENDIMENTO`, `PRC_CONCLUIR_ATENDIMENTO`, `FNC_CALCULAR_TOTAL_AGENDAMENTO`, `FNC_CALCULAR_COMISSAO_BARBEIRO`, `PRC_REGISTRAR_ERRO_LOG`).
- **Concorrência (`FOR UPDATE`):** trava a linha do barbeiro antes da checagem de conflito (`p_inicio < fim AND v_fim > inicio`).
- **Atomicidade:** `SAVEPOINT` na entrada + `ROLLBACK TO` no erro; `COMMIT` sob controle do chamador.
- **Auditoria:** Triggers DML transacionais + log autônomo de erros (`PRAGMA AUTONOMOUS_TRANSACTION`).

---

### Slide 8 — Roteiro da Demonstração ao Vivo (Bloco 3: 6 min)
*(Executar ao vivo em `http://127.0.0.1:8080`)*
1. Visão da agenda (`VW_AGENDA_DO_DIA`) e consulta `UNION ALL`.
2. Novo agendamento multi-serviço (`PRC_CRIAR_AGENDAMENTO`) + total (`FNC_CALCULAR_TOTAL_AGENDAMENTO`).
3. Simulação de **double-booking** -> exceção **`ORA-20001`**.
4. Iniciar (`EM_ANDAMENTO`) + Concluir com desconto (`PRC_CONCLUIR_ATENDIMENTO`) + validação **`ORA-20015`**.
5. Cálculo de comissão (`FNC_CALCULAR_COMISSAO_BARBEIRO`) + Trilha de auditoria (`TB_LOG_AUDITORIA`).

---

### Slide 9 — Cobertura de Testes Automatizados (Evidência)
- `05_testes_plsql.sql`: **91 verificações aprovadas** (fronteiras de horário, 3 formas de pagamento, `NO_DATA_FOUND`, `COLLECTION_IS_NULL`, `DUP_VAL_ON_INDEX`, `SAVEPOINT`/`ROLLBACK TO`).
- `11_testes_entrega_final.sql`: **16 verificações aprovadas** (comissão mensal, views, `PKG_BARBEARIA`, triggers DML e log autônomo).
- `08`/`09`: Concorrência validada com duas sessões Oracle independentes.

---

### Slide 10 — Lições Aprendidas: O que funciona em Produção (Bloco 4: 3 min)
- Regras críticas no banco evitam que múltiplos clientes/apps corrompam a agenda.
- `SELECT ... FOR UPDATE` por recurso (barbeiro) resolve corrida sem travar a barbearia inteira.
- Separação entre erro de transação (`ROLLBACK TO`) e auditoria autônoma garante rastreabilidade sem sujeira nos dados.
- Preço congelado no item protege relatórios retroativos.

---

### Slide 11 — Limitações e Próximos Passos (Bloco 4: 3 min)
- **Limitações atuais:**
  - Sem tabela de turnos/folgas/feriados do barbeiro.
  - DML direto pelo dono do schema contorna a API (mitigado em produção usando a role `RL_BARBEARIA_OPERACAO`).
  - App Web sem autenticação por perfil e HTTPS.
- **Evoluções futuras:** grade de disponibilidade por dia da semana, login JWT/sessão, notificações por WhatsApp/e-mail e deploy em nuvem.

---

### Slide 12 — Encerramento e Defesa Oral
- Obrigado!
- Repositório completo: `github.com/EndrewGomess/ARQDBA2`
- Abertos para a **Defesa Oral Individual (10 min)**.
