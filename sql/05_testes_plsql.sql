SET SERVEROUTPUT ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

-- Duas constraints e um indice temporarios injetam erros reais sem mudar a API:
--   CK_CP2_TESTE_ITEM: segundo item falha depois de inserir cabecalho/primeiro item;
--   CK_CP2_TESTE_STATUS: UPDATE falha depois de inserir pagamento;
--   UK_CP2_TESTE_OBS: indice unico somente para a observacao sentinela do teste.
-- DDL confirma transacoes implicitamente. Por isso esses objetos sao criados
-- ANTES dos fixtures e removidos APOS ROLLBACK (inclusive em erro).
-- Nao existe trigger, parametro de falha ou dado persistente de teste.
DECLARE
    v_cliente NUMBER;
    v_b1 NUMBER;
    v_b2 NUMBER;
    v_b_inativo NUMBER;
    v_categoria NUMBER;
    v_s1 NUMBER;
    v_s2 NUMBER;
    v_s_inativo NUMBER;
    v_s_falha NUMBER;
    v_principal NUMBER;
    v_cancelado NUMBER;
    v_sem_itens NUMBER;
    v_ja_pago NUMBER;
    v_falha NUMBER;
    v_id NUMBER;
    v_inexistente NUMBER;
    v_pago NUMBER;
    v_num NUMBER;
    v_total NUMBER;
    v_fim DATE;
    v_status TB_AGENDAMENTO.status%TYPE;
    v_texto TB_CLIENTE.nome%TYPE;
    v_lista_nula SYS.ODCINUMBERLIST;
    v_testes PLS_INTEGER := 0;
    v_ck_item BOOLEAN := FALSE;
    v_ck_status BOOLEAN := FALSE;
    v_uk_obs BOOLEAN := FALSE;
    v_fixtures BOOLEAN := FALSE;
    c_inicio CONSTANT DATE := DATE '2026-12-01' + 9/24;

    PROCEDURE verificar(p_condicao BOOLEAN, p_mensagem VARCHAR2) IS
    BEGIN
        IF p_condicao IS NULL OR NOT p_condicao THEN
            RAISE_APPLICATION_ERROR(-20800, 'FALHOU: ' || p_mensagem);
        END IF;
        v_testes := v_testes + 1;
        DBMS_OUTPUT.PUT_LINE('OK ' || v_testes || ': ' || p_mensagem);
    END;

    FUNCTION contagens RETURN VARCHAR2 IS
        v_a NUMBER; v_i NUMBER; v_p NUMBER; v_l NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_a FROM TB_AGENDAMENTO;
        SELECT COUNT(*) INTO v_i FROM TB_ITEM_AGENDAMENTO;
        SELECT COUNT(*) INTO v_p FROM TB_PAGAMENTO;
        SELECT COUNT(*) INTO v_l FROM TB_LOG_AUDITORIA;
        RETURN v_a || '/' || v_i || '/' || v_p || '/' || v_l;
    END;

    PROCEDURE erro_criar(p_nome VARCHAR2, p_codigo NUMBER, p_cliente NUMBER,
                         p_barbeiro NUMBER, p_inicio DATE, p_servicos SYS.ODCINUMBERLIST,
                         p_obs VARCHAR2 DEFAULT NULL) IS
        v_antes VARCHAR2(200) := contagens();
        v_codigo NUMBER := 0;
        v_saida NUMBER;
    BEGIN
        BEGIN
            PRC_CRIAR_AGENDAMENTO(p_cliente, p_barbeiro, p_inicio, p_servicos, v_saida, p_obs);
        EXCEPTION
            WHEN OTHERS THEN v_codigo := SQLCODE;
        END;
        verificar(v_codigo = p_codigo, p_nome || ': SQLCODE esperado ' || p_codigo || ', recebido ' || v_codigo);
        verificar(contagens() = v_antes, p_nome || ': sem cabecalho, itens ou pagamentos parciais');
    END;

    PROCEDURE erro_concluir(p_nome VARCHAR2, p_codigo NUMBER, p_id NUMBER,
                            p_desconto NUMBER, p_forma VARCHAR2) IS
        v_antes VARCHAR2(200) := contagens();
        v_status_antes TB_AGENDAMENTO.status%TYPE;
        v_status_depois TB_AGENDAMENTO.status%TYPE;
        v_codigo NUMBER := 0;
        v_saida NUMBER;
    BEGIN
        -- MAX permite verificar tambem ID nulo/inexistente, sem gerar NO_DATA_FOUND aqui.
        SELECT MAX(status) INTO v_status_antes FROM TB_AGENDAMENTO WHERE id_agendamento = p_id;
        BEGIN
            PRC_CONCLUIR_ATENDIMENTO(p_id, p_desconto, p_forma, v_saida);
        EXCEPTION
            WHEN OTHERS THEN v_codigo := SQLCODE;
        END;
        verificar(v_codigo = p_codigo, p_nome || ': SQLCODE esperado ' || p_codigo || ', recebido ' || v_codigo);
        SELECT MAX(status) INTO v_status_depois FROM TB_AGENDAMENTO WHERE id_agendamento = p_id;
        verificar(contagens() = v_antes AND NVL(v_status_antes, '#') = NVL(v_status_depois, '#'),
                  p_nome || ': pagamentos e estado anterior preservados');
    END;

    PROCEDURE erro_total(p_nome VARCHAR2, p_codigo NUMBER, p_id NUMBER) IS
        v_codigo NUMBER := 0;
        v_saida NUMBER;
    BEGIN
        BEGIN
            v_saida := FNC_CALCULAR_TOTAL_AGENDAMENTO(p_id);
        EXCEPTION
            WHEN OTHERS THEN v_codigo := SQLCODE;
        END;
        verificar(v_codigo = p_codigo, p_nome || ': SQLCODE esperado ' || p_codigo || ', recebido ' || v_codigo);
    END;

    PROCEDURE remover_objetos_teste IS
    BEGIN
        IF v_uk_obs THEN
            EXECUTE IMMEDIATE 'DROP INDEX UK_CP2_TESTE_OBS';
            v_uk_obs := FALSE;
        END IF;
        IF v_ck_status THEN
            EXECUTE IMMEDIATE 'ALTER TABLE TB_AGENDAMENTO DROP CONSTRAINT CK_CP2_TESTE_STATUS';
            v_ck_status := FALSE;
        END IF;
        IF v_ck_item THEN
            EXECUTE IMMEDIATE 'ALTER TABLE TB_ITEM_AGENDAMENTO DROP CONSTRAINT CK_CP2_TESTE_ITEM';
            v_ck_item := FALSE;
        END IF;
    END;
BEGIN
    IF DBMS_TRANSACTION.LOCAL_TRANSACTION_ID(FALSE) IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20802, 'Testes exigem sessao sem transacao pendente.');
    END IF;
    EXECUTE IMMEDIATE 'ALTER TABLE TB_ITEM_AGENDAMENTO ADD CONSTRAINT CK_CP2_TESTE_ITEM CHECK (preco_cobrado <> 9876.54)';
    v_ck_item := TRUE;
    EXECUTE IMMEDIATE 'ALTER TABLE TB_AGENDAMENTO ADD CONSTRAINT CK_CP2_TESTE_STATUS CHECK (observacoes <> ''CP2_TESTE_FALHA_CONCLUSAO'' OR status <> ''CONCLUIDO'')';
    v_ck_status := TRUE;
    -- As observacoes comuns (inclusive repetidas na carga) nao entram no indice.
    EXECUTE IMMEDIATE 'CREATE UNIQUE INDEX UK_CP2_TESTE_OBS ON TB_AGENDAMENTO (CASE WHEN observacoes = ''CP2_TESTE_DUP'' THEN observacoes END)';
    v_uk_obs := TRUE;
    SAVEPOINT sp_cp2_suite;
    v_fixtures := TRUE;

    INSERT INTO TB_CLIENTE (nome, telefone, email)
    VALUES ('Cliente temporario CP2', 'T' || SUBSTR(RAWTOHEX(SYS_GUID()),1,19),
            RAWTOHEX(SYS_GUID()) || '@teste.invalid') RETURNING id_cliente INTO v_cliente;
    INSERT INTO TB_BARBEIRO (nome, telefone) VALUES ('Barbeiro teste A', 'T-A') RETURNING id_barbeiro INTO v_b1;
    INSERT INTO TB_BARBEIRO (nome, telefone) VALUES ('Barbeiro teste B', 'T-B') RETURNING id_barbeiro INTO v_b2;
    INSERT INTO TB_BARBEIRO (nome, telefone, ativo) VALUES ('Barbeiro teste inativo', 'T-N', 'N')
    RETURNING id_barbeiro INTO v_b_inativo;
    INSERT INTO TB_CATEGORIA_SERVICO (nome) VALUES ('T-' || RAWTOHEX(SYS_GUID()))
    RETURNING id_categoria INTO v_categoria;
    INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos)
    VALUES (v_categoria, 'T1-' || RAWTOHEX(SYS_GUID()), 40, 30) RETURNING id_servico INTO v_s1;
    INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos)
    VALUES (v_categoria, 'T2-' || RAWTOHEX(SYS_GUID()), 30, 20) RETURNING id_servico INTO v_s2;
    INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos, ativo)
    VALUES (v_categoria, 'TN-' || RAWTOHEX(SYS_GUID()), 20, 10, 'N') RETURNING id_servico INTO v_s_inativo;
    INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos)
    VALUES (v_categoria, 'TF-' || RAWTOHEX(SYS_GUID()), 9876.54, 10) RETURNING id_servico INTO v_s_falha;
    SELECT GREATEST((SELECT NVL(MAX(id_cliente),0) FROM TB_CLIENTE),
                    (SELECT NVL(MAX(id_barbeiro),0) FROM TB_BARBEIRO),
                    (SELECT NVL(MAX(id_servico),0) FROM TB_SERVICO),
                    (SELECT NVL(MAX(id_agendamento),0) FROM TB_AGENDAMENTO)) + 1000000
      INTO v_inexistente FROM DUAL;

    -- T01: sucesso, duracao em DATE, itens e preco historico.
    PRC_CRIAR_AGENDAMENTO(v_cliente, v_b1, c_inicio, SYS.ODCINUMBERLIST(v_s1,v_s2), v_principal);
    SELECT data_hora_fim, status INTO v_fim, v_status FROM TB_AGENDAMENTO WHERE id_agendamento = v_principal;
    verificar(v_fim = c_inicio + 50/1440 AND v_status = 'AGENDADO', 'T01: termino em 50 minutos e status AGENDADO');
    SELECT COUNT(*), SUM(preco_cobrado) INTO v_num, v_total FROM TB_ITEM_AGENDAMENTO WHERE id_agendamento = v_principal;
    verificar(v_num = 2 AND v_total = 70, 'T01: dois itens e soma 70');
    SELECT preco_cobrado INTO v_num FROM TB_ITEM_AGENDAMENTO WHERE id_agendamento = v_principal AND id_servico = v_s1;
    verificar(v_num = 40, 'T01: preco do primeiro item congelado em 40');
    UPDATE TB_SERVICO SET preco = 99 WHERE id_servico = v_s1;
    verificar(FNC_CALCULAR_TOTAL_AGENDAMENTO(v_principal) = 70, 'T01: total historico permanece 70 apos reajuste');
    UPDATE TB_SERVICO SET preco = 40 WHERE id_servico = v_s1;

    -- T02: excecao de usuario e fronteiras dos intervalos.
    erro_criar('T02 parcial pela esquerda', -20001, v_cliente,v_b1,c_inicio-20/1440,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T02 parcial pela direita', -20001, v_cliente,v_b1,c_inicio+40/1440,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T02 contido', -20001, v_cliente,v_b1,c_inicio+10/1440,SYS.ODCINUMBERLIST(v_s2));
    erro_criar('T02 contem existente', -20001, v_cliente,v_b1,c_inicio-5/1440,SYS.ODCINUMBERLIST(v_s1,v_s2,v_s_falha));
    erro_criar('T02 igual', -20001, v_cliente,v_b1,c_inicio,SYS.ODCINUMBERLIST(v_s1,v_s2));
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b1,c_inicio-30/1440,SYS.ODCINUMBERLIST(v_s1),v_id);
    SELECT data_hora_fim INTO v_fim FROM TB_AGENDAMENTO WHERE id_agendamento = v_id;
    verificar(v_fim = c_inicio, 'T03: intervalo adjacente anterior permitido');
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b1,c_inicio+50/1440,SYS.ODCINUMBERLIST(v_s1),v_id);
    SELECT data_hora_inicio INTO v_fim FROM TB_AGENDAMENTO WHERE id_agendamento = v_id;
    verificar(v_fim = c_inicio+50/1440, 'T03: intervalo adjacente posterior permitido');
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b2,c_inicio,SYS.ODCINUMBERLIST(v_s1),v_id);
    SELECT id_barbeiro INTO v_num FROM TB_AGENDAMENTO WHERE id_agendamento = v_id;
    verificar(v_num = v_b2, 'T03: outro barbeiro no mesmo horario permitido');
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b1,c_inicio+3/24,SYS.ODCINUMBERLIST(v_s1),v_cancelado);
    UPDATE TB_AGENDAMENTO SET status = 'CANCELADO' WHERE id_agendamento = v_cancelado;
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b1,c_inicio+3/24,SYS.ODCINUMBERLIST(v_s1),v_id);
    SELECT COUNT(*) INTO v_num FROM TB_AGENDAMENTO
     WHERE id_barbeiro=v_b1 AND data_hora_inicio=c_inicio+3/24;
    verificar(v_num=2, 'T03: reserva cancelada nao bloqueia nova reserva');

    -- T04: validacoes de entrada e NO_DATA_FOUND real nas buscas por PK.
    erro_criar('T04 cliente inexistente',-20003,v_inexistente,v_b1,c_inicio,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T04 barbeiro inexistente',-20004,v_cliente,v_inexistente,c_inicio,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T04 servico inexistente',-20008,v_cliente,v_b1,c_inicio,SYS.ODCINUMBERLIST(v_inexistente));
    erro_criar('T04 barbeiro inativo',-20005,v_cliente,v_b_inativo,c_inicio,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T04 servico inativo',-20009,v_cliente,v_b1,c_inicio,SYS.ODCINUMBERLIST(v_s_inativo));
    erro_criar('T04 colecao nula',-20006,v_cliente,v_b1,c_inicio,v_lista_nula);
    erro_criar('T04 colecao vazia',-20006,v_cliente,v_b1,c_inicio,SYS.ODCINUMBERLIST());
    erro_criar('T04 elemento nulo',-20007,v_cliente,v_b1,c_inicio,SYS.ODCINUMBERLIST(NULL));
    erro_criar('T04 servico repetido',-20010,v_cliente,v_b1,c_inicio,SYS.ODCINUMBERLIST(v_s1,v_s1));
    erro_criar('T04 cliente nulo',-20002,NULL,v_b1,c_inicio,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T04 barbeiro nulo',-20002,v_cliente,NULL,c_inicio,SYS.ODCINUMBERLIST(v_s1));
    erro_criar('T04 inicio nulo',-20002,v_cliente,v_b1,NULL,SYS.ODCINUMBERLIST(v_s1));

    INSERT INTO TB_AGENDAMENTO(id_cliente,id_barbeiro,data_hora_inicio,data_hora_fim)
    VALUES(v_cliente,v_b2,c_inicio+1,c_inicio+1+30/1440) RETURNING id_agendamento INTO v_sem_itens;
    erro_total('T05 funcao inexistente',-20011,v_inexistente);
    erro_total('T05 funcao sem itens',-20012,v_sem_itens);
    erro_total('T05 funcao ID nulo',-20002,NULL);

    -- T06: falhas financeiras nao podem alterar o estado nem criar pagamento.
    erro_concluir('T06 desconto negativo',-20015,v_principal,-1,'PIX');
    erro_concluir('T06 desconto igual',-20015,v_principal,70,'PIX');
    erro_concluir('T06 desconto maior',-20015,v_principal,71,'PIX');
    erro_concluir('T06 desconto nulo',-20015,v_principal,NULL,'PIX');
    erro_concluir('T06 arredondamento zera liquido',-20015,v_principal,69.999,'PIX');
    erro_concluir('T06 forma invalida',-20016,v_principal,0,'BOLETO');
    erro_concluir('T06 forma nula',-20016,v_principal,0,NULL);
    erro_concluir('T06 forma so espacos',-20016,v_principal,0,'   ');
    erro_concluir('T06 ID nulo',-20002,NULL,0,'PIX');
    erro_concluir('T06 inexistente',-20011,v_inexistente,0,'PIX');
    erro_concluir('T06 sem itens',-20012,v_sem_itens,0,'PIX');
    erro_concluir('T06 cancelado',-20013,v_cancelado,0,'PIX');
    PRC_CONCLUIR_ATENDIMENTO(v_principal,5.125,'  pix  ',v_pago);
    verificar(v_pago=64.87, 'T07: desconto 5.125 arredondado para 5.13; OUT 64.87');
    SELECT COUNT(*) INTO v_num FROM TB_PAGAMENTO
     WHERE id_agendamento=v_principal AND valor_bruto=70 AND valor_desconto=5.13
       AND valor_pago=64.87 AND valor_pago=valor_bruto-valor_desconto AND forma_pagamento='PIX';
    verificar(v_num=1, 'T07: pagamento e valores persistidos corretos');
    SELECT status INTO v_status FROM TB_AGENDAMENTO WHERE id_agendamento=v_principal;
    verificar(v_status='CONCLUIDO', 'T07: atendimento concluido');
    erro_concluir('T07 concluir novamente',-20013,v_principal,0,'PIX');

    -- Todas as demais formas e EM_ANDAMENTO devem funcionar.
    FOR i IN 1 .. 3 LOOP
        PRC_CRIAR_AGENDAMENTO(v_cliente,v_b2,c_inicio+2+i,SYS.ODCINUMBERLIST(v_s1),v_id);
        UPDATE TB_AGENDAMENTO SET status='EM_ANDAMENTO' WHERE id_agendamento=v_id;
        PRC_CONCLUIR_ATENDIMENTO(v_id,0,
            CASE i WHEN 1 THEN 'DINHEIRO' WHEN 2 THEN 'CARTAO_DEBITO' ELSE 'CARTAO_CREDITO' END,v_pago);
        SELECT COUNT(*) INTO v_num FROM TB_PAGAMENTO p JOIN TB_AGENDAMENTO a
          ON a.id_agendamento=p.id_agendamento
         WHERE a.id_agendamento=v_id AND a.status='CONCLUIDO' AND p.valor_pago=40
           AND p.forma_pagamento=CASE i WHEN 1 THEN 'DINHEIRO' WHEN 2 THEN 'CARTAO_DEBITO' ELSE 'CARTAO_CREDITO' END;
        verificar(v_pago=40 AND v_num=1, 'T07: forma de pagamento alternativa ' || i || ' e EM_ANDAMENTO');
    END LOOP;

    -- Estado inconsistente construido somente no fixture para exercitar a defesa.
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b2,c_inicio+7,SYS.ODCINUMBERLIST(v_s1),v_ja_pago);
    INSERT INTO TB_PAGAMENTO(id_agendamento,valor_bruto,valor_desconto,valor_pago,forma_pagamento)
    VALUES(v_ja_pago,40,0,40,'PIX');
    erro_concluir('T08 ja pago ainda AGENDADO',-20014,v_ja_pago,0,'PIX');

    -- T09: DUP_VAL_ON_INDEX real dentro da API, via indice unico temporario.
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b2,c_inicio+8,SYS.ODCINUMBERLIST(v_s1),v_id,'CP2_TESTE_DUP');
    erro_criar('T09 DUP_VAL_ON_INDEX',-20017,v_cliente,v_b2,c_inicio+9,SYS.ODCINUMBERLIST(v_s1),'CP2_TESTE_DUP');

    -- T10: erro depois do cabecalho E primeiro item; ROLLBACK TO deve retirar ambos.
    UPDATE TB_CLIENTE SET nome='Alteracao anterior do chamador' WHERE id_cliente=v_cliente;
    erro_criar('T10 falha no segundo item',-2290,v_cliente,v_b2,c_inicio+10,SYS.ODCINUMBERLIST(v_s1,v_s_falha));
    SELECT nome INTO v_texto FROM TB_CLIENTE WHERE id_cliente=v_cliente;
    verificar(v_texto='Alteracao anterior do chamador', 'T10: rollback local preserva alteracao anterior do chamador');
    PRC_CRIAR_AGENDAMENTO(v_cliente,v_b2,c_inicio+11,SYS.ODCINUMBERLIST(v_s1),v_falha,'CP2_TESTE_FALHA_CONCLUSAO');
    erro_concluir('T10 falha depois do INSERT pagamento',-2290,v_falha,0,'PIX');
    SELECT COUNT(*) INTO v_num FROM TB_PAGAMENTO WHERE id_agendamento=v_falha;
    verificar(v_num=0, 'T10: nenhum pagamento ficou apos falha do UPDATE');
    SELECT nome INTO v_texto FROM TB_CLIENTE WHERE id_cliente=v_cliente;
    verificar(v_texto='Alteracao anterior do chamador', 'T10: concluir tambem preserva trabalho anterior');

    ROLLBACK TO sp_cp2_suite;
    SELECT COUNT(*) INTO v_num FROM TB_CLIENTE WHERE id_cliente=v_cliente;
    verificar(v_num=0, 'T11: rollback do chamador remove fixtures');
    SELECT COUNT(*) INTO v_num FROM TB_AGENDAMENTO WHERE id_barbeiro IN (v_b1,v_b2,v_b_inativo);
    verificar(v_num=0, 'T11: rollback remove todos os agendamentos de teste');
    SELECT COUNT(*) INTO v_num FROM TB_PAGAMENTO WHERE id_agendamento=v_principal;
    verificar(v_num=0, 'T11: rollback do chamador desfaz tambem uma conclusao bem-sucedida');
    v_fixtures := FALSE;
    remover_objetos_teste;
    DBMS_OUTPUT.PUT_LINE('SUCESSO: ' || v_testes || ' verificacoes; fixtures desfeitos e objetos de teste removidos.');
EXCEPTION
    WHEN OTHERS THEN
        IF v_fixtures THEN
            ROLLBACK TO sp_cp2_suite;
        END IF;
        remover_objetos_teste;
        RAISE;
END;
/
