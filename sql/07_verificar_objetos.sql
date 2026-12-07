-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- SCRIPT DE VERIFICACAO: 07_verificar_objetos.sql
-- Verifica tabelas, views, functions, procedures, triggers e package no catalogo.
-- ==============================================================================

SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

SELECT object_name, object_type, status
  FROM USER_OBJECTS
 WHERE object_name IN (
           'TB_CLIENTE', 'TB_BARBEIRO', 'TB_CATEGORIA_SERVICO', 'TB_SERVICO',
           'TB_AGENDAMENTO', 'TB_ITEM_AGENDAMENTO', 'TB_PAGAMENTO', 'TB_LOG_AUDITORIA',
           'VW_AGENDA_DO_DIA', 'VW_FATURAMENTO_MENSAL_BARBEIRO',
           'FNC_CALCULAR_TOTAL_AGENDAMENTO', 'FNC_CALCULAR_COMISSAO_BARBEIRO',
           'PRC_CRIAR_AGENDAMENTO', 'PRC_CONCLUIR_ATENDIMENTO',
           'TRG_AUDITORIA_AGENDAMENTO', 'TRG_AUDITORIA_PAGAMENTO',
           'PKG_BARBEARIA'
       )
 ORDER BY object_type, object_name;

SELECT name, type, line, position, text
  FROM USER_ERRORS
 WHERE name IN (
           'FNC_CALCULAR_TOTAL_AGENDAMENTO', 'FNC_CALCULAR_COMISSAO_BARBEIRO',
           'PRC_CRIAR_AGENDAMENTO', 'PRC_CONCLUIR_ATENDIMENTO',
           'TRG_AUDITORIA_AGENDAMENTO', 'TRG_AUDITORIA_PAGAMENTO',
           'PKG_BARBEARIA',
           'VW_AGENDA_DO_DIA', 'VW_FATURAMENTO_MENSAL_BARBEIRO'
       )
 ORDER BY name, sequence;

DECLARE
    v_tabelas    PLS_INTEGER;
    v_views      PLS_INTEGER;
    v_rotinas    PLS_INTEGER;
    v_triggers   PLS_INTEGER;
    v_pkg        PLS_INTEGER;
    v_erros      PLS_INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_tabelas FROM USER_TABLES
     WHERE table_name IN (
               'TB_CLIENTE', 'TB_BARBEIRO', 'TB_CATEGORIA_SERVICO', 'TB_SERVICO',
               'TB_AGENDAMENTO', 'TB_ITEM_AGENDAMENTO', 'TB_PAGAMENTO', 'TB_LOG_AUDITORIA'
           );

    SELECT COUNT(*) INTO v_views FROM USER_OBJECTS
     WHERE object_name IN ('VW_AGENDA_DO_DIA', 'VW_FATURAMENTO_MENSAL_BARBEIRO')
       AND object_type = 'VIEW' AND status = 'VALID';

    SELECT COUNT(*) INTO v_rotinas FROM USER_OBJECTS
     WHERE object_name IN (
               'FNC_CALCULAR_TOTAL_AGENDAMENTO', 'FNC_CALCULAR_COMISSAO_BARBEIRO',
               'PRC_CRIAR_AGENDAMENTO', 'PRC_CONCLUIR_ATENDIMENTO'
           )
       AND object_type IN ('PROCEDURE', 'FUNCTION') AND status = 'VALID';

    SELECT COUNT(*) INTO v_triggers FROM USER_OBJECTS
     WHERE object_name IN ('TRG_AUDITORIA_AGENDAMENTO', 'TRG_AUDITORIA_PAGAMENTO')
       AND object_type = 'TRIGGER' AND status = 'VALID';

    SELECT COUNT(*) INTO v_pkg FROM USER_OBJECTS
     WHERE object_name = 'PKG_BARBEARIA'
       AND object_type IN ('PACKAGE', 'PACKAGE BODY') AND status = 'VALID';

    SELECT COUNT(*) INTO v_erros FROM USER_ERRORS
     WHERE name IN (
               'FNC_CALCULAR_TOTAL_AGENDAMENTO', 'FNC_CALCULAR_COMISSAO_BARBEIRO',
               'PRC_CRIAR_AGENDAMENTO', 'PRC_CONCLUIR_ATENDIMENTO',
               'TRG_AUDITORIA_AGENDAMENTO', 'TRG_AUDITORIA_PAGAMENTO',
               'PKG_BARBEARIA', 'VW_AGENDA_DO_DIA', 'VW_FATURAMENTO_MENSAL_BARBEIRO'
           )
       AND attribute = 'ERROR';

    IF v_tabelas <> 8 OR v_views <> 2 OR v_rotinas <> 4 OR v_triggers <> 2 OR v_pkg <> 2 OR v_erros <> 0 THEN
        RAISE_APPLICATION_ERROR(
            -20801,
            'Catalogo incompleto ou invalido: tabelas=' || v_tabelas ||
            ', views=' || v_views || ', rotinas=' || v_rotinas ||
            ', triggers=' || v_triggers || ', pkg=' || v_pkg || ', erros=' || v_erros
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'Verificacao Oracle OK: 8 tabelas, 2 views, 4 rotinas, 2 triggers e PKG_BARBEARIA (spec+body) VALID; 0 erros.'
    );
END;
/
