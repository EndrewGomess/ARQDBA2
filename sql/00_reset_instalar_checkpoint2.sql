SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
PROMPT INSTALACAO / RESET ACADEMICO CP2: remove todos os dados das oito tabelas.
PROMPT Use exclusivamente o esquema dedicado de testes. Consulte docs/checkpoint2.md.
@@01_ddl.sql
@@02_dados.sql
@@03_consultas_views.sql
@@04_plsql.sql
@@07_verificar_objetos.sql
PROMPT Instalacao concluida. Execute 05_testes_plsql.sql e 06_demo_checkpoint2.sql separadamente.
