# Contexto do Projeto Final — Banco de Dados 2 (ARQDBA2)
**Curso:** Tecnologia em Sistemas para Internet (TSI) — IFSP Câmpus Araraquara  
**Disciplina:** ARQDBA2 — Banco de Dados 2  
**Docente:** Profª Renata Maria Porto Vanni  
**Peso na Média Semestral:** 30% (3 etapas de peso igual: Checkpoint 1, Checkpoint 2 e Entrega Final)

---

## 1. Visão Geral e Objetivo
Desenvolver uma solução de software com banco de dados **Oracle** para resolver um problema real, cobrindo:
- Modelagem relacional (conceitual e lógica, 3FN)
- Scripts DDL e DML reexecutáveis
- Programação em PL/SQL (Procedures, Functions, Triggers, Packages)
- Controle transacional (COMMIT / ROLLBACK) e tratamento de exceções robusto
- Segurança e controle de acesso (Roles e privilégios mínimos)
- Aplicação cliente conectada ao banco demonstrando o fluxo em funcionamento

---

## 2. Status Geral do Projeto

| Item | Status | Observações / Próximo Passo |
| :--- | :---: | :--- |
| **Definição da Equipe e Papéis** | 🟡 Em andamento | Registrar integrantes e atribuições |
| **Definição do Tema / Problema Real** | 🟡 Em andamento | Escolher nicho, dores e usuários |
| **Checkpoint 1 (Modelagem + DDL)** | ⏳ **Prazo: 16/11/2026** | Documento 1-2 pág + DER + DDL inicial |
| **Checkpoint 2 (Protótipo + PL/SQL)** | ⏳ Prazo: 30/11/2026 | DDL + Dados + PL/SQL + Testes + Vídeo/Prints |
| **Entrega Final + Defesa Oral** | ⏳ Prazo: 07/12/2026 | Projeto completo + Relatório + Seminário |

---

## 3. Informações da Equipe

- **Repositório:** [EndrewGomess/ARQDBA2](https://github.com/EndrewGomess/ARQDBA2)
- **Integrantes e Papéis:**
  - Integrante 1 (Endrew Gomes): *[Definir papéis: ex. Modelagem, PL/SQL, etc.]*
  - Integrante 2: *[A definir]*
  - Integrante 3: *[A definir]*

---

## 4. Definição do Problema e Escopo *(Em Definição)*

> *Espaço reservado para descrever o problema real escolhido, público-alvo, dores e escopo viável.*

### Sugestões de temas do edital:
1. Agendamento e controle de atendimentos de clínicas, salões ou oficinas de pequeno porte.
2. Gestão de estoque e pedidos de comércio local ou de cantina escolar.
3. Controle de empréstimos e acervo de biblioteca comunitária ou clube do livro.
4. Registro de inscrições, presença e certificados de eventos do campus.
5. Gestão de projetos e tarefas de um grupo estudantil (ex: desenvolvimento de jogos).
6. Controle de chamados e manutenção de equipamentos de laboratórios.

*Tema Selecionado:* `[Aguardando definição]`

---

## 5. Matriz de Requisitos Técnicos

### 5.1. Modelagem e Banco de Dados
- [ ] **Modelo Conceitual (DER):** Entidades, atributos, relacionamentos e cardinalidades.
- [ ] **Modelo Lógico:** Pelo menos 6 tabelas, PKs, FKs, tipos de dados e normalização até a 3FN.
- [ ] *(Desejável)* Dicionário de dados completo.

### 5.2. DDL e Carga de Dados
- [ ] **Script DDL reexecutável:** `DROP TABLE ... CASCADE CONSTRAINTS;` seguido de `CREATE TABLE ...`.
- [ ] **Constraints:** `CHECK`, `UNIQUE`, `NOT NULL`, PKs e FKs.
- [ ] **Sequences / Identity Columns:** Para geração de chaves primárias numéricas.
- [ ] **Script DML com dados de teste:** Massa de dados realista para testes e consultas.
- [ ] *(Desejável)* Índices secundários justificados pelas consultas mais frequentes.

### 5.3. Consultas SQL e Visões
- [ ] **5+ Consultas complexas:** JOINs, agrupamentos (`GROUP BY`, `HAVING`) e subconsultas.
- [ ] **2+ Views:** Criadas para simplificar consultas analíticas e relatórios.
- [ ] *(Desejável)* Operadores de conjunto (`UNION`, `INTERSECT`, `MINUS`) e `OUTER JOIN`.

### 5.4. Lógica de Negócio em PL/SQL
- [ ] **2+ Stored Procedures:** Parâmetros `IN` / `OUT`, lógica com cursores ou loops `FOR`.
- [ ] **2+ Stored Functions:** Retornando cálculos/validações com cursores/loops.
- [ ] *(Desejável)* Trigger de DML (ex: auditoria, validação pré-insert/update).
- [ ] *(Desejável)* Package PL/SQL agrupando as procedures e functions de um mesmo domínio.

### 5.5. Transações e Tratamento de Exceções
- [ ] Tratamento de exceções predefinidas do Oracle (`NO_DATA_FOUND`, `TOO_MANY_ROWS`, `DUP_VAL_ON_INDEX`).
- [ ] Exceções definidas pelo usuário com `RAISE_APPLICATION_ERROR(-20001 a -20999, ...)`.
- [ ] Controle transacional explícito (`COMMIT` e `ROLLBACK`) nos pontos adequados.
- [ ] *(Desejável)* Tabela de log de erros para auditoria (`LOG_ERROS`).

### 5.6. Segurança e Perfis de Acesso
- [ ] Pelo menos 1 usuário ou `ROLE` criada com princípio do menor privilégio documentado.
- [ ] *(Desejável)* Separação clara entre perfis de leitura e escrita.

### 5.7. Aplicação / Interface
- [ ] Interface conectada ao Oracle executando consultas e chamando procedures/functions.
- [ ] *(Desejável)* Deploy em nuvem acessível via link.

### 5.8. Boas Práticas e Qualidade de Código
- [ ] Nomenclatura consistente (`TB_`, `SEQ_`, `PRC_`, `FNC_`, `VW_`, `TRG_`, `PKG_`).
- [ ] Comentários de cabeçalho em todas as procedures/functions explicando parâmetros e comportamento.
- [ ] Scripts executando do zero na ordem correta sem erros (`01_ddl.sql`, `02_dados.sql`, etc.).
- [ ] Declaração clara do uso de IA no relatório técnico.
- [ ] Preparação para defesa oral individual (compreensão plena de cada linha de código).

---

## 6. Estrutura Proposta para o Repositório

```text
ARQDBA2/
├── CONTEXTO.md              # Este arquivo vivo de acompanhamento
├── README.md                # Apresentação do projeto e instruções de execução
├── docs/                    # Documentos, especificações e imagens dos DERs
│   ├── edital/              # PDF oficial da disciplina
│   ├── der_conceitual.png
│   └── der_logico.png
├── sql/                     # Scripts Oracle ordenados para execução
│   ├── 01_ddl.sql           # Drop e Create de tabelas, constraints e sequences
│   ├── 02_dados.sql         # Carga de dados de teste realistas
│   ├── 03_views.sql         # Criação das views
│   ├── 04_plsql.sql         # Packages, Procedures e Functions
│   ├── 05_testes_plsql.sql  # Script de testes e chamadas das rotinas
│   └── 06_seguranca.sql     # Usuários, roles e grants
└── app/                     # Código da aplicação / interface cliente
```

---

## 7. Log de Atualizações e Decisões

| Data | Autor | Descrição da Atualização |
| :---: | :---: | :--- |
| **15/11/2026** | Antigravity | Criação do arquivo de contexto com base no edital oficial obtido via Google Drive. |
