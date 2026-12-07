-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- SCRIPT DE SEGURANCA: 10_seguranca.sql (Roles e Privilegios Minimos)
-- Banco de Dados: Oracle Database (19c / 21c / 23ai / 26ai)
-- Descricao:
--   Implementa o principio do menor privilegio com separacao de perfis:
--     1) RL_BARBEARIA_LEITURA: perfil somente leitura (consultas, views e functions)
--     2) RL_BARBEARIA_OPERACAO: perfil operacional da aplicacao (leitura + execucao
--        controlada das procedures/package; sem DROP, ALTER ou DELETE direto em
--        pagamentos/auditoria).
--
-- SEGURANCA DO REPOSITORIO:
--   Nenhuma senha ou credencial esta armazenada neste script.
--   Para criar usuarios reais vinculados as roles em ambiente local/DBA, execute
--   no SQL*Plus/SQLcl passando usuario e senha em tempo de execucao:
--     CREATE USER usr_barbearia_leitura IDENTIFIED BY "&SENHA_LEITURA";
--     GRANT CREATE SESSION, RL_BARBEARIA_LEITURA TO usr_barbearia_leitura;
--     CREATE USER usr_barbearia_app IDENTIFIED BY "&SENHA_APP";
--     GRANT CREATE SESSION, RL_BARBEARIA_OPERACAO TO usr_barbearia_app;
-- ==============================================================================

SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

DECLARE
    PROCEDURE criar_role_se_nao_existe(p_role VARCHAR2) IS
    BEGIN
        EXECUTE IMMEDIATE 'CREATE ROLE ' || p_role;
        DBMS_OUTPUT.PUT_LINE('Role criada: ' || p_role);
    EXCEPTION
        WHEN OTHERS THEN
            IF SQLCODE = -1921 THEN
                DBMS_OUTPUT.PUT_LINE('Role ja existente (reutilizada): ' || p_role);
            ELSE
                RAISE;
            END IF;
    END;

    PROCEDURE conceder(p_sql VARCHAR2) IS
    BEGIN
        EXECUTE IMMEDIATE p_sql;
    END;
BEGIN
    criar_role_se_nao_existe('RL_BARBEARIA_LEITURA');
    criar_role_se_nao_existe('RL_BARBEARIA_OPERACAO');

    -- --------------------------------------------------------------------------
    -- PERFIL 1: RL_BARBEARIA_LEITURA (Apenas consulta e funcoes somente leitura)
    -- --------------------------------------------------------------------------
    conceder('GRANT SELECT ON TB_CLIENTE           TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_BARBEIRO          TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_CATEGORIA_SERVICO TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_SERVICO           TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_AGENDAMENTO       TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_ITEM_AGENDAMENTO  TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_PAGAMENTO         TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON TB_LOG_AUDITORIA     TO RL_BARBEARIA_LEITURA');

    conceder('GRANT SELECT ON VW_AGENDA_DO_DIA               TO RL_BARBEARIA_LEITURA');
    conceder('GRANT SELECT ON VW_FATURAMENTO_MENSAL_BARBEIRO TO RL_BARBEARIA_LEITURA');

    conceder('GRANT EXECUTE ON FNC_CALCULAR_TOTAL_AGENDAMENTO TO RL_BARBEARIA_LEITURA');
    conceder('GRANT EXECUTE ON FNC_CALCULAR_COMISSAO_BARBEIRO TO RL_BARBEARIA_LEITURA');

    -- --------------------------------------------------------------------------
    -- PERFIL 2: RL_BARBEARIA_OPERACAO (Leitura + execucao da API PL/SQL)
    -- Nao concede DROP, ALTER nem DELETE direto em TB_PAGAMENTO/TB_LOG_AUDITORIA.
    -- --------------------------------------------------------------------------
    conceder('GRANT RL_BARBEARIA_LEITURA TO RL_BARBEARIA_OPERACAO');

    conceder('GRANT INSERT, UPDATE ON TB_CLIENTE           TO RL_BARBEARIA_OPERACAO');
    conceder('GRANT INSERT, UPDATE ON TB_BARBEIRO          TO RL_BARBEARIA_OPERACAO');
    conceder('GRANT INSERT, UPDATE ON TB_CATEGORIA_SERVICO TO RL_BARBEARIA_OPERACAO');
    conceder('GRANT INSERT, UPDATE ON TB_SERVICO           TO RL_BARBEARIA_OPERACAO');

    conceder('GRANT EXECUTE ON PRC_CRIAR_AGENDAMENTO    TO RL_BARBEARIA_OPERACAO');
    conceder('GRANT EXECUTE ON PRC_CONCLUIR_ATENDIMENTO TO RL_BARBEARIA_OPERACAO');
    conceder('GRANT EXECUTE ON PKG_BARBEARIA            TO RL_BARBEARIA_OPERACAO');

    DBMS_OUTPUT.PUT_LINE('Privilegios minimos aplicados com sucesso as roles RL_BARBEARIA_LEITURA e RL_BARBEARIA_OPERACAO.');
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE = -1031 THEN
            DBMS_OUTPUT.PUT_LINE('AVISO (ORA-01031): o usuario atual nao possui privilegio CREATE ROLE neste servidor (ex.: FreeSQL).');
            DBMS_OUTPUT.PUT_LINE('Em Oracle local/DBA, execute este script conectado com privilegio CREATE ROLE ou como administrador do PDB.');
        ELSE
            RAISE;
        END IF;
END;
/
