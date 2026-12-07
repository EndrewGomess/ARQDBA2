-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- SCRIPT PL/SQL: 04_plsql.sql (Package, Functions, Procedures e Triggers)
-- Banco de Dados: Oracle Database (19c / 21c / 23ai / 26ai)
-- Equipe: Endrew Gomes (CP1), Iago (CP2), Felipe (Entrega Final)
-- Arquitetura:
--   - PKG_BARBEARIA centraliza todas as regras de negocio, ciclo de vida da OS,
--     calculo de totais/comissoes e registro autonomo de erros em log.
--   - Functions e Procedures standalone delegam para PKG_BARBEARIA, preservando
--     os contratos e assinaturas do Checkpoint 2.
--   - Triggers DML auditam mutacoes em TB_AGENDAMENTO e TB_PAGAMENTO na tabela
--     TB_LOG_AUDITORIA de forma atomica com a transacao do chamador.
-- ==============================================================================

SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

-- ------------------------------------------------------------------------------
-- 1. PACKAGE SPECIFICATION: PKG_BARBEARIA
-- ------------------------------------------------------------------------------
CREATE OR REPLACE PACKAGE PKG_BARBEARIA AS
    c_status_agendado     CONSTANT VARCHAR2(20) := 'AGENDADO';
    c_status_em_andamento CONSTANT VARCHAR2(20) := 'EM_ANDAMENTO';
    c_status_concluido    CONSTANT VARCHAR2(20) := 'CONCLUIDO';
    c_status_cancelado    CONSTANT VARCHAR2(20) := 'CANCELADO';

    -- Soma precos historicos congelados em TB_ITEM_AGENDAMENTO (somente leitura)
    FUNCTION FNC_CALCULAR_TOTAL_AGENDAMENTO (
        p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE
    ) RETURN NUMBER;

    -- Calcula comissao mensal de um barbeiro sobre pagamentos concluidos (cursor explicito)
    FUNCTION FNC_CALCULAR_COMISSAO_BARBEIRO (
        p_id_barbeiro IN TB_BARBEIRO.id_barbeiro%TYPE,
        p_mes         IN NUMBER,
        p_ano         IN NUMBER
    ) RETURN NUMBER;

    -- Reserva barbeiro (SELECT FOR UPDATE), valida intervalo/servicos e grava itens
    PROCEDURE PRC_CRIAR_AGENDAMENTO (
        p_id_cliente     IN TB_CLIENTE.id_cliente%TYPE,
        p_id_barbeiro    IN TB_BARBEIRO.id_barbeiro%TYPE,
        p_inicio         IN TB_AGENDAMENTO.data_hora_inicio%TYPE,
        p_servicos       IN SYS.ODCINUMBERLIST,
        p_id_agendamento OUT TB_AGENDAMENTO.id_agendamento%TYPE,
        p_observacoes    IN TB_AGENDAMENTO.observacoes%TYPE DEFAULT NULL
    );

    -- Inicia atendimento agendado (AGENDADO -> EM_ANDAMENTO)
    PROCEDURE PRC_INICIAR_ATENDIMENTO (
        p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE
    );

    -- Cancela atendimento aberto (AGENDADO/EM_ANDAMENTO -> CANCELADO)
    PROCEDURE PRC_CANCELAR_ATENDIMENTO (
        p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE,
        p_motivo         IN VARCHAR2 DEFAULT NULL
    );

    -- Quita e conclui atomicamente um atendimento com itens
    PROCEDURE PRC_CONCLUIR_ATENDIMENTO (
        p_id_agendamento  IN TB_AGENDAMENTO.id_agendamento%TYPE,
        p_desconto        IN TB_PAGAMENTO.valor_desconto%TYPE,
        p_forma_pagamento IN TB_PAGAMENTO.forma_pagamento%TYPE,
        p_valor_pago      OUT TB_PAGAMENTO.valor_pago%TYPE
    );

    -- Registra erros em TB_LOG_AUDITORIA via PRAGMA AUTONOMOUS_TRANSACTION
    PROCEDURE PRC_REGISTRAR_ERRO_LOG (
        p_origem   IN VARCHAR2,
        p_codigo   IN NUMBER,
        p_mensagem IN VARCHAR2,
        p_id_log   OUT TB_LOG_AUDITORIA.id_log%TYPE
    );
END PKG_BARBEARIA;
/
SHOW ERRORS PACKAGE PKG_BARBEARIA

-- ------------------------------------------------------------------------------
-- 2. PACKAGE BODY: PKG_BARBEARIA
-- ------------------------------------------------------------------------------
CREATE OR REPLACE PACKAGE BODY PKG_BARBEARIA AS

    FUNCTION FNC_CALCULAR_TOTAL_AGENDAMENTO (
        p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE
    ) RETURN NUMBER
    IS
        v_id TB_AGENDAMENTO.id_agendamento%TYPE;
        v_total NUMBER := 0;
        v_quantidade PLS_INTEGER := 0;
    BEGIN
        IF p_id_agendamento IS NULL THEN
            RAISE_APPLICATION_ERROR(-20002, 'Informe o agendamento.');
        END IF;
        BEGIN
            SELECT id_agendamento INTO v_id FROM TB_AGENDAMENTO
             WHERE id_agendamento = p_id_agendamento;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20011, 'Agendamento inexistente.');
        END;

        -- O cursor FOR abre, percorre e fecha o resultado automaticamente.
        FOR item IN (SELECT preco_cobrado FROM TB_ITEM_AGENDAMENTO
                      WHERE id_agendamento = p_id_agendamento) LOOP
            v_total := v_total + item.preco_cobrado;
            v_quantidade := v_quantidade + 1;
        END LOOP;
        IF v_quantidade = 0 THEN
            RAISE_APPLICATION_ERROR(-20012, 'Agendamento sem itens.');
        END IF;
        RETURN ROUND(v_total, 2);
    END FNC_CALCULAR_TOTAL_AGENDAMENTO;

    FUNCTION FNC_CALCULAR_COMISSAO_BARBEIRO (
        p_id_barbeiro IN TB_BARBEIRO.id_barbeiro%TYPE,
        p_mes         IN NUMBER,
        p_ano         IN NUMBER
    ) RETURN NUMBER
    IS
        v_percentual TB_BARBEIRO.percentual_comissao%TYPE;
        v_total_liquido NUMBER := 0;

        CURSOR c_pagamentos IS
            SELECT p.valor_pago
              FROM TB_PAGAMENTO p
              JOIN TB_AGENDAMENTO a ON a.id_agendamento = p.id_agendamento
             WHERE a.id_barbeiro = p_id_barbeiro
               AND a.status = c_status_concluido
               AND EXTRACT(MONTH FROM p.data_pagamento) = p_mes
               AND EXTRACT(YEAR FROM p.data_pagamento) = p_ano;
    BEGIN
        IF p_id_barbeiro IS NULL OR p_mes IS NULL OR p_ano IS NULL THEN
            RAISE_APPLICATION_ERROR(-20002, 'Informe barbeiro, mes e ano.');
        END IF;
        IF p_mes < 1 OR p_mes > 12 OR TRUNC(p_mes) <> p_mes THEN
            RAISE_APPLICATION_ERROR(-20018, 'Mes invalido: informe inteiro entre 1 e 12.');
        END IF;
        IF p_ano < 2000 OR p_ano > 2100 OR TRUNC(p_ano) <> p_ano THEN
            RAISE_APPLICATION_ERROR(-20018, 'Ano invalido: informe inteiro entre 2000 e 2100.');
        END IF;

        BEGIN
            SELECT percentual_comissao INTO v_percentual
              FROM TB_BARBEIRO
             WHERE id_barbeiro = p_id_barbeiro;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20004, 'Barbeiro inexistente.');
        END;

        FOR reg IN c_pagamentos LOOP
            v_total_liquido := v_total_liquido + reg.valor_pago;
        END LOOP;

        RETURN ROUND(v_total_liquido * (v_percentual / 100), 2);
    END FNC_CALCULAR_COMISSAO_BARBEIRO;

    PROCEDURE PRC_CRIAR_AGENDAMENTO (
        p_id_cliente     IN TB_CLIENTE.id_cliente%TYPE,
        p_id_barbeiro    IN TB_BARBEIRO.id_barbeiro%TYPE,
        p_inicio         IN TB_AGENDAMENTO.data_hora_inicio%TYPE,
        p_servicos       IN SYS.ODCINUMBERLIST,
        p_id_agendamento OUT TB_AGENDAMENTO.id_agendamento%TYPE,
        p_observacoes    IN TB_AGENDAMENTO.observacoes%TYPE DEFAULT NULL
    )
    IS
        v_cliente TB_CLIENTE.id_cliente%TYPE;
        v_ativo TB_BARBEIRO.ativo%TYPE;
        v_servico TB_SERVICO%ROWTYPE;
        v_precos SYS.ODCINUMBERLIST := SYS.ODCINUMBERLIST();
        v_quantidade PLS_INTEGER;
        v_minutos NUMBER := 0;
        v_fim TB_AGENDAMENTO.data_hora_fim%TYPE;
        v_conflitos PLS_INTEGER;
        e_conflito EXCEPTION;
    BEGIN
        SAVEPOINT sp_cp2_criar;
        p_id_agendamento := NULL;
        IF p_id_cliente IS NULL OR p_id_barbeiro IS NULL OR p_inicio IS NULL THEN
            RAISE_APPLICATION_ERROR(-20002, 'Informe cliente, barbeiro e inicio.');
        END IF;
        BEGIN
            v_quantidade := p_servicos.COUNT;
        EXCEPTION
            WHEN COLLECTION_IS_NULL THEN
                RAISE_APPLICATION_ERROR(-20006, 'Informe uma colecao de servicos nao nula.');
        END;
        IF v_quantidade = 0 THEN
            RAISE_APPLICATION_ERROR(-20006, 'Informe ao menos um servico.');
        END IF;
        BEGIN
            SELECT id_cliente INTO v_cliente FROM TB_CLIENTE
             WHERE id_cliente = p_id_cliente;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20003, 'Cliente inexistente.');
        END;
        BEGIN
            -- Serializa reservas do mesmo profissional ate COMMIT/ROLLBACK do chamador.
            -- A consulta de conflitos vem DEPOIS do bloqueio (READ COMMITTED).
            SELECT ativo INTO v_ativo FROM TB_BARBEIRO
             WHERE id_barbeiro = p_id_barbeiro FOR UPDATE;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20004, 'Barbeiro inexistente.');
        END;
        IF v_ativo <> 'S' THEN
            RAISE_APPLICATION_ERROR(-20005, 'Barbeiro inativo.');
        END IF;

        v_precos.EXTEND(v_quantidade);
        FOR i IN 1 .. v_quantidade LOOP
            IF p_servicos(i) IS NULL THEN
                RAISE_APPLICATION_ERROR(-20007, 'A colecao contem servico nulo.');
            END IF;
            FOR j IN 1 .. i - 1 LOOP
                IF p_servicos(i) = p_servicos(j) THEN
                    RAISE_APPLICATION_ERROR(-20010, 'Servico repetido na colecao.');
                END IF;
            END LOOP;
            BEGIN
                SELECT * INTO v_servico FROM TB_SERVICO
                 WHERE id_servico = p_servicos(i);
            EXCEPTION
                WHEN NO_DATA_FOUND THEN
                    RAISE_APPLICATION_ERROR(-20008, 'Servico inexistente: ' || p_servicos(i));
            END;
            IF v_servico.ativo <> 'S' THEN
                RAISE_APPLICATION_ERROR(-20009, 'Servico inativo: ' || p_servicos(i));
            END IF;
            -- Guarda o mesmo preco lido na validacao, sem reler o catalogo no INSERT.
            v_precos(i) := v_servico.preco;
            v_minutos := v_minutos + v_servico.duracao_minutos;
        END LOOP;
        v_fim := p_inicio + v_minutos / 1440; -- DATE + fracao de dia (24 * 60).
        SELECT COUNT(*) INTO v_conflitos FROM TB_AGENDAMENTO
         WHERE id_barbeiro = p_id_barbeiro AND status <> c_status_cancelado
           AND p_inicio < data_hora_fim AND v_fim > data_hora_inicio;
        IF v_conflitos > 0 THEN
            RAISE e_conflito;
        END IF;

        INSERT INTO TB_AGENDAMENTO
            (id_cliente, id_barbeiro, data_hora_inicio, data_hora_fim, status, observacoes)
        VALUES (p_id_cliente, p_id_barbeiro, p_inicio, v_fim, c_status_agendado, p_observacoes)
        RETURNING id_agendamento INTO p_id_agendamento;

        FOR i IN 1 .. v_quantidade LOOP
            INSERT INTO TB_ITEM_AGENDAMENTO (id_agendamento, id_servico, preco_cobrado)
            VALUES (p_id_agendamento, p_servicos(i), v_precos(i));
        END LOOP;
    EXCEPTION
        WHEN e_conflito THEN
            ROLLBACK TO sp_cp2_criar;
            RAISE_APPLICATION_ERROR(-20001, 'Horario indisponivel para este barbeiro.');
        WHEN DUP_VAL_ON_INDEX THEN
            ROLLBACK TO sp_cp2_criar;
            RAISE_APPLICATION_ERROR(-20017, 'Registro duplicado ao criar o agendamento.');
        WHEN OTHERS THEN
            ROLLBACK TO sp_cp2_criar;
            RAISE;
    END PRC_CRIAR_AGENDAMENTO;

    PROCEDURE PRC_INICIAR_ATENDIMENTO (
        p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE
    )
    IS
        v_status TB_AGENDAMENTO.status%TYPE;
    BEGIN
        SAVEPOINT sp_pkg_iniciar;
        IF p_id_agendamento IS NULL THEN
            RAISE_APPLICATION_ERROR(-20002, 'Informe o agendamento.');
        END IF;
        BEGIN
            SELECT status INTO v_status
              FROM TB_AGENDAMENTO
             WHERE id_agendamento = p_id_agendamento
               FOR UPDATE;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20011, 'Agendamento inexistente.');
        END;
        IF v_status <> c_status_agendado THEN
            RAISE_APPLICATION_ERROR(-20019, 'Somente agendamentos com status AGENDADO podem ser iniciados.');
        END IF;

        UPDATE TB_AGENDAMENTO
           SET status = c_status_em_andamento
         WHERE id_agendamento = p_id_agendamento;
    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK TO sp_pkg_iniciar;
            RAISE;
    END PRC_INICIAR_ATENDIMENTO;

    PROCEDURE PRC_CANCELAR_ATENDIMENTO (
        p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE,
        p_motivo         IN VARCHAR2 DEFAULT NULL
    )
    IS
        v_status    TB_AGENDAMENTO.status%TYPE;
        v_obs_atual TB_AGENDAMENTO.observacoes%TYPE;
        v_nova_obs  TB_AGENDAMENTO.observacoes%TYPE;
    BEGIN
        SAVEPOINT sp_pkg_cancelar;
        IF p_id_agendamento IS NULL THEN
            RAISE_APPLICATION_ERROR(-20002, 'Informe o agendamento.');
        END IF;
        BEGIN
            SELECT status, observacoes INTO v_status, v_obs_atual
              FROM TB_AGENDAMENTO
             WHERE id_agendamento = p_id_agendamento
               FOR UPDATE;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20011, 'Agendamento inexistente.');
        END;
        IF v_status NOT IN (c_status_agendado, c_status_em_andamento) THEN
            RAISE_APPLICATION_ERROR(-20020, 'Nao e possivel cancelar atendimento ja concluido ou cancelado.');
        END IF;

        IF TRIM(p_motivo) IS NOT NULL THEN
            v_nova_obs := SUBSTR(
                CASE WHEN v_obs_atual IS NOT NULL THEN v_obs_atual || ' | Cancelado: ' ELSE 'Cancelado: ' END || TRIM(p_motivo),
                1, 255
            );
        ELSE
            v_nova_obs := v_obs_atual;
        END IF;

        UPDATE TB_AGENDAMENTO
           SET status = c_status_cancelado,
               observacoes = v_nova_obs
         WHERE id_agendamento = p_id_agendamento;
    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK TO sp_pkg_cancelar;
            RAISE;
    END PRC_CANCELAR_ATENDIMENTO;

    PROCEDURE PRC_CONCLUIR_ATENDIMENTO (
        p_id_agendamento  IN TB_AGENDAMENTO.id_agendamento%TYPE,
        p_desconto        IN TB_PAGAMENTO.valor_desconto%TYPE,
        p_forma_pagamento IN TB_PAGAMENTO.forma_pagamento%TYPE,
        p_valor_pago      OUT TB_PAGAMENTO.valor_pago%TYPE
    )
    IS
        v_status TB_AGENDAMENTO.status%TYPE;
        v_pagamentos PLS_INTEGER;
        v_bruto NUMBER;
        v_desconto NUMBER;
        v_liquido NUMBER;
        v_forma VARCHAR2(32767);
    BEGIN
        SAVEPOINT sp_cp2_concluir;
        p_valor_pago := NULL;
        IF p_id_agendamento IS NULL THEN
            RAISE_APPLICATION_ERROR(-20002, 'Informe o agendamento.');
        END IF;
        BEGIN
            SELECT status INTO v_status FROM TB_AGENDAMENTO
             WHERE id_agendamento = p_id_agendamento FOR UPDATE;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RAISE_APPLICATION_ERROR(-20011, 'Agendamento inexistente.');
        END;
        IF v_status NOT IN (c_status_agendado, c_status_em_andamento) THEN
            RAISE_APPLICATION_ERROR(-20013, 'Somente agendado ou em andamento pode ser concluido.');
        END IF;
        SELECT COUNT(*) INTO v_pagamentos FROM TB_PAGAMENTO
         WHERE id_agendamento = p_id_agendamento;
        IF v_pagamentos > 0 THEN
            RAISE_APPLICATION_ERROR(-20014, 'Agendamento ja possui pagamento.');
        END IF;
        v_bruto := FNC_CALCULAR_TOTAL_AGENDAMENTO(p_id_agendamento);
        IF p_desconto IS NULL OR p_desconto < 0 OR p_desconto >= v_bruto THEN
            RAISE_APPLICATION_ERROR(-20015, 'Desconto deve ser informado, nao negativo e menor que o bruto.');
        END IF;
        v_desconto := ROUND(p_desconto, 2);
        v_liquido := ROUND(v_bruto - v_desconto, 2);
        IF v_liquido <= 0 THEN
            RAISE_APPLICATION_ERROR(-20015, 'Desconto arredondado deve manter o valor pago positivo.');
        END IF;
        v_forma := UPPER(TRIM(p_forma_pagamento));
        IF v_forma IS NULL OR v_forma NOT IN ('PIX', 'DINHEIRO', 'CARTAO_DEBITO', 'CARTAO_CREDITO') THEN
            RAISE_APPLICATION_ERROR(-20016, 'Forma de pagamento invalida ou nula.');
        END IF;

        INSERT INTO TB_PAGAMENTO
            (id_agendamento, valor_bruto, valor_desconto, valor_pago, forma_pagamento)
        VALUES (p_id_agendamento, v_bruto, v_desconto, v_liquido, v_forma);
        UPDATE TB_AGENDAMENTO SET status = c_status_concluido
         WHERE id_agendamento = p_id_agendamento;
        -- A linha esta bloqueada e foi encontrada; demonstra o atributo do ultimo DML.
        IF SQL%ROWCOUNT <> 1 THEN
            RAISE_APPLICATION_ERROR(-20011, 'Agendamento nao atualizado.');
        END IF;
        p_valor_pago := v_liquido;
    EXCEPTION
        WHEN DUP_VAL_ON_INDEX THEN
            ROLLBACK TO sp_cp2_concluir;
            RAISE_APPLICATION_ERROR(-20017, 'Registro duplicado ao registrar pagamento.');
        WHEN OTHERS THEN
            ROLLBACK TO sp_cp2_concluir;
            RAISE;
    END PRC_CONCLUIR_ATENDIMENTO;

    PROCEDURE PRC_REGISTRAR_ERRO_LOG (
        p_origem   IN VARCHAR2,
        p_codigo   IN NUMBER,
        p_mensagem IN VARCHAR2,
        p_id_log   OUT TB_LOG_AUDITORIA.id_log%TYPE
    )
    IS
        PRAGMA AUTONOMOUS_TRANSACTION;
        v_detalhes TB_LOG_AUDITORIA.detalhes%TYPE;
    BEGIN
        v_detalhes := SUBSTR(
            '[' || NVL(TRIM(p_origem), 'SISTEMA') || '] SQLCODE=' ||
            NVL(TO_CHAR(p_codigo), 'N/A') || ' - ' || NVL(TRIM(p_mensagem), 'Erro sem mensagem'),
            1, 500
        );
        INSERT INTO TB_LOG_AUDITORIA (tabela, operacao, usuario_oracle, data_hora, detalhes)
        VALUES ('ERRO_PLSQL', 'INSERT', USER, SYSDATE, v_detalhes)
        RETURNING id_log INTO p_id_log;
        COMMIT;
    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK;
            RAISE;
    END PRC_REGISTRAR_ERRO_LOG;

END PKG_BARBEARIA;
/
SHOW ERRORS PACKAGE BODY PKG_BARBEARIA

-- ------------------------------------------------------------------------------
-- 3. FUNCTIONS E PROCEDURES STANDALONE (Compatibilidade com API / SQL / CP2)
-- ------------------------------------------------------------------------------

-- Finalidade: somar os precos historicos, sem consultar o preco atual do catalogo.
-- Entrada: ID do agendamento. Saida: total NUMBER (duas casas).
-- Erros: -20002 ID nulo; -20011 inexistente; -20012 sem itens.
-- Transacao: somente leitura; nao executa DML, COMMIT ou ROLLBACK.
CREATE OR REPLACE FUNCTION FNC_CALCULAR_TOTAL_AGENDAMENTO (
    p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE
) RETURN NUMBER
IS
BEGIN
    RETURN PKG_BARBEARIA.FNC_CALCULAR_TOTAL_AGENDAMENTO(p_id_agendamento => p_id_agendamento);
END;
/
SHOW ERRORS FUNCTION FNC_CALCULAR_TOTAL_AGENDAMENTO

-- Finalidade: calcular comissao mensal do barbeiro com base em atendimentos concluidos.
-- Entradas: id_barbeiro, mes (1..12), ano (2000..2100). Saida: comissao NUMBER.
-- Erros: -20002 parametro nulo; -20004 barbeiro inexistente; -20018 mes/ano invalido.
-- Transacao: somente leitura; nao executa DML, COMMIT ou ROLLBACK.
CREATE OR REPLACE FUNCTION FNC_CALCULAR_COMISSAO_BARBEIRO (
    p_id_barbeiro IN TB_BARBEIRO.id_barbeiro%TYPE,
    p_mes         IN NUMBER,
    p_ano         IN NUMBER
) RETURN NUMBER
IS
BEGIN
    RETURN PKG_BARBEARIA.FNC_CALCULAR_COMISSAO_BARBEIRO(
        p_id_barbeiro => p_id_barbeiro,
        p_mes         => p_mes,
        p_ano         => p_ano
    );
END;
/
SHOW ERRORS FUNCTION FNC_CALCULAR_COMISSAO_BARBEIRO

-- Finalidade: reservar o barbeiro e congelar os precos dos servicos contratados.
-- Entradas: cliente, barbeiro, inicio DATE, SYS.ODCINUMBERLIST de servicos,
--           observacoes opcionais. Saida: ID gerado em p_id_agendamento.
-- Erros: -20001 conflito; -20002..-20010 validacoes; -20017 unicidade.
-- Transacao: SAVEPOINT na entrada; falha desfaz apenas esta chamada e relanca.
CREATE OR REPLACE PROCEDURE PRC_CRIAR_AGENDAMENTO (
    p_id_cliente     IN TB_CLIENTE.id_cliente%TYPE,
    p_id_barbeiro    IN TB_BARBEIRO.id_barbeiro%TYPE,
    p_inicio         IN TB_AGENDAMENTO.data_hora_inicio%TYPE,
    p_servicos       IN SYS.ODCINUMBERLIST,
    p_id_agendamento OUT TB_AGENDAMENTO.id_agendamento%TYPE,
    p_observacoes    IN TB_AGENDAMENTO.observacoes%TYPE DEFAULT NULL
)
IS
BEGIN
    PKG_BARBEARIA.PRC_CRIAR_AGENDAMENTO(
        p_id_cliente     => p_id_cliente,
        p_id_barbeiro    => p_id_barbeiro,
        p_inicio         => p_inicio,
        p_servicos       => p_servicos,
        p_id_agendamento => p_id_agendamento,
        p_observacoes    => p_observacoes
    );
END;
/
SHOW ERRORS PROCEDURE PRC_CRIAR_AGENDAMENTO

-- Finalidade: quitar e concluir atomicamente um atendimento com itens.
-- Entradas: agendamento, desconto (obrigatorio; use 0), forma de pagamento.
-- Saida: p_valor_pago. Erros: -20002, -20011..-20017.
-- Transacao: SAVEPOINT na entrada, sem COMMIT; erro faz ROLLBACK TO e propaga.
CREATE OR REPLACE PROCEDURE PRC_CONCLUIR_ATENDIMENTO (
    p_id_agendamento  IN TB_AGENDAMENTO.id_agendamento%TYPE,
    p_desconto        IN TB_PAGAMENTO.valor_desconto%TYPE,
    p_forma_pagamento IN TB_PAGAMENTO.forma_pagamento%TYPE,
    p_valor_pago      OUT TB_PAGAMENTO.valor_pago%TYPE
)
IS
BEGIN
    PKG_BARBEARIA.PRC_CONCLUIR_ATENDIMENTO(
        p_id_agendamento  => p_id_agendamento,
        p_desconto        => p_desconto,
        p_forma_pagamento => p_forma_pagamento,
        p_valor_pago      => p_valor_pago
    );
END;
/
SHOW ERRORS PROCEDURE PRC_CONCLUIR_ATENDIMENTO

-- ------------------------------------------------------------------------------
-- 4. TRIGGERS DE AUDITORIA DML (TB_AGENDAMENTO e TB_PAGAMENTO)
-- ------------------------------------------------------------------------------
-- Finalidade: registrar em TB_LOG_AUDITORIA toda mutacao em agendamentos e
--             pagamentos, mantendo atomicidade com a transacao do chamador.
CREATE OR REPLACE TRIGGER TRG_AUDITORIA_AGENDAMENTO
AFTER INSERT OR UPDATE OR DELETE ON TB_AGENDAMENTO
FOR EACH ROW
DECLARE
    v_operacao TB_LOG_AUDITORIA.operacao%TYPE;
    v_detalhes TB_LOG_AUDITORIA.detalhes%TYPE;
BEGIN
    IF INSERTING THEN
        v_operacao := 'INSERT';
        v_detalhes := SUBSTR(
            'Agendamento ID=' || :NEW.id_agendamento ||
            ' criado (cliente=' || :NEW.id_cliente ||
            ', barbeiro=' || :NEW.id_barbeiro ||
            ', inicio=' || TO_CHAR(:NEW.data_hora_inicio, 'YYYY-MM-DD HH24:MI') ||
            ', status=' || :NEW.status || ')',
            1, 500
        );
    ELSIF UPDATING THEN
        v_operacao := 'UPDATE';
        v_detalhes := SUBSTR(
            'Agendamento ID=' || :NEW.id_agendamento ||
            ' alterado (status: ' || :OLD.status || ' -> ' || :NEW.status ||
            ', inicio: ' || TO_CHAR(:NEW.data_hora_inicio, 'YYYY-MM-DD HH24:MI') || ')',
            1, 500
        );
    ELSE
        v_operacao := 'DELETE';
        v_detalhes := SUBSTR(
            'Agendamento ID=' || :OLD.id_agendamento ||
            ' removido (status anterior=' || :OLD.status || ')',
            1, 500
        );
    END IF;

    INSERT INTO TB_LOG_AUDITORIA (tabela, operacao, usuario_oracle, data_hora, detalhes)
    VALUES ('TB_AGENDAMENTO', v_operacao, USER, SYSDATE, v_detalhes);
END;
/
SHOW ERRORS TRIGGER TRG_AUDITORIA_AGENDAMENTO

CREATE OR REPLACE TRIGGER TRG_AUDITORIA_PAGAMENTO
AFTER INSERT OR UPDATE OR DELETE ON TB_PAGAMENTO
FOR EACH ROW
DECLARE
    v_operacao TB_LOG_AUDITORIA.operacao%TYPE;
    v_detalhes TB_LOG_AUDITORIA.detalhes%TYPE;
BEGIN
    IF INSERTING THEN
        v_operacao := 'INSERT';
        v_detalhes := SUBSTR(
            'Pagamento ID=' || :NEW.id_pagamento ||
            ' (agendamento=' || :NEW.id_agendamento ||
            ', bruto=' || :NEW.valor_bruto ||
            ', desconto=' || :NEW.valor_desconto ||
            ', pago=' || :NEW.valor_pago ||
            ', forma=' || :NEW.forma_pagamento || ')',
            1, 500
        );
    ELSIF UPDATING THEN
        v_operacao := 'UPDATE';
        v_detalhes := SUBSTR(
            'Pagamento ID=' || :NEW.id_pagamento ||
            ' atualizado (pago: ' || :OLD.valor_pago || ' -> ' || :NEW.valor_pago ||
            ', forma=' || :NEW.forma_pagamento || ')',
            1, 500
        );
    ELSE
        v_operacao := 'DELETE';
        v_detalhes := SUBSTR(
            'Pagamento ID=' || :OLD.id_pagamento ||
            ' removido (agendamento=' || :OLD.id_agendamento ||
            ', pago=' || :OLD.valor_pago || ')',
            1, 500
        );
    END IF;

    INSERT INTO TB_LOG_AUDITORIA (tabela, operacao, usuario_oracle, data_hora, detalhes)
    VALUES ('TB_PAGAMENTO', v_operacao, USER, SYSDATE, v_detalhes);
END;
/
SHOW ERRORS TRIGGER TRG_AUDITORIA_PAGAMENTO

-- CREATE pode gerar objeto INVALID sem disparar WHENEVER SQLERROR.
DECLARE
    v_invalidos PLS_INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_invalidos FROM USER_OBJECTS
     WHERE object_name IN (
               'FNC_CALCULAR_TOTAL_AGENDAMENTO',
               'FNC_CALCULAR_COMISSAO_BARBEIRO',
               'PRC_CRIAR_AGENDAMENTO',
               'PRC_CONCLUIR_ATENDIMENTO',
               'TRG_AUDITORIA_AGENDAMENTO',
               'TRG_AUDITORIA_PAGAMENTO',
               'PKG_BARBEARIA'
           )
       AND object_type IN ('PROCEDURE', 'FUNCTION', 'TRIGGER', 'PACKAGE', 'PACKAGE BODY')
       AND status <> 'VALID';
    IF v_invalidos > 0 THEN
        RAISE_APPLICATION_ERROR(-20801, 'Objetos PL/SQL invalidos: consulte USER_ERRORS.');
    END IF;
END;
/
