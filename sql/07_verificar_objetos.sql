SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
SELECT object_name, object_type, status FROM USER_OBJECTS
 WHERE object_name IN ('FNC_CALCULAR_TOTAL_AGENDAMENTO', 'PRC_CRIAR_AGENDAMENTO',
                       'PRC_CONCLUIR_ATENDIMENTO')
 ORDER BY object_name;
SELECT name, type, line, position, text FROM USER_ERRORS
 WHERE name IN ('FNC_CALCULAR_TOTAL_AGENDAMENTO', 'PRC_CRIAR_AGENDAMENTO',
                'PRC_CONCLUIR_ATENDIMENTO')
 ORDER BY name, sequence;
DECLARE
    v_validos PLS_INTEGER;
    v_erros PLS_INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_validos FROM USER_OBJECTS
     WHERE object_name IN ('FNC_CALCULAR_TOTAL_AGENDAMENTO', 'PRC_CRIAR_AGENDAMENTO',
                           'PRC_CONCLUIR_ATENDIMENTO')
       AND object_type IN ('PROCEDURE', 'FUNCTION') AND status = 'VALID';
    SELECT COUNT(*) INTO v_erros FROM USER_ERRORS
     WHERE name IN ('FNC_CALCULAR_TOTAL_AGENDAMENTO', 'PRC_CRIAR_AGENDAMENTO',
                    'PRC_CONCLUIR_ATENDIMENTO') AND attribute = 'ERROR';
    IF v_validos <> 3 OR v_erros <> 0 THEN
        RAISE_APPLICATION_ERROR(-20801, 'Esperadas tres rotinas VALID e nenhum erro de compilacao.');
    END IF;
    DBMS_OUTPUT.PUT_LINE('Verificacao Oracle: tres rotinas VALID; nenhum erro de compilacao.');
END;
/
