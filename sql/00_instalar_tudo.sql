-- ==============================================================================
-- PROJETO FINAL: Sistema de Barbearia (ARQDBA2 - IFSP Araraquara)
-- INSTALADOR COMPLETO: 00_instalar_tudo.sql
-- Executa todos os scripts do zero na ordem oficial do projeto.
-- ATENCAO: 01_ddl.sql remove as 8 tabelas e dados preexistentes no esquema.
-- ==============================================================================

SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

PROMPT [1/6] Executando DDL (01_ddl.sql)...
@@01_ddl.sql

PROMPT [2/6] Carregando massa de dados inicial (02_dados.sql)...
@@02_dados.sql

PROMPT [3/6] Criando Views e executando consultas analiticas (03_consultas_views.sql)...
@@03_consultas_views.sql

PROMPT [4/6] Compilando Package, Functions, Procedures e Triggers (04_plsql.sql)...
@@04_plsql.sql

PROMPT [5/6] Aplicando Roles e privilegios minimos (10_seguranca.sql)...
@@10_seguranca.sql

PROMPT [6/6] Verificando integridade dos objetos no catalogo Oracle (07_verificar_objetos.sql)...
@@07_verificar_objetos.sql

PROMPT Instalacao completa finalizada com sucesso!
PROMPT Opcional: execute @@05_testes_plsql.sql e @@11_testes_entrega_final.sql para rodar toda a suite de testes.
