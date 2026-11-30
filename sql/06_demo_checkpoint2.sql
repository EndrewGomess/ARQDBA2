SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

-- Cria barbeiro exclusivo via RETURNING (nome/telefone nao sao UNIQUE).
-- Confirma o fluxo com COMMIT; ao final remove somente os registros desta demo.
DECLARE
    v_cliente TB_CLIENTE.id_cliente%TYPE;
    v_barbeiro TB_BARBEIRO.id_barbeiro%TYPE;
    v_s1 TB_SERVICO.id_servico%TYPE;
    v_s2 TB_SERVICO.id_servico%TYPE;
    v_agendamento TB_AGENDAMENTO.id_agendamento%TYPE;
    v_saida TB_AGENDAMENTO.id_agendamento%TYPE;
    v_pago TB_PAGAMENTO.valor_pago%TYPE;
    v_codigo NUMBER;
    v_quantidade NUMBER;
    v_iniciou BOOLEAN := FALSE;
    c_inicio CONSTANT DATE := DATE '2026-11-30' + 16/24;
    PROCEDURE conferir(p_condicao BOOLEAN, p_texto VARCHAR2) IS
    BEGIN
        IF p_condicao IS NULL OR NOT p_condicao THEN
            RAISE_APPLICATION_ERROR(-20800, 'Demo divergente: ' || p_texto);
        END IF;
    END;
BEGIN
    IF DBMS_TRANSACTION.LOCAL_TRANSACTION_ID(FALSE) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20802, 'Abra uma sessao sem transacao pendente para a demo.');
    END IF;
    SELECT id_cliente INTO v_cliente FROM TB_CLIENTE WHERE email='cliente01@cp2.example.invalid';
    SELECT id_servico INTO v_s1 FROM TB_SERVICO WHERE nome='Corte tradicional';
    SELECT id_servico INTO v_s2 FROM TB_SERVICO WHERE nome='Barba completa';
    INSERT INTO TB_BARBEIRO(nome, telefone) VALUES('Profissional temporario demo CP2','DEMO-CP2')
    RETURNING id_barbeiro INTO v_barbeiro;
    v_iniciou := TRUE;
    DBMS_OUTPUT.PUT_LINE('1. Cadastros identificados por UNIQUE ou RETURNING:');
    DBMS_OUTPUT.PUT_LINE('Cliente ID=' || v_cliente || '; barbeiro exclusivo ID=' || v_barbeiro);
    FOR s IN (SELECT id_servico,nome,preco,duracao_minutos FROM TB_SERVICO
               WHERE id_servico IN (v_s1,v_s2) ORDER BY nome) LOOP
        DBMS_OUTPUT.PUT_LINE(s.nome || ': R$ ' || s.preco || '; ' || s.duracao_minutos || ' minutos');
    END LOOP;

    PRC_CRIAR_AGENDAMENTO(v_cliente,v_barbeiro,c_inicio,SYS.ODCINUMBERLIST(v_s1,v_s2),
                         v_agendamento,'Demo repetivel CP2');
    COMMIT; -- Confirmacao controlada pelo chamador; libera bloqueio do barbeiro.
    DBMS_OUTPUT.PUT_LINE('2. Agendamento criado e confirmado: ID=' || v_agendamento);
    FOR a IN (SELECT data_hora_inicio,data_hora_fim,status FROM TB_AGENDAMENTO
               WHERE id_agendamento=v_agendamento) LOOP
        DBMS_OUTPUT.PUT_LINE(TO_CHAR(a.data_hora_inicio,'YYYY-MM-DD HH24:MI') || ' ate ' ||
                             TO_CHAR(a.data_hora_fim,'YYYY-MM-DD HH24:MI') || '; ' || a.status);
    END LOOP;
    FOR item IN (SELECT s.nome,i.preco_cobrado FROM TB_ITEM_AGENDAMENTO i
                  JOIN TB_SERVICO s ON s.id_servico=i.id_servico
                 WHERE i.id_agendamento=v_agendamento ORDER BY s.nome) LOOP
        DBMS_OUTPUT.PUT_LINE('Item: ' || item.nome || '; preco congelado R$ ' || item.preco_cobrado);
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('Total consultado no Oracle: R$ ' || FNC_CALCULAR_TOTAL_AGENDAMENTO(v_agendamento));

    v_codigo := 0;
    BEGIN
        PRC_CRIAR_AGENDAMENTO(v_cliente,v_barbeiro,c_inicio+10/1440,
                             SYS.ODCINUMBERLIST(v_s1),v_saida);
    EXCEPTION
        WHEN OTHERS THEN
            v_codigo := SQLCODE;
            IF v_codigo <> -20001 THEN RAISE; END IF;
            DBMS_OUTPUT.PUT_LINE('3. Conflito esperado recebido: ' || SQLERRM);
    END;
    conferir(v_codigo=-20001,'conflito deveria retornar -20001');
    ROLLBACK; -- Chamador encerra a tentativa com falha; preserva o sucesso confirmado.
    SELECT COUNT(*) INTO v_quantidade FROM TB_AGENDAMENTO WHERE id_barbeiro=v_barbeiro;
    conferir(v_quantidade=1,'tentativa conflitante criou registros parciais');
    DBMS_OUTPUT.PUT_LINE('ROLLBACK da tentativa: apenas o agendamento confirmado continua no banco.');

    PRC_CONCLUIR_ATENDIMENTO(v_agendamento,5,' pix ',v_pago);
    COMMIT;
    DBMS_OUTPUT.PUT_LINE('4. Conclusao confirmada; valor pago OUT = R$ ' || v_pago);
    FOR p IN (SELECT a.status,p.valor_bruto,p.valor_desconto,p.valor_pago,p.forma_pagamento
                FROM TB_AGENDAMENTO a JOIN TB_PAGAMENTO p ON p.id_agendamento=a.id_agendamento
               WHERE a.id_agendamento=v_agendamento) LOOP
        DBMS_OUTPUT.PUT_LINE('Status=' || p.status || '; bruto=' || p.valor_bruto ||
            '; desconto=' || p.valor_desconto || '; pago=' || p.valor_pago || '; forma=' || p.forma_pagamento);
    END LOOP;
    SELECT COUNT(*) INTO v_quantidade FROM TB_PAGAMENTO p JOIN TB_AGENDAMENTO a
      ON a.id_agendamento=p.id_agendamento
     WHERE a.id_agendamento=v_agendamento AND a.status='CONCLUIDO'
       AND p.valor_pago=v_pago AND p.valor_pago=p.valor_bruto-p.valor_desconto;
    conferir(v_quantidade=1,'pagamento/status divergentes');

    v_codigo := 0;
    BEGIN
        PRC_CONCLUIR_ATENDIMENTO(v_agendamento,0,'PIX',v_pago);
    EXCEPTION
        WHEN OTHERS THEN
            v_codigo := SQLCODE;
            IF v_codigo <> -20013 THEN RAISE; END IF;
            DBMS_OUTPUT.PUT_LINE('5. Nova conclusao rejeitada como esperado: ' || SQLERRM);
    END;
    conferir(v_codigo=-20013,'segunda conclusao deveria retornar -20013');
    ROLLBACK;
    SELECT COUNT(*) INTO v_quantidade FROM TB_PAGAMENTO WHERE id_agendamento=v_agendamento;
    conferir(v_quantidade=1,'segunda conclusao duplicou ou removeu pagamento');

    -- Limpeza restrita aos IDs obtidos nesta execucao, inclusive itens/pagamento por FK CASCADE.
    DELETE FROM TB_AGENDAMENTO WHERE id_barbeiro=v_barbeiro;
    DELETE FROM TB_BARBEIRO WHERE id_barbeiro=v_barbeiro;
    COMMIT;
    DBMS_OUTPUT.PUT_LINE('6. Limpeza confirmada dos IDs exclusivos da demo; a carga original foi preservada.');
EXCEPTION
    WHEN OTHERS THEN
        IF v_iniciou THEN
            ROLLBACK;
            DELETE FROM TB_AGENDAMENTO WHERE id_barbeiro=v_barbeiro;
            DELETE FROM TB_BARBEIRO WHERE id_barbeiro=v_barbeiro;
            COMMIT;
        END IF;
        RAISE;
END;
/
