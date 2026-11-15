# Sistema de Barbearia — Projeto Final de Banco de Dados 2 (ARQDBA2)

Repositório dedicado ao Projeto Final da disciplina **Banco de Dados 2 (ARQDBA2)** do curso de Tecnologia em Sistemas para Internet (TSI) — **IFSP Câmpus Araraquara**.

- **Docente:** Profª Renata Maria Porto Vanni
- **Semestre:** 2º Semestre / 2026
- **Peso:** 30% da Média Semestral

---

## 👥 Equipe e Liderança por Etapa

| Integrante | Papel / Liderança | Etapa e Prazo | Foco Principal |
| :--- | :--- | :---: | :--- |
| **Endrew Gomes** | **Líder Checkpoint 1** | **16/11/2026** | Proposta, Modelagem Relacional (DER em 3FN) e Script DDL Oracle |
| **Iago** | **Líder Checkpoint 2** | **30/11/2026** | Carga de Dados Realistas, PL/SQL (Procedures/Functions) e Protótipo |
| **Felipe** | **Líder Checkpoint 3** | **07/12/2026** | Aplicação Cliente, Relatório Técnico Final, Slides e Defesa Oral |

---

## 📌 Status do Projeto

| Etapa | Entrega | Status | Documentação / Código |
| :---: | :--- | :---: | :--- |
| **CP1** | **Proposta & Modelagem DER (3FN)** | ✅ **Pronto** | [Proposta CP1](docs/proposta_checkpoint1.md) • [DER em DBML](docs/der/barbearia.dbml) • [Script 01_ddl.sql](sql/01_ddl.sql) |
| **CP2** | **Protótipo Funcional & PL/SQL** | ⏳ Próximo | Carga DML + Procedures + Functions + Tratamento de Exceções |
| **CP3** | **Entrega Final & Defesa Oral** | ⏳ Aguardando | Aplicação integrada + Relatório + Seminário |

---

## 🗄️ Estrutura do Repositório

```text
ARQDBA2/
├── CONTEXTO.md                  # Documento vivo de acompanhamento e requisitos do projeto
├── README.md                    # Apresentação do repositório e instruções
├── docs/                        # Documentação técnica e relatórios
│   ├── proposta_checkpoint1.md  # Documento oficial entregue no Moodle (Checkpoint 1)
│   ├── edital/                  # PDF oficial das instruções e rubricas do projeto
│   └── der/                     # Modelagem Entidade-Relacionamento
│       ├── barbearia.dbml       # Modelo DBML para importação direta no dbdiagram.io
│       └── README.md            # Diagrama visual Mermaid, justificativa da 3FN e dicionário
└── sql/                         # Scripts SQL/PLSQL ordenados para execução no Oracle
    └── 01_ddl.sql               # Script DDL reexecutável (Drop/Create, Constraints, Índices)
```

---

## 🚀 Como Executar o Script DDL no Oracle Database

O script [`sql/01_ddl.sql`](sql/01_ddl.sql) é totalmente reexecutável e preparado para qualquer ambiente Oracle (SQL Developer, Oracle Cloud FreeSQL, SQL*Plus ou VS Code Oracle Developer Tools):

1. Conecte-se ao seu esquema no Oracle.
2. Abra e execute o arquivo [`sql/01_ddl.sql`](sql/01_ddl.sql).
3. O script:
   - Limpa automaticamente as tabelas pré-existentes com `CASCADE CONSTRAINTS PURGE`.
   - Cria as 8 tabelas com chaves primárias e colunas de identidade (`GENERATED ALWAYS AS IDENTITY`).
   - Aplica constraints de integridade referencial (`FOREIGN KEY`), unicidade (`UNIQUE`) e validações de domínio (`CHECK`).
   - Cria índices secundários para otimização de consultas de conflito de agenda.
   - Popula os metadados do dicionário de dados (`COMMENT ON TABLE` e `COMMENT ON COLUMN`).

---

## 📊 Como Visualizar o Diagrama no dbdiagram.io

1. Abra **[dbdiagram.io](https://dbdiagram.io)**.
2. Copie o código contido em [`docs/der/barbearia.dbml`](docs/der/barbearia.dbml).
3. Cole no editor à esquerda para interagir com o diagrama completo e exportar em PNG ou PDF.
