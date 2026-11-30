SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
VARIABLE cp2_barbeiro NUMBER
VARIABLE cp2_cliente NUMBER
VARIABLE cp2_servico NUMBER
VARIABLE cp2_agendamento NUMBER
BEGIN
    IF DBMS_TRANSACTION.LOCAL_TRANSACTION_ID(FALSE) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20802,'Sessao A deve iniciar sem transacao pendente.');
    END IF;
    SELECT id_cliente INTO :cp2_cliente FROM TB_CLIENTE WHERE email='cliente01@cp2.example.invalid';
    SELECT id_servico INTO :cp2_servico FROM TB_SERVICO WHERE nome='Corte tradicional';
    INSERT INTO TB_BARBEIRO(nome,telefone) VALUES('Profissional concorrencia CP2','CONCORRENCIA-CP2')
    RETURNING id_barbeiro INTO :cp2_barbeiro;
    COMMIT; -- Torna o profissional exclusivo visivel para B.
    PRC_CRIAR_AGENDAMENTO(:cp2_cliente,:cp2_barbeiro,DATE '2026-12-02'+9/24,
                         SYS.ODCINUMBERLIST(:cp2_servico),:cp2_agendamento);
    DBMS_OUTPUT.PUT_LINE('Copie para B os IDs abaixo; A ainda NAO confirmou a reserva.');
    DBMS_OUTPUT.PUT_LINE('Cliente=' || :cp2_cliente || '; barbeiro=' || :cp2_barbeiro || '; servico=' || :cp2_servico);
    DBMS_OUTPUT.PUT_LINE('Agendamento pendente em A=' || :cp2_agendamento);
END;
/
PROMPT Agora execute B em OUTRA conexao; a chamada deve aguardar.
PROMPT Depois execute manualmente COMMIT nesta sessao A: B deve receber -20001.
PROMPT Variante: com nova execucao de A/B, ROLLBACK em A permite sucesso em B.
PROMPT Consulte a limpeza por ID em docs/checkpoint2.md. Nao feche A antes de copiar o ID do barbeiro.
