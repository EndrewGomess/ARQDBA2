SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

-- Finalidade: somar os precos historicos, sem consultar o preco atual do catalogo.
-- Entrada: ID do agendamento. Saida: total NUMBER (duas casas).
-- Erros: -20002 ID nulo; -20011 inexistente; -20012 sem itens.
-- Transacao: somente leitura; nao executa DML, COMMIT ou ROLLBACK.
CREATE OR REPLACE FUNCTION FNC_CALCULAR_TOTAL_AGENDAMENTO (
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
END;
/
SHOW ERRORS FUNCTION FNC_CALCULAR_TOTAL_AGENDAMENTO

-- Finalidade: reservar o barbeiro e congelar os precos dos servicos contratados.
-- Entradas: cliente, barbeiro, inicio DATE, SYS.ODCINUMBERLIST de servicos,
--           observacoes opcionais. Saida: ID gerado em p_id_agendamento.
-- Erros: -20001 conflito; -20002..-20010 validacoes; -20017 unicidade.
-- Transacao: SAVEPOINT na entrada; falha desfaz apenas esta chamada e relanca.
-- O chamador confirma a transacao. O OUT so deve ser utilizado no sucesso.
CREATE OR REPLACE PROCEDURE PRC_CRIAR_AGENDAMENTO (
    p_id_cliente IN TB_CLIENTE.id_cliente%TYPE,
    p_id_barbeiro IN TB_BARBEIRO.id_barbeiro%TYPE,
    p_inicio IN TB_AGENDAMENTO.data_hora_inicio%TYPE,
    p_servicos IN SYS.ODCINUMBERLIST,
    p_id_agendamento OUT TB_AGENDAMENTO.id_agendamento%TYPE,
    p_observacoes IN TB_AGENDAMENTO.observacoes%TYPE DEFAULT NULL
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
     WHERE id_barbeiro = p_id_barbeiro AND status <> 'CANCELADO'
       AND p_inicio < data_hora_fim AND v_fim > data_hora_inicio;
    IF v_conflitos > 0 THEN
        RAISE e_conflito;
    END IF;

    INSERT INTO TB_AGENDAMENTO
        (id_cliente, id_barbeiro, data_hora_inicio, data_hora_fim, status, observacoes)
    VALUES (p_id_cliente, p_id_barbeiro, p_inicio, v_fim, 'AGENDADO', p_observacoes)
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
END;
/
SHOW ERRORS PROCEDURE PRC_CRIAR_AGENDAMENTO

-- Finalidade: quitar e concluir atomicamente um atendimento com itens.
-- Entradas: agendamento, desconto (obrigatorio; use 0), forma de pagamento.
-- Saida: p_valor_pago. Erros: -20002, -20011..-20017 (mapa em docs/checkpoint2.md).
-- Transacao: SAVEPOINT na entrada, sem COMMIT; erro faz ROLLBACK TO e propaga.
-- Desconto e liquido sao arredondados a duas casas antes da persistencia.
CREATE OR REPLACE PROCEDURE PRC_CONCLUIR_ATENDIMENTO (
    p_id_agendamento IN TB_AGENDAMENTO.id_agendamento%TYPE,
    p_desconto IN TB_PAGAMENTO.valor_desconto%TYPE,
    p_forma_pagamento IN TB_PAGAMENTO.forma_pagamento%TYPE,
    p_valor_pago OUT TB_PAGAMENTO.valor_pago%TYPE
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
    IF v_status NOT IN ('AGENDADO', 'EM_ANDAMENTO') THEN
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
    UPDATE TB_AGENDAMENTO SET status = 'CONCLUIDO'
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
END;
/
SHOW ERRORS PROCEDURE PRC_CONCLUIR_ATENDIMENTO

-- CREATE pode gerar objeto INVALID sem disparar WHENEVER SQLERROR.
DECLARE
    v_invalidos PLS_INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_invalidos FROM USER_OBJECTS
     WHERE object_name IN ('FNC_CALCULAR_TOTAL_AGENDAMENTO', 'PRC_CRIAR_AGENDAMENTO',
                           'PRC_CONCLUIR_ATENDIMENTO')
       AND object_type IN ('PROCEDURE', 'FUNCTION') AND status <> 'VALID';
    IF v_invalidos > 0 THEN
        RAISE_APPLICATION_ERROR(-20801, 'Rotinas invalidas: consulte USER_ERRORS.');
    END IF;
END;
/
