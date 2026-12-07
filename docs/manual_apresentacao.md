# Manual de Execução e Roteiro de Apresentação — Barbearia (ARQDBA2)

Guia prático para instalar, executar e apresentar o projeto em **15 minutos + 10 minutos de defesa oral**, atendendo a todas as exigências da disciplina.

---

## Parte 1 — Como Executar o Projeto do Zero (Setup para a Apresentação)

### 1.1 Pré-requisitos na Máquina de Apresentação
- **Python 3.10+**
- **Dependência Python única:** `oracledb` (modo Thin — **não** precisa instalar Oracle Instant Client)
- **Banco Oracle Database** (uma das opções abaixo):
  - **Opção A (Recomendada para apresentação offline/local):** Docker com `gvenzl/oracle-free:23-slim-faststart`
  - **Opção B:** Oracle Database / Oracle XE local já instalado
  - **Opção C:** Oracle FreeSQL / SQL Developer conectado ao esquema da equipe

### 1.2 Passo a Passo Rápido (Docker + Python Web App)

1. **Instalar a dependência Python:**
   ```bash
   python3 -m pip install -r app/requirements.txt
   ```

2. **Subir um Oracle Database local com Docker (se ainda não tiver um Oracle rodando):**
   *(Defina uma senha temporária apenas no terminal, sem gravar senhas no Git.)*
   ```bash
   export ORACLE_ADMIN_PASS="SuaSenhaAdminLocal"
   docker run -d --name arqdba2-oracle -p 1521:1521 -e ORACLE_PASSWORD="$ORACLE_ADMIN_PASS" gvenzl/oracle-free:23-slim-faststart
   ```
   Aguarde cerca de 20–35 segundos até o container ficar saudável (`docker ps` mostrando `healthy`).

3. **Criar o esquema próprio da equipe (`barbearia`) no PDB (`FREEPDB1`):**
   ```bash
   docker exec -i arqdba2-oracle sqlplus -s system/"$ORACLE_ADMIN_PASS"@localhost:1521/FREEPDB1 <<EOF
   CREATE USER barbearia IDENTIFIED BY "$ORACLE_ADMIN_PASS" QUOTA UNLIMITED ON USERS;
   GRANT CONNECT, RESOURCE, CREATE VIEW, CREATE ROLE TO barbearia;
   EXIT;
   EOF
   ```

4. **Configurar o arquivo `app/.env` (não versionado pelo `.gitignore`):**
   ```bash
   cp app/.env.example app/.env
   ```
   Edite `app/.env` preenchendo:
   ```env
   ORACLE_USER=barbearia
   ORACLE_PASSWORD=SuaSenhaAdminLocal
   ORACLE_DSN=localhost:1521/FREEPDB1
   APP_HOST=127.0.0.1
   APP_PORT=8080
   ```

5. **Instalar do zero todos os scripts no Oracle e rodar todas as suítes de testes:**
   - **Via Python (funciona mesmo sem `sqlplus` instalado no host):**
     ```bash
     python3 app/setup_db.py --testes
     ```
   - **Ou via `sqlplus` (na pasta `sql/`):**
     ```bash
     sqlplus barbearia@localhost:1521/FREEPDB1 @sql/00_instalar_tudo.sql
     ```
     E para rodar os testes no `sqlplus`:
     ```sql
     @@sql/05_testes_plsql.sql
     @@sql/06_demo_checkpoint2.sql
     @@sql/11_testes_entrega_final.sql
     ```

   **Resultado esperado:**
   - `8 tabelas, 2 views, 4 rotinas, 2 triggers e PKG_BARBEARIA (spec+body) VALID; 0 erros`
   - `05_testes_plsql.sql`: **91 verificações aprovadas**
   - `11_testes_entrega_final.sql`: **16 verificações aprovadas**

6. **Iniciar a Aplicação Web para a Demonstração ao Vivo:**
   ```bash
   python3 app/server.py
   ```
   Abra no navegador: **`http://127.0.0.1:8080`**

   *(Opcional — Demonstração via Terminal CLI, se preferir mostrar também no terminal:)*
   ```bash
   python3 app/cli_demo.py --auto
   ```

> **Dica antes de entrar na sala:** rode `python3 app/setup_db.py` (sem `--testes` ou depois dos testes) para garantir que os dados iniciais estejam limpos (10 clientes, 4 barbeiros, 7 serviços, 10 agendamentos, 3 pagamentos) e com o servidor `python3 app/server.py` já aberto no navegador.

---

## Parte 2 — Roteiro Cronometrado da Apresentação (15 min)

| Tempo | Bloco | Responsável Sugerido | Foco Principal |
| :---: | :--- | :--- | :--- |
| **0:00 – 3:00** | **1. Problema e Solução** | Endrew | Dores reais da barbearia, perfis de usuário e benefícios da solução |
| **3:00 – 6:00** | **2. Modelagem: DER Final e Normalização** | Endrew / Iago | 8 tabelas, cardinalidades, 1FN/2FN/3FN e preço congelado |
| **6:00 – 12:00** | **3. Demonstração ao Vivo** | Felipe / Iago | Fluxo completo no app + SQL/PL/SQL: procedures, functions, triggers e exceções |
| **12:00 – 15:00** | **4. Lições e Limitações** | Felipe | O que funciona bem em produção e o que precisaria evoluir |

### Bloco 1: Problema e Solução (3 min)
- **Quem sofre:** pequenos salões/barbearias que agendam por caderno ou WhatsApp, clientes que perdem tempo por choque de horários e barbeiros autônomos que dependem de fechamento manual de comissões.
- **As 4 dores resolvidas:**
  1. Impedir *double-booking* (choque de horário no mesmo barbeiro) com controle transacional real no banco.
  2. Calcular automaticamente duração total e valor de múltiplos serviços combinados.
  3. Congelar preços cobrados no ato do atendimento (protegido contra reajustes futuros do catálogo).
  4. Consolidar faturamento, comissões e trilha de auditoria.

### Bloco 2: Modelagem — DER Final e Normalização (3 min)
- Exibir o diagrama DER ([`docs/der/README.md`](der/README.md) ou dbdiagram.io com [`docs/der/barbearia.dbml`](der/barbearia.dbml)).
- Destacar as **8 tabelas**: `TB_CLIENTE`, `TB_BARBEIRO`, `TB_CATEGORIA_SERVICO`, `TB_SERVICO`, `TB_AGENDAMENTO`, `TB_ITEM_AGENDAMENTO`, `TB_PAGAMENTO` e `TB_LOG_AUDITORIA`.
- Explicar a **normalização até a 3FN**:
  - **1FN:** ausência de colunas repetitivas; múltiplos serviços vivem em `TB_ITEM_AGENDAMENTO`.
  - **2FN:** todas as PKs são simples (`GENERATED ALWAYS AS IDENTITY`), sem dependência parcial.
  - **3FN:** `TB_CATEGORIA_SERVICO` separa descrição de categoria de `TB_SERVICO`; `TB_ITEM_AGENDAMENTO.preco_cobrado` armazena o preço histórico do momento do atendimento sem depender transitivamente de reajustes no catálogo.

### Bloco 3: Demonstração ao Vivo (6 min) — Passo a Passo na Tela
Com `http://127.0.0.1:8080` aberto (mostrando no cabeçalho `Oracle 23.26... · Schema BARBEARIA`):

1. **[1 min] Agenda e Consultas (`VW_AGENDA_DO_DIA` e SQL):**
   - Na aba **Agenda & OS**, mostrar os agendamentos iniciais carregados via view `VW_AGENDA_DO_DIA` (status `AGENDADO`, `EM_ANDAMENTO`, `CONCLUIDO`, `CANCELADO`).
   - Clicar na aba **Consultas Analíticas** e executar rapidamente uma consulta com `LEFT OUTER JOIN` ou `UNION ALL` (*Receita Realizada vs Cancelada*).

2. **[1 min 30s] Criar Agendamento + Function de Total (`PRC_CRIAR_AGENDAMENTO` + `FNC_CALCULAR_TOTAL_AGENDAMENTO`):**
   - Ir para a aba **Novo Agendamento**.
   - Escolher um cliente, barbeiro ativo (ex.: Rafael Martins), data `07/12/2026 14:00` e marcar 2 serviços (*Corte tradicional* + *Barba completa*).
   - Clicar em **"Agendar no Oracle (COMMIT)"**.
   - Mostrar no Console Oracle do topo o ID gerado via `OUT` (`RETURNING INTO`) e o total calculado por `FNC_CALCULAR_TOTAL_AGENDAMENTO` (R$ 70,00).

3. **[1 min] Exceção de Negócio ao Vivo (`ORA-20001` Double-Booking):**
   - Ainda na aba **Novo Agendamento**, clicar em **"Simular Conflito de Horario (-20001)"** (ou escolher um horário sobreposto ao do mesmo barbeiro).
   - Mostrar o erro real vindo do Oracle: **`ORA-20001: Horario indisponivel para este barbeiro`** (disparado pela exceção de usuário `e_conflito` após `ROLLBACK TO sp_cp2_criar` e gravado no log autônomo).

4. **[1 min 30s] Ciclo de Vida, Quitação e Exceção Financeira (`PKG_BARBEARIA` + `PRC_CONCLUIR_ATENDIMENTO`):**
   - Voltar à aba **Agenda & OS**.
   - No agendamento recém-criado, clicar em **Iniciar** (`PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO` -> muda para `EM_ANDAMENTO`).
   - Clicar em **Concluir** -> primeiro testar rapidamente um desconto inválido (ex.: `100` maior que o bruto `70`) para mostrar **`ORA-20015`** sem alterar o banco; depois informar desconto `5`, forma `PIX` e confirmar -> mostrar `valor_pago` (`OUT`) = R$ 65,00 e status `CONCLUIDO`.

5. **[1 min] Comissão e Auditoria (`FNC_CALCULAR_COMISSAO_BARBEIRO` + Triggers DML):**
   - Ir para **Comissões & Faturamento**: calcular comissão do barbeiro para `12/2026` chamando `FNC_CALCULAR_COMISSAO_BARBEIRO` e mostrar a view `VW_FATURAMENTO_MENSAL_BARBEIRO`.
   - Ir para **Auditoria & Erros (`TB_LOG_AUDITORIA`)**: provar que todas as inserções e mudanças de status (`AGENDADO -> EM_ANDAMENTO -> CONCLUIDO`), o pagamento e o erro `-20001` foram registrados automaticamente pelas triggers e pelo log autônomo!

### Bloco 4: Lições e Limitações (3 min)
- **O que daria certo em produção:**
  - Serialização por barbeiro com `SELECT ... FOR UPDATE` impede corrida entre dois atendentes simultâneos.
  - `SAVEPOINT` + `ROLLBACK TO` sem `COMMIT` interno permite compor transações complexas mantendo atomicidade.
  - `preco_cobrado` congelado garante integridade contábil histórica.
  - Separação de perfis (`RL_BARBEARIA_LEITURA` / `RL_BARBEARIA_OPERACAO`) protege tabelas financeiras e de auditoria.
- **Limitações / O que daria errado se fosse para produção sem evolução:**
  - Ausência de controle de horário de funcionamento, folgas e feriados (hoje aceita agendar às 03h da manhã ou no passado).
  - Acesso direto ao schema dono permitiria `INSERT` manual fora da procedure; em produção, a aplicação deve conectar usando apenas `RL_BARBEARIA_OPERACAO`.
  - Interface Web atual não possui login por perfil (cliente vs barbeiro vs admin) nem HTTPS.

---

## Parte 3 — Preparação para a Defesa Oral Individual (10 min)

Perguntas prováveis da docente (conforme Seção 6 do Edital) e respostas diretas:

1. **"Por que `PRC_CRIAR_AGENDAMENTO` / `PRC_CONCLUIR_ATENDIMENTO` é procedure e `FNC_CALCULAR_TOTAL_AGENDAMENTO` / `FNC_CALCULAR_COMISSAO_BARBEIRO` é function?"**
   - *Resposta:* As procedures executam operações de escrita (DML) com alteração de estado no banco (`INSERT`/`UPDATE`), controle transacional por `SAVEPOINT` e retorno via parâmetro `OUT`. Já as functions são **somente leitura** (não alteram dados nem executam `COMMIT`/`ROLLBACK`), retornando um valor numérico calculado que pode inclusive ser chamado diretamente dentro de consultas `SELECT`.

2. **"Onde ocorre o `COMMIT` e por quê?"**
   - *Resposta:* O `COMMIT` fica no **chamador** (aplicação Python ou script de demo), **nunca** dentro das procedures operacionais (`PRC_CRIAR_AGENDAMENTO`, `PRC_CONCLUIR_ATENDIMENTO`, `PRC_INICIAR_ATENDIMENTO`, `PRC_CANCELAR_ATENDIMENTO`). Isso permite que o chamador componha múltiplas ações na mesma unidade de trabalho e decida confirmar ou desfazer tudo. A única exceção intencional é `PRC_REGISTRAR_ERRO_LOG`, que usa `PRAGMA AUTONOMOUS_TRANSACTION` justamente para que o registro do erro não seja perdido quando a transação principal sofre `ROLLBACK`.

3. **"O que muda se dois usuários executarem `PRC_CRIAR_AGENDAMENTO` ao mesmo tempo para o mesmo barbeiro e horário?"**
   - *Resposta:* A rotina executa `SELECT ativo ... FROM TB_BARBEIRO WHERE id_barbeiro = p_id_barbeiro FOR UPDATE` **antes** de verificar conflitos. A primeira sessão adquire o bloqueio exclusivo na linha daquele barbeiro; a segunda sessão fica aguardando até a primeira executar `COMMIT` ou `ROLLBACK`. No isolamento `READ COMMITTED` do Oracle, ao ser liberada, a segunda sessão lê a nova foto confirmada do banco: se a primeira deu `COMMIT`, a segunda encontra o conflito e recebe `ORA-20001`; se a primeira deu `ROLLBACK`, a segunda consegue agendar com sucesso (comprovado em `08_concorrencia_sessao_a.sql` e `09_concorrencia_sessao_b.sql`). Se forem barbeiros diferentes, as duas sessões rodam em paralelo sem bloqueio mútuo.

4. **"Como funcionam `SAVEPOINT` e `ROLLBACK TO` nas procedures?"**
   - *Resposta:* Logo na entrada da procedure criamos um marcador (`SAVEPOINT sp_cp2_criar` ou `sp_cp2_concluir`). Se falhar após já ter inserido o cabeçalho de `TB_AGENDAMENTO` ou o registro em `TB_PAGAMENTO`, o bloco `EXCEPTION` executa `ROLLBACK TO sp_cp2_...`, desfazendo apenas os efeitos parciais daquela chamada (inclusive os logs das triggers DML) sem destruir alterações anteriores válidas do chamador, e depois propaga o erro com `RAISE` ou `RAISE_APPLICATION_ERROR`.

5. **"Como os cursores são usados nas duas functions?"**
   - *Resposta:* Em `FNC_CALCULAR_TOTAL_AGENDAMENTO`, usamos um **cursor `FOR` implícito** (`FOR item IN (SELECT preco_cobrado ...) LOOP`) que abre, percorre e fecha automaticamente, somando os preços históricos. Em `FNC_CALCULAR_COMISSAO_BARBEIRO`, declaramos um **cursor explícito** (`CURSOR c_pagamentos IS ...`) percorrido em `FOR reg IN c_pagamentos LOOP`, somando os pagamentos concluídos do barbeiro no mês/ano informados.

---

## Parte 4 — Checklist Final Antes da Entrega no Moodle

- [x] Os scripts rodam do zero, na ordem indicada no README (`00_instalar_tudo.sql`), sem erro.
- [x] O DER (`docs/der/barbearia.dbml` e `docs/der/README.md`) corresponde exatamente ao banco criado (`01_ddl.sql`).
- [x] Cada procedure, function, trigger e package tem comentário de cabeçalho e script de teste (`05_testes_plsql.sql` e `11_testes_entrega_final.sql`).
- [x] As exceções mais prováveis estão tratadas e testadas (`-20001` a `-20020`, `NO_DATA_FOUND`, `COLLECTION_IS_NULL`, `DUP_VAL_ON_INDEX`).
- [x] Nenhuma senha ou credencial está no repositório (`app/.env` está no `.gitignore`; `10_seguranca.sql` não contém senhas).
- [x] O relatório (`docs/relatorio_tecnico_final.md`) declara o uso de IA e os papéis de cada integrante.
- [ ] Submissão dos arquivos/links, autoavaliação e avaliação por pares no Moodle dentro do prazo (07/12/2026).
