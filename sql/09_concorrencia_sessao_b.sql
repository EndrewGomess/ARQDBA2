SET SERVEROUTPUT ON
SET DEFINE ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
-- esperado: -20001 para COMMIT em A; 0 para ROLLBACK em A.
DEFINE cp2_c = &id_cliente_impresso_em_A
DEFINE cp2_b = &id_barbeiro_impresso_em_A
DEFINE cp2_s = &id_servico_impresso_em_A
DEFINE cp2_esperado = &codigo_esperado_menos_20001_ou_0
DECLARE
    v_id NUMBER;
    v_codigo NUMBER := 0;
BEGIN
    IF DBMS_TRANSACTION.LOCAL_TRANSACTION_ID(FALSE) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20802,'Sessao B deve iniciar sem transacao pendente.');
    END IF;
    BEGIN
        PRC_CRIAR_AGENDAMENTO(&cp2_c,&cp2_b,DATE '2026-12-02'+9/24,
                             SYS.ODCINUMBERLIST(&cp2_s),v_id);
    EXCEPTION
        WHEN OTHERS THEN
            v_codigo := SQLCODE;
            DBMS_OUTPUT.PUT_LINE('Retorno recebido apos liberacao de A: ' || SQLERRM);
    END;
    IF v_codigo <> &cp2_esperado THEN
        RAISE_APPLICATION_ERROR(-20800,'Concorrencia divergente: SQLCODE=' || v_codigo);
    END IF;
    ROLLBACK; -- Mesmo na variante de sucesso, B nao persiste sua reserva de teste.
    DBMS_OUTPUT.PUT_LINE('Resultado conferido: SQLCODE=' || v_codigo || '; tentativa B desfeita.');
END;
/
UNDEFINE cp2_c
UNDEFINE cp2_b
UNDEFINE cp2_s
UNDEFINE cp2_esperado
