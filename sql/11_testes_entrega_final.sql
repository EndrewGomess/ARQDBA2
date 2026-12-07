-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- SCRIPT DE TESTES DA ENTREGA FINAL: 11_testes_entrega_final.sql
-- Verifica os novos componentes da Entrega Final sem deixar residuos no banco:
--   - FNC_CALCULAR_COMISSAO_BARBEIRO (calculo real, mes vazio e excecoes)
--   - PKG_BARBEARIA (PRC_INICIAR_ATENDIMENTO, PRC_CANCELAR_ATENDIMENTO, delegacoes)
--   - Triggers DML (TRG_AUDITORIA_AGENDAMENTO e TRG_AUDITORIA_PAGAMENTO)
--   - Registro autonomo de erros (PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG)
--   - Views (VW_AGENDA_DO_DIA e VW_FATURAMENTO_MENSAL_BARBEIRO)
-- ==============================================================================

SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

DECLARE
    v_testes       PLS_INTEGER := 0;
    v_barbeiro_1   TB_BARBEIRO.id_barbeiro%TYPE;
    v_cliente_1    TB_CLIENTE.id_cliente%TYPE;
    v_servico_1    TB_SERVICO.id_servico%TYPE;
    v_agend_teste  TB_AGENDAMENTO.id_agendamento%TYPE;
    v_comissao     NUMBER;
    v_total        NUMBER;
    v_pago         NUMBER;
    v_qtd          NUMBER;
    v_status       TB_AGENDAMENTO.status%TYPE;
    v_codigo       NUMBER;
    v_id_log_err   TB_LOG_AUDITORIA.id_log%TYPE;

    PROCEDURE verificar(p_cond BOOLEAN, p_msg VARCHAR2) IS
    BEGIN
        IF p_cond IS NULL OR NOT p_cond THEN
            RAISE_APPLICATION_ERROR(-20800, 'FALHOU (Entrega Final): ' || p_msg);
        END IF;
        v_testes := v_testes + 1;
        DBMS_OUTPUT.PUT_LINE('OK ' || v_testes || ': ' || p_msg);
    END;
BEGIN
    IF DBMS_TRANSACTION.LOCAL_TRANSACTION_ID(FALSE) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20802, 'Execute os testes sem transacao pendente.');
    END IF;

    -- 1. Validar FNC_CALCULAR_COMISSAO_BARBEIRO na massa real (11/2026)
    SELECT id_barbeiro INTO v_barbeiro_1
      FROM TB_BARBEIRO
     WHERE nome = 'Rafael Martins';
    -- Rafael Martins tem 31% de comissao e 1 pagamento em 29/11/2026 no valor de R$ 65,00 -> 20,15
    v_comissao := FNC_CALCULAR_COMISSAO_BARBEIRO(v_barbeiro_1, 11, 2026);
    verificar(v_comissao = 20.15, 'F1: Comissao Rafael Martins 11/2026 = 20.15 (recebido ' || v_comissao || ')');

    v_comissao := FNC_CALCULAR_COMISSAO_BARBEIRO(v_barbeiro_1, 1, 2026);
    verificar(v_comissao = 0, 'F2: Mes sem movimento retorna 0');

    v_codigo := 0;
    BEGIN
        v_comissao := FNC_CALCULAR_COMISSAO_BARBEIRO(v_barbeiro_1, 13, 2026);
    EXCEPTION
        WHEN OTHERS THEN v_codigo := SQLCODE;
    END;
    verificar(v_codigo = -20018, 'F3: Mes invalido (13) gera -20018');

    v_codigo := 0;
    BEGIN
        v_comissao := FNC_CALCULAR_COMISSAO_BARBEIRO(-999, 11, 2026);
    EXCEPTION
        WHEN OTHERS THEN v_codigo := SQLCODE;
    END;
    verificar(v_codigo = -20004, 'F4: Barbeiro inexistente gera -20004');

    -- 2. Validar Views sobre a massa
    SELECT COUNT(*) INTO v_qtd FROM VW_AGENDA_DO_DIA;
    verificar(v_qtd >= 10, 'F5: VW_AGENDA_DO_DIA retorna agendamentos da massa (' || v_qtd || ')');

    SELECT comissao_calculada INTO v_comissao
      FROM VW_FATURAMENTO_MENSAL_BARBEIRO
     WHERE id_barbeiro = v_barbeiro_1 AND competencia_mes = '2026-11';
    verificar(v_comissao = 20.15, 'F6: VW_FATURAMENTO_MENSAL_BARBEIRO bate com FNC_CALCULAR_COMISSAO_BARBEIRO');

    -- 3. Validar PKG_BARBEARIA + Triggers DML com isolamento por SAVEPOINT
    SAVEPOINT sp_entrega_final;

    SELECT id_cliente INTO v_cliente_1 FROM TB_CLIENTE WHERE email = 'cliente01@cp2.example.invalid';
    SELECT id_servico INTO v_servico_1 FROM TB_SERVICO WHERE nome = 'Corte tradicional';

    -- Cria agendamento via PKG_BARBEARIA
    PKG_BARBEARIA.PRC_CRIAR_AGENDAMENTO(
        p_id_cliente     => v_cliente_1,
        p_id_barbeiro    => v_barbeiro_1,
        p_inicio         => DATE '2026-12-05' + 10/24,
        p_servicos       => SYS.ODCINUMBERLIST(v_servico_1),
        p_id_agendamento => v_agend_teste,
        p_observacoes    => 'Teste Entrega Final'
    );
    v_total := PKG_BARBEARIA.FNC_CALCULAR_TOTAL_AGENDAMENTO(v_agend_teste);
    verificar(v_total = 40, 'F7: PKG_BARBEARIA criou e calculou total = 40');

    -- Verifica disparo de TRG_AUDITORIA_AGENDAMENTO (INSERT)
    SELECT COUNT(*) INTO v_qtd FROM TB_LOG_AUDITORIA
     WHERE tabela = 'TB_AGENDAMENTO' AND operacao = 'INSERT'
       AND detalhes LIKE 'Agendamento ID=' || v_agend_teste || '%';
    verificar(v_qtd = 1, 'F8: Trigger registrou INSERT do agendamento em TB_LOG_AUDITORIA');

    -- Inicia atendimento (AGENDADO -> EM_ANDAMENTO)
    PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO(v_agend_teste);
    SELECT status INTO v_status FROM TB_AGENDAMENTO WHERE id_agendamento = v_agend_teste;
    verificar(v_status = 'EM_ANDAMENTO', 'F9: PRC_INICIAR_ATENDIMENTO alterou status para EM_ANDAMENTO');

    -- Tenta iniciar novamente -> deve falhar com -20019
    v_codigo := 0;
    BEGIN
        PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO(v_agend_teste);
    EXCEPTION
        WHEN OTHERS THEN v_codigo := SQLCODE;
    END;
    verificar(v_codigo = -20019, 'F10: Iniciar agendamento ja EM_ANDAMENTO gera -20019');

    -- Conclui via PKG_BARBEARIA e verifica trigger de pagamento
    PKG_BARBEARIA.PRC_CONCLUIR_ATENDIMENTO(v_agend_teste, 5, 'PIX', v_pago);
    verificar(v_pago = 35, 'F11: PRC_CONCLUIR_ATENDIMENTO via package retornou 35');

    SELECT COUNT(*) INTO v_qtd FROM TB_LOG_AUDITORIA
     WHERE tabela = 'TB_PAGAMENTO' AND operacao = 'INSERT'
       AND detalhes LIKE '%agendamento=' || v_agend_teste || '%';
    verificar(v_qtd = 1, 'F12: Trigger registrou INSERT do pagamento em TB_LOG_AUDITORIA');

    -- Tenta cancelar atendimento concluido -> deve falhar com -20020
    v_codigo := 0;
    BEGIN
        PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO(v_agend_teste, 'Tentativa invalida');
    EXCEPTION
        WHEN OTHERS THEN v_codigo := SQLCODE;
    END;
    verificar(v_codigo = -20020, 'F13: Cancelar atendimento concluido gera -20020');

    -- Testa cancelamento valido em outro agendamento
    PKG_BARBEARIA.PRC_CRIAR_AGENDAMENTO(
        v_cliente_1, v_barbeiro_1, DATE '2026-12-05' + 12/24,
        SYS.ODCINUMBERLIST(v_servico_1), v_agend_teste, 'Para cancelar'
    );
    PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO(v_agend_teste, 'Cliente remarcou');
    SELECT status INTO v_status FROM TB_AGENDAMENTO WHERE id_agendamento = v_agend_teste;
    verificar(v_status = 'CANCELADO', 'F14: PRC_CANCELAR_ATENDIMENTO cancelou agendamento aberto');

    -- Desfaz tudo criado nos testes de API/Trigger
    ROLLBACK TO sp_entrega_final;

    SELECT COUNT(*) INTO v_qtd FROM TB_LOG_AUDITORIA
     WHERE detalhes LIKE '%Teste Entrega Final%' OR detalhes LIKE '%agendamento=' || v_agend_teste || '%';
    verificar(v_qtd = 0, 'F15: ROLLBACK desfez tambem os registros das triggers de auditoria');

    -- 4. Testa registro autonomo de erro (persiste mesmo se transacao principal der ROLLBACK)
    SAVEPOINT sp_antes_erro_autonomo;
    INSERT INTO TB_CLIENTE (nome, telefone) VALUES ('Temporario Rollback', '16999998888');
    PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG('TESTE_FINAL', -20001, 'Simulacao de erro autonomo', v_id_log_err);
    ROLLBACK TO sp_antes_erro_autonomo;

    SELECT COUNT(*) INTO v_qtd FROM TB_LOG_AUDITORIA WHERE id_log = v_id_log_err;
    verificar(v_qtd = 1, 'F16: PRC_REGISTRAR_ERRO_LOG persistiu erro de forma autonoma apos ROLLBACK');

    -- Limpa exclusivamente o log sentinela deste teste
    DELETE FROM TB_LOG_AUDITORIA WHERE id_log = v_id_log_err;
    COMMIT;

    DBMS_OUTPUT.PUT_LINE('SUCESSO ENTREGA FINAL: ' || v_testes || ' verificacoes aprovadas sem residuos.');
END;
/
