# Modelagem Relacional e DER — Sistema de Barbearia
**Disciplina:** Banco de Dados 2 (ARQDBA2) — IFSP Câmpus Araraquara  
**Etapa:** Checkpoint 1 (16/11/2026)  
**Líder da Etapa:** Endrew Gomes  
**Ferramenta de Modelagem Oficial:** [dbdiagram.io](https://dbdiagram.io) (DBML)

---

## 1. Como Abrir e Visualizar no dbdiagram.io

O arquivo fonte da modelagem está salvo em formato **DBML** em [barbearia.dbml](barbearia.dbml).

### Passo a passo rápido:
1. Acesse **[dbdiagram.io](https://dbdiagram.io)**.
2. Clique em **"Go to App"** / **"New Diagram"**.
3. Copie todo o conteúdo do arquivo [`barbearia.dbml`](barbearia.dbml) e cole no painel de código à esquerda.
4. O diagrama será gerado instantaneamente no canvas interativo com tabelas, cores por grupos (`TableGroup`) e linhas de relacionamento com cardinalidades.
5. *(Opcional)* Clique em **Export** > **Export to PDF** ou **Export to PNG** para gerar a imagem que será anexada no documento do Checkpoint 1.

---

## 2. Diagrama Entidade-Relacionamento (Visualização Mermaid)

Para visualização rápida em Markdown, GitHub e leitores offline:

```mermaid
erDiagram
    TB_CLIENTE ||--o{ TB_AGENDAMENTO : realiza
    TB_BARBEIRO ||--o{ TB_AGENDAMENTO : atende
    TB_CATEGORIA_SERVICO ||--o{ TB_SERVICO : classifica
    TB_SERVICO ||--o{ TB_ITEM_AGENDAMENTO : compoe
    TB_AGENDAMENTO ||--|{ TB_ITEM_AGENDAMENTO : contem
    TB_AGENDAMENTO ||--o| TB_PAGAMENTO : gera
    TB_LOG_AUDITORIA

    TB_CLIENTE {
        number id_cliente PK
        varchar2 nome
        varchar2 telefone UK
        varchar2 email UK
        varchar2 cpf UK
        date data_cadastro
    }

    TB_BARBEIRO {
        number id_barbeiro PK
        varchar2 nome
        varchar2 telefone
        number percentual_comissao
        char ativo
    }

    TB_CATEGORIA_SERVICO {
        number id_categoria PK
        varchar2 nome UK
        varchar2 descricao
    }

    TB_SERVICO {
        number id_servico PK
        number id_categoria FK
        varchar2 nome UK
        varchar2 descricao
        number preco
        number duracao_minutos
        char ativo
    }

    TB_AGENDAMENTO {
        number id_agendamento PK
        number id_cliente FK
        number id_barbeiro FK
        date data_hora_inicio
        date data_hora_fim
        varchar2 status
        varchar2 observacoes
        date data_criacao
    }

    TB_ITEM_AGENDAMENTO {
        number id_item PK
        number id_agendamento FK
        number id_servico FK
        number preco_cobrado
    }

    TB_PAGAMENTO {
        number id_pagamento PK
        number id_agendamento FK, UK
        number valor_bruto
        number valor_desconto
        number valor_pago
        varchar2 forma_pagamento
        date data_pagamento
    }

    TB_LOG_AUDITORIA {
        number id_log PK
        varchar2 tabela
        varchar2 operacao
        varchar2 usuario_oracle
        date data_hora
        varchar2 detalhes
    }
```

---

## 3. Justificativa de Normalização (Até a 3ª Forma Normal - 3FN)

O modelo foi rigorosamente projetado para atender aos critérios da 3FN:

### 1ª Forma Normal (1FN) — Atomicidade e Ausência de Repetições
- Todos os atributos possuem valores atômicos e indivisíveis (por exemplo, `nome`, `telefone`, `preco`).
- Não existem campos multivalorados nem listas aninhadas em uma mesma coluna.
- A relação entre agendamento e serviços é tratada na tabela associativa `TB_ITEM_AGENDAMENTO`, eliminando repetições como `servico_1`, `servico_2` dentro de `TB_AGENDAMENTO`.
- Cada tabela possui uma Chave Primária (`PK`) clara e bem definida.

### 2ª Forma Normal (2FN) — Dependência Funcional Total da PK
- O modelo está na 1FN.
- Todas as tabelas possuem Chave Primária simples (`id_cliente`, `id_agendamento`, etc.) geradas automaticamente por colunas de identidade (`IDENTITY`).
- Na tabela associativa `TB_ITEM_AGENDAMENTO`, a PK é simples (`id_item`), e todos os atributos não-chave dependem exclusivamente da PK inteira, não havendo dependência parcial de chave composta.

### 3ª Forma Normal (3FN) — Ausência de Dependências Transitivas
- O modelo está na 2FN.
- Nenhum atributo não-chave depende de outro atributo não-chave (todos dependem exclusivamente da Chave Primária direta):
  - **Categorização de Serviços:** Criou-se `TB_CATEGORIA_SERVICO` para isolar o nome e descrição da categoria, evitando que `TB_SERVICO` carregasse atributos transitivos da categoria.
  - **Preço Congelado vs Preço do Catálogo:** `TB_ITEM_AGENDAMENTO.preco_cobrado` armazena o valor do momento da prestação do serviço (prevenindo inconsistência caso o preço base em `TB_SERVICO.preco` seja reajustado no futuro).
  - **Valores Financeiros:** `TB_PAGAMENTO` mantém registro contábil explícito (`valor_bruto`, `valor_desconto`, `valor_pago`) desacoplado de cálculos dinâmicos que poderiam variar com regras promocionais.

---

## 4. Dicionário de Dados Resumido

| Tabela | Finalidade | Chave Primária | Principais Chaves Estrangeiras |
| :--- | :--- | :--- | :--- |
| `TB_CLIENTE` | Cadastro de clientes | `id_cliente` | - |
| `TB_BARBEIRO` | Profissionais e comissões | `id_barbeiro` | - |
| `TB_CATEGORIA_SERVICO` | Agrupamento de serviços | `id_categoria` | - |
| `TB_SERVICO` | Catálogo de preços e durações | `id_servico` | `id_categoria` -> `TB_CATEGORIA_SERVICO` |
| `TB_AGENDAMENTO` | Reservas e Ordens de Serviço | `id_agendamento` | `id_cliente` -> `TB_CLIENTE`<br>`id_barbeiro` -> `TB_BARBEIRO` |
| `TB_ITEM_AGENDAMENTO` | Procedimentos de cada atendimento | `id_item` | `id_agendamento` -> `TB_AGENDAMENTO`<br>`id_servico` -> `TB_SERVICO` |
| `TB_PAGAMENTO` | Faturamento e quitações (1:1) | `id_pagamento` | `id_agendamento` -> `TB_AGENDAMENTO` (UK) |
| `TB_LOG_AUDITORIA` | Tabela reservada para auditoria | `id_log` | - |

---

## 5. Arquivos Gerados Nesta Etapa
- Modelo DBML: [barbearia.dbml](barbearia.dbml)
- Script DDL Oficial Oracle: [sql/01_ddl.sql](../../sql/01_ddl.sql)
- Documento de Proposta e Escopo: [docs/proposta_checkpoint1.md](../proposta_checkpoint1.md)

## 6. Revisão técnica do CP2 (29/11/2026)

Nenhuma coluna, constraint ou relação permanente foi alterada. O DDL é a referência dos tipos. Em particular, `valor_bruto`, `valor_desconto` e `valor_pago` são `NUMBER(8,2)`; `tabela` é `VARCHAR2(30)`, `operacao` é `VARCHAR2(10)`, `usuario_oracle` é `VARCHAR2(50)`, `data_hora` é `DATE` e `detalhes` é `VARCHAR2(500)`. Os horários do agendamento são `DATE`.

No DBML, `increment` representa as identidades `GENERATED ALWAYS` do Oracle; IDs não devem ser inseridos manualmente. O índice único dos itens chama-se `UK_ITEM_AGEND_SERVICO`, conforme o DDL. Nome e telefone de barbeiro não têm UNIQUE. A cardinalidade de negócio exige itens no atendimento; o DDL permite temporariamente um cabeçalho sem itens (os testes usam esse estado para comprovar sua rejeição pela function/conclusão). Pagamento referencia o agendamento diretamente, em relação 0..1.

As rotinas garantem a consistência do fluxo quando chamadas pelos clientes; DML direto pode violar regras entre tabelas que não são CHECKs do modelo. A auditoria não é populada nesta etapa. [Decisões e testes do CP2](../checkpoint2.md).
