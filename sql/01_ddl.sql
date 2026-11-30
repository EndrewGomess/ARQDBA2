-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- SCRIPT DDL: 01_ddl.sql (Criação de Tabelas, Constraints e Índices)
-- Banco de Dados: Oracle Database (19c / 21c / 23ai)
-- Equipe:
--   - Endrew Gomes (Líder Checkpoint 1 - Modelagem & DDL)
--   - Iago         (Líder Checkpoint 2 - PL/SQL & Protótipo)
--   - Felipe       (Líder Checkpoint 3 - Aplicação & Defesa)
-- ==============================================================================

SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
PROMPT RESET ACADEMICO: este script REMOVE as oito tabelas e TODOS os seus dados.
PROMPT Execute somente no esquema dedicado de testes da equipe. DDL faz COMMIT implicito.

-- ------------------------------------------------------------------------------
-- 1. LIMPEZA INICIAL (Reexecutabilidade: DROP com CASCADE CONSTRAINTS)
-- ------------------------------------------------------------------------------
BEGIN
   FOR c IN (SELECT table_name FROM user_tables WHERE table_name IN (
      'TB_LOG_AUDITORIA', 'TB_PAGAMENTO', 'TB_ITEM_AGENDAMENTO', 
      'TB_AGENDAMENTO', 'TB_SERVICO', 'TB_CATEGORIA_SERVICO', 
      'TB_BARBEIRO', 'TB_CLIENTE'
   )) LOOP
      EXECUTE IMMEDIATE 'DROP TABLE ' || c.table_name || ' CASCADE CONSTRAINTS PURGE';
   END LOOP;
END;
/

-- ------------------------------------------------------------------------------
-- 2. CRIAÇÃO DAS TABELAS (Modelo Lógico Normalizado até a 3FN)
-- ------------------------------------------------------------------------------

-- Tabela: TB_CLIENTE
-- Descrição: Cadastro de clientes da barbearia
CREATE TABLE TB_CLIENTE (
    id_cliente       NUMBER GENERATED ALWAYS AS IDENTITY,
    nome             VARCHAR2(100) NOT NULL,
    telefone         VARCHAR2(20)  NOT NULL,
    email            VARCHAR2(100),
    cpf              VARCHAR2(14),
    data_cadastro    DATE DEFAULT SYSDATE NOT NULL,
    CONSTRAINT PK_CLIENTE PRIMARY KEY (id_cliente),
    CONSTRAINT UK_CLIENTE_TELEFONE UNIQUE (telefone),
    CONSTRAINT UK_CLIENTE_EMAIL UNIQUE (email),
    CONSTRAINT UK_CLIENTE_CPF UNIQUE (cpf)
);

-- Tabela: TB_BARBEIRO
-- Descrição: Profissionais e barbeiros atuantes no estabelecimento
CREATE TABLE TB_BARBEIRO (
    id_barbeiro         NUMBER GENERATED ALWAYS AS IDENTITY,
    nome                VARCHAR2(100) NOT NULL,
    telefone            VARCHAR2(20)  NOT NULL,
    percentual_comissao NUMBER(5,2)   DEFAULT 30.00 NOT NULL,
    ativo               CHAR(1)       DEFAULT 'S'   NOT NULL,
    CONSTRAINT PK_BARBEIRO PRIMARY KEY (id_barbeiro),
    CONSTRAINT CK_BARBEIRO_COMISSAO CHECK (percentual_comissao >= 0 AND percentual_comissao <= 100),
    CONSTRAINT CK_BARBEIRO_ATIVO CHECK (ativo IN ('S', 'N'))
);

-- Tabela: TB_CATEGORIA_SERVICO
-- Descrição: Segmentação e categorização dos serviços (ex: Cabelo, Barba, Combos)
CREATE TABLE TB_CATEGORIA_SERVICO (
    id_categoria     NUMBER GENERATED ALWAYS AS IDENTITY,
    nome             VARCHAR2(50)  NOT NULL,
    descricao        VARCHAR2(200),
    CONSTRAINT PK_CATEGORIA_SERVICO PRIMARY KEY (id_categoria),
    CONSTRAINT UK_CATEGORIA_NOME UNIQUE (nome)
);

-- Tabela: TB_SERVICO
-- Descrição: Catálogo oficial de procedimentos e serviços oferecidos
CREATE TABLE TB_SERVICO (
    id_servico       NUMBER GENERATED ALWAYS AS IDENTITY,
    id_categoria     NUMBER        NOT NULL,
    nome             VARCHAR2(80)  NOT NULL,
    descricao        VARCHAR2(255),
    preco            NUMBER(8,2)   NOT NULL,
    duracao_minutos  NUMBER(4)     NOT NULL,
    ativo            CHAR(1)       DEFAULT 'S' NOT NULL,
    CONSTRAINT PK_SERVICO PRIMARY KEY (id_servico),
    CONSTRAINT UK_SERVICO_NOME UNIQUE (nome),
    CONSTRAINT FK_SERVICO_CATEGORIA FOREIGN KEY (id_categoria) 
        REFERENCES TB_CATEGORIA_SERVICO (id_categoria),
    CONSTRAINT CK_SERVICO_PRECO CHECK (preco > 0),
    CONSTRAINT CK_SERVICO_DURACAO CHECK (duracao_minutos > 0),
    CONSTRAINT CK_SERVICO_ATIVO CHECK (ativo IN ('S', 'N'))
);

-- Tabela: TB_AGENDAMENTO
-- Descrição: Registro de agendamento de atendimentos (Ordens de Serviço)
CREATE TABLE TB_AGENDAMENTO (
    id_agendamento    NUMBER GENERATED ALWAYS AS IDENTITY,
    id_cliente        NUMBER        NOT NULL,
    id_barbeiro       NUMBER        NOT NULL,
    data_hora_inicio  DATE          NOT NULL,
    data_hora_fim     DATE          NOT NULL,
    status            VARCHAR2(20)  DEFAULT 'AGENDADO' NOT NULL,
    observacoes       VARCHAR2(255),
    data_criacao      DATE          DEFAULT SYSDATE NOT NULL,
    CONSTRAINT PK_AGENDAMENTO PRIMARY KEY (id_agendamento),
    CONSTRAINT FK_AGENDAMENTO_CLIENTE FOREIGN KEY (id_cliente) 
        REFERENCES TB_CLIENTE (id_cliente),
    CONSTRAINT FK_AGENDAMENTO_BARBEIRO FOREIGN KEY (id_barbeiro) 
        REFERENCES TB_BARBEIRO (id_barbeiro),
    CONSTRAINT CK_AGENDAMENTO_STATUS CHECK (status IN ('AGENDADO', 'EM_ANDAMENTO', 'CONCLUIDO', 'CANCELADO')),
    CONSTRAINT CK_AGENDAMENTO_HORAS CHECK (data_hora_fim > data_hora_inicio)
);

-- Tabela: TB_ITEM_AGENDAMENTO
-- Descrição: Itens/serviços vinculados a cada agendamento (permite múltiplos serviços por visita)
CREATE TABLE TB_ITEM_AGENDAMENTO (
    id_item          NUMBER GENERATED ALWAYS AS IDENTITY,
    id_agendamento   NUMBER        NOT NULL,
    id_servico       NUMBER        NOT NULL,
    preco_cobrado    NUMBER(8,2)   NOT NULL,
    CONSTRAINT PK_ITEM_AGENDAMENTO PRIMARY KEY (id_item),
    CONSTRAINT FK_ITEM_AGENDAMENTO FOREIGN KEY (id_agendamento) 
        REFERENCES TB_AGENDAMENTO (id_agendamento) ON DELETE CASCADE,
    CONSTRAINT FK_ITEM_SERVICO FOREIGN KEY (id_servico) 
        REFERENCES TB_SERVICO (id_servico),
    CONSTRAINT UK_ITEM_AGEND_SERVICO UNIQUE (id_agendamento, id_servico),
    CONSTRAINT CK_ITEM_PRECO_COBRADO CHECK (preco_cobrado >= 0)
);

-- Tabela: TB_PAGAMENTO
-- Descrição: Controle financeiro de quitação do agendamento concluído (1:1 com TB_AGENDAMENTO)
CREATE TABLE TB_PAGAMENTO (
    id_pagamento     NUMBER GENERATED ALWAYS AS IDENTITY,
    id_agendamento   NUMBER        NOT NULL,
    valor_bruto      NUMBER(8,2)   NOT NULL,
    valor_desconto   NUMBER(8,2)   DEFAULT 0.00 NOT NULL,
    valor_pago       NUMBER(8,2)   NOT NULL,
    forma_pagamento  VARCHAR2(30)  NOT NULL,
    data_pagamento   DATE          DEFAULT SYSDATE NOT NULL,
    CONSTRAINT PK_PAGAMENTO PRIMARY KEY (id_pagamento),
    CONSTRAINT UK_PAGAMENTO_AGENDAMENTO UNIQUE (id_agendamento),
    CONSTRAINT FK_PAGAMENTO_AGENDAMENTO FOREIGN KEY (id_agendamento) 
        REFERENCES TB_AGENDAMENTO (id_agendamento) ON DELETE CASCADE,
    CONSTRAINT CK_PAGAMENTO_FORMA CHECK (forma_pagamento IN ('PIX', 'DINHEIRO', 'CARTAO_DEBITO', 'CARTAO_CREDITO')),
    CONSTRAINT CK_PAGAMENTO_VALOR_BRUTO CHECK (valor_bruto >= 0),
    CONSTRAINT CK_PAGAMENTO_DESCONTO CHECK (valor_desconto >= 0),
    CONSTRAINT CK_PAGAMENTO_VALOR_PAGO CHECK (valor_pago > 0)
);

-- Tabela: TB_LOG_AUDITORIA
-- Descrição: Registro de auditoria de operações críticas disparadas por triggers ou procedures
CREATE TABLE TB_LOG_AUDITORIA (
    id_log           NUMBER GENERATED ALWAYS AS IDENTITY,
    tabela           VARCHAR2(30)  NOT NULL,
    operacao         VARCHAR2(10)  NOT NULL,
    usuario_oracle   VARCHAR2(50)  DEFAULT USER NOT NULL,
    data_hora        DATE          DEFAULT SYSDATE NOT NULL,
    detalhes         VARCHAR2(500),
    CONSTRAINT PK_LOG_AUDITORIA PRIMARY KEY (id_log),
    CONSTRAINT CK_LOG_OPERACAO CHECK (operacao IN ('INSERT', 'UPDATE', 'DELETE'))
);

-- ------------------------------------------------------------------------------
-- 3. CRIAÇÃO DE ÍNDICES SECUNDÁRIOS DE PERFORMANCE
-- (Justificados pelas consultas operacionais mais frequentes)
-- ------------------------------------------------------------------------------

-- Otimiza busca de agendamentos por barbeiro e intervalo de horário (checagem de conflitos)
CREATE INDEX IDX_AGEND_BARBEIRO_DATA ON TB_AGENDAMENTO (id_barbeiro, data_hora_inicio, data_hora_fim);

-- Otimiza busca de histórico de atendimentos por cliente
CREATE INDEX IDX_AGEND_CLIENTE_DATA ON TB_AGENDAMENTO (id_cliente, data_hora_inicio);

-- Otimiza relatórios financeiros por data de pagamento
CREATE INDEX IDX_PAGAMENTO_DATA ON TB_PAGAMENTO (data_pagamento);

-- ------------------------------------------------------------------------------
-- 4. COMENTÁRIOS DE TABELAS E COLUNAS (Dicionário de Dados no Catálogo Oracle)
-- ------------------------------------------------------------------------------

COMMENT ON TABLE TB_CLIENTE IS 'Cadastro dos clientes da barbearia';
COMMENT ON COLUMN TB_CLIENTE.id_cliente IS 'Chave primária do cliente gerada por identidade';
COMMENT ON COLUMN TB_CLIENTE.nome IS 'Nome completo do cliente';
COMMENT ON COLUMN TB_CLIENTE.telefone IS 'Telefone único de contato e WhatsApp';
COMMENT ON COLUMN TB_CLIENTE.email IS 'Endereço de e-mail';
COMMENT ON COLUMN TB_CLIENTE.cpf IS 'Número de CPF cadastrado';
COMMENT ON COLUMN TB_CLIENTE.data_cadastro IS 'Data e hora do cadastro do cliente';

COMMENT ON TABLE TB_BARBEIRO IS 'Cadastro dos profissionais/barbeiros';
COMMENT ON COLUMN TB_BARBEIRO.id_barbeiro IS 'Chave primária do barbeiro';
COMMENT ON COLUMN TB_BARBEIRO.nome IS 'Nome completo do barbeiro';
COMMENT ON COLUMN TB_BARBEIRO.telefone IS 'Telefone de contato do barbeiro';
COMMENT ON COLUMN TB_BARBEIRO.percentual_comissao IS 'Percentual de comissão sobre serviços (ex: 30 = 30%)';
COMMENT ON COLUMN TB_BARBEIRO.ativo IS 'Status do profissional: S (ativo) ou N (inativo)';

COMMENT ON TABLE TB_CATEGORIA_SERVICO IS 'Categorias para classificação dos serviços';
COMMENT ON COLUMN TB_CATEGORIA_SERVICO.id_categoria IS 'Chave primária da categoria';
COMMENT ON COLUMN TB_CATEGORIA_SERVICO.nome IS 'Nome único da categoria (Cabelo, Barba, etc.)';
COMMENT ON COLUMN TB_CATEGORIA_SERVICO.descricao IS 'Descrição do escopo da categoria';

COMMENT ON TABLE TB_SERVICO IS 'Catálogo de serviços e tratamentos oferecidos';
COMMENT ON COLUMN TB_SERVICO.id_servico IS 'Chave primária do serviço';
COMMENT ON COLUMN TB_SERVICO.id_categoria IS 'Chave estrangeira referenciando a categoria';
COMMENT ON COLUMN TB_SERVICO.nome IS 'Nome do serviço (Corte Degrade, Barba Terapia, etc.)';
COMMENT ON COLUMN TB_SERVICO.preco IS 'Preço unitário base do serviço';
COMMENT ON COLUMN TB_SERVICO.duracao_minutos IS 'Tempo previsto de execução em minutos';
COMMENT ON COLUMN TB_SERVICO.ativo IS 'Disponibilidade do serviço para agendamento (S/N)';

COMMENT ON TABLE TB_AGENDAMENTO IS 'Ordens de serviço e reservas de horário';
COMMENT ON COLUMN TB_AGENDAMENTO.id_agendamento IS 'Chave primária do agendamento';
COMMENT ON COLUMN TB_AGENDAMENTO.id_cliente IS 'Chave estrangeira do cliente que agendou';
COMMENT ON COLUMN TB_AGENDAMENTO.id_barbeiro IS 'Chave estrangeira do barbeiro designado';
COMMENT ON COLUMN TB_AGENDAMENTO.data_hora_inicio IS 'Data e hora prevista para início';
COMMENT ON COLUMN TB_AGENDAMENTO.data_hora_fim IS 'Data e hora prevista para término';
COMMENT ON COLUMN TB_AGENDAMENTO.status IS 'Status da ordem: AGENDADO, EM_ANDAMENTO, CONCLUIDO, CANCELADO';

COMMENT ON TABLE TB_ITEM_AGENDAMENTO IS 'Itens e serviços contratados no agendamento';
COMMENT ON COLUMN TB_ITEM_AGENDAMENTO.id_item IS 'Chave primária do item';
COMMENT ON COLUMN TB_ITEM_AGENDAMENTO.id_agendamento IS 'Chave estrangeira do agendamento vinculado';
COMMENT ON COLUMN TB_ITEM_AGENDAMENTO.id_servico IS 'Chave estrangeira do serviço executado';
COMMENT ON COLUMN TB_ITEM_AGENDAMENTO.preco_cobrado IS 'Preço efetivo cobrado pelo serviço no ato da ordem';

COMMENT ON TABLE TB_PAGAMENTO IS 'Transações financeiras e recibos de quitação';
COMMENT ON COLUMN TB_PAGAMENTO.id_pagamento IS 'Chave primária do pagamento';
COMMENT ON COLUMN TB_PAGAMENTO.id_agendamento IS 'Chave estrangeira 1:1 vinculada ao agendamento faturado';
COMMENT ON COLUMN TB_PAGAMENTO.valor_bruto IS 'Valor nominal somado dos itens';
COMMENT ON COLUMN TB_PAGAMENTO.valor_desconto IS 'Desconto concedido';
COMMENT ON COLUMN TB_PAGAMENTO.valor_pago IS 'Valor líquido recebido';
COMMENT ON COLUMN TB_PAGAMENTO.forma_pagamento IS 'Modalidade: PIX, DINHEIRO, CARTAO_DEBITO, CARTAO_CREDITO';

COMMENT ON TABLE TB_LOG_AUDITORIA IS 'Auditoria de transações e alterações do banco';
COMMENT ON COLUMN TB_LOG_AUDITORIA.id_log IS 'Chave primária do registro de log';
COMMENT ON COLUMN TB_LOG_AUDITORIA.tabela IS 'Tabela que sofreu a mutação';
COMMENT ON COLUMN TB_LOG_AUDITORIA.operacao IS 'Operação executada (INSERT, UPDATE, DELETE)';
COMMENT ON COLUMN TB_LOG_AUDITORIA.usuario_oracle IS 'Usuário Oracle de sessão';
COMMENT ON COLUMN TB_LOG_AUDITORIA.detalhes IS 'Texto com detalhes do evento';
