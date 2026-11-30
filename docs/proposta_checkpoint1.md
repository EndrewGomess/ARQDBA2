# Checkpoint 1: Proposta de Projeto e Modelagem do Banco de Dados
**Curso:** Tecnologia em Sistemas para Internet (TSI) — IFSP Câmpus Araraquara  
**Disciplina:** ARQDBA2 — Banco de Dados 2  
**Docente:** Profª Renata Maria Porto Vanni  
**Data de Entrega:** 16 de Novembro de 2026  

---

## 1. Identificação da Equipe e Papéis

- **Repositório Oficial no GitHub:** [https://github.com/EndrewGomess/ARQDBA2](https://github.com/EndrewGomess/ARQDBA2)
- **Integrantes e Responsabilidades de Liderança por Etapa:**
  - **Endrew Gomes (Líder do Checkpoint 1):** Proposta do problema, especificação de requisitos, modelagem relacional (Conceitual e Lógica em 3FN) e desenvolvimento do script DDL inicial reexecutável no Oracle Database.
  - **Iago (Líder do Checkpoint 2):** Implementação da carga de dados de teste realistas, programação PL/SQL (Stored Procedures, Functions e cursores), tratamento de exceções com controle transacional e gravação da evidência do protótipo em execução.
  - **Felipe (Líder do Checkpoint 3 / Entrega Final):** Desenvolvimento da aplicação/interface consumindo o banco, relatórios analíticos, script de segurança (usuários/roles), redação do relatório técnico final (com declaração de IA) e liderança na preparação do seminário e defesa oral.

---

## 2. Contextualização do Problema Real e Dores Identificadas

Barbearias e salões masculinos de pequeno e médio porte frequentemente gerenciam seus atendimentos por meio de cadernos físicos ou mensagens descentralizadas em aplicativos de mensagens instantâneas. Esse cenário acarreta problemas operacionais recorrentes:
1. **Choque de Horários (*Double-Booking*):** Marcação de mais de um cliente com o mesmo profissional no mesmo intervalo de tempo.
2. **Falta de Padronização no Tempo e Preço:** Dificuldade em estimar com precisão o encerramento de atendimentos que combinam múltiplos procedimentos (ex: corte de cabelo + barba terapia + sobrancelha).
3. **Cálculo Impreciso de Comissões:** Erros no rateio de valores entre o estabelecimento e os barbeiros autônomos ao final do expediente ou do mês.
4. **Ausência de Histórico de Atendimento:** Perda de informações sobre preferências de clientes e ausência de relatórios consolidados sobre faturamento diário.

---

## 3. Público-Alvo e Usuários da Solução

- **Clientes:** Usuários que buscam agendar horários, visualizar o catálogo de serviços disponíveis e acompanhar seus atendimentos.
- **Barbeiros:** Profissionais autônomos que consultam sua grade diária de atendimentos, alteram status de ordens de serviço (de *Agendado* para *Em Andamento* e *Concluído*) e acompanham o valor de comissões acumuladas.
- **Administrador / Proprietário:** Gestor responsável por definir o catálogo de serviços, cadastrar categorias, gerenciar taxas de comissão, emitir quitações de pagamento e extrair relatórios de rentabilidade.

---

## 4. Escopo do Sistema

O sistema contempla os seguintes módulos funcionais suportados pelo banco de dados:
- **Gestão de Cadastros:** Manutenção de clientes, barbeiros (com controle de comissão percentual e status ativo/inativo) e catálogo categorizado de serviços com preço base e tempo estimado em minutos.
- **Ordens de Serviço e Agendamento:** Reserva de horários impedindo sobreposição para o mesmo barbeiro, com suporte a múltiplos serviços em uma mesma visita através de tabela associativa.
- **Módulo Financeiro e Quitação:** Registro atômico do faturamento atrelado ao agendamento concluído, contemplando descontos, formas de pagamento (Pix, Cartão de Débito/Crédito, Dinheiro) e data de liquidação.
- **Trilha de Auditoria:** Histórico estruturado de alterações críticas no banco para garantia de conformidade e integridade.

---

## 5. Modelagem do Banco de Dados (DER)

O banco de dados foi concebido e modelado utilizando a sintaxe **DBML (Database Markup Language)** integrada ao **dbdiagram.io**, contando com 8 tabelas relacionais em **Terceira Forma Normal (3FN)**:

```
[TB_CLIENTE] 1 ──── < N [TB_AGENDAMENTO] N > ──── 1 [TB_BARBEIRO]
                                │
                                │ 1
                                │
                                ▼ N
                     [TB_ITEM_AGENDAMENTO] N > ──── 1 [TB_SERVICO] N > ──── 1 [TB_CATEGORIA_SERVICO]
                                │
                                │ 1 (1:1 com status concluído)
                                ▼
                        [TB_PAGAMENTO]
```

**Nota da revisão técnica CP2:** o pagamento referencia diretamente `TB_AGENDAMENTO` (0..1), conforme o DDL e o DER; a disposição vertical do desenho acima não representa uma FK para itens. A declaração de IA abaixo é o registro original do CP1. O [acompanhamento do CP2](checkpoint2.md) registra separadamente as validações ainda pendentes.

### Justificativa de Conformidade com a 3FN:
- **1FN:** Valores estritamente atômicos; inexistência de colunas multivaloradas ou grupos repetitivos. Múltiplos serviços são normalizados via `TB_ITEM_AGENDAMENTO`.
- **2FN:** Todas as tabelas possuem chaves primárias numéricas geradas por identidade (`IDENTITY`), e todos os atributos dependem plenamente de sua respectiva chave primária, sem dependências parciais.
- **3FN:** Não existem atributos com dependência transitiva de outros atributos não-chave. `TB_CATEGORIA_SERVICO` desacopla descrições de categorias da tabela `TB_SERVICO`, e `TB_ITEM_AGENDAMENTO.preco_cobrado` congela o valor financeiro do momento do atendimento, protegendo o histórico contra reajustes cadastrais.

---

## 6. Implementação do Script DDL no Oracle (`01_ddl.sql`)

O script DDL do projeto encontra-se em `sql/01_ddl.sql` e possui as seguintes características técnicas:
1. **Reexecutabilidade:** Bloco PL/SQL inicial que efetua a exclusão condicional de tabelas pré-existentes com `CASCADE CONSTRAINTS PURGE`.
2. **Restrições de Integridade:**
   - Chaves Primárias (`PRIMARY KEY`) em todas as entidades.
   - Chaves Estrangeiras (`FOREIGN KEY`) com integridade referencial e exclusão em cascata onde pertinente (`ON DELETE CASCADE`).
   - Unicidade (`UNIQUE`) para telefones, e-mails e CPFs dos clientes e nomes de serviços/categorias. Nome e telefone de barbeiro não possuem UNIQUE.
   - Restrições de Checagem (`CHECK`) validando percentuais (0 a 100), flags binárias (`S`/`N`), consistência cronológica (`data_hora_fim > data_hora_inicio`) e valores monetários positivos.
3. **Índices Secundários de Performance:** Índices criados para otimizar pesquisas de conflito de agenda por barbeiro e relatórios de fluxo financeiro.
4. **Metadados:** Documentação embarcada no catálogo de dados do Oracle por meio de instruções `COMMENT ON TABLE` e `COMMENT ON COLUMN`.

---

## 7. Links e Acesso

- **Repositório Git:** [https://github.com/EndrewGomess/ARQDBA2](https://github.com/EndrewGomess/ARQDBA2)
- **Código DBML (dbdiagram.io):** [docs/der/barbearia.dbml](der/barbearia.dbml)
- **Script DDL Oracle:** [sql/01_ddl.sql](../sql/01_ddl.sql)
- **Documentação do DER:** [docs/der/README.md](der/README.md)

---

## 8. Declaração de Uso de Ferramentas de Inteligência Artificial

Em estrita conformidade com as diretrizes do edital da disciplina ARQDBA2 (*"Uso de IA: permitido como apoio, desde que declarado (ferramenta e finalidade) no relatório"*), a equipe declara o seguinte:

- **Ferramenta Utilizada:** Antigravity (Google DeepMind / Gemini).
- **Finalidade do Uso:** Apoio na estruturação conceitual da modelagem relacional, auxílio na sintaxe da linguagem DBML para geração visual no dbdiagram.io, sugestão de boas práticas de nomenclatura de constraints e revisão de compatibilidade sintática dos tipos de dados para o Oracle Database (19c/21c).
- **Responsabilidade e Autoria Intelectual:** Todas as definições de regras de negócio, cardinalidades, tabelas, atributos, normalização até a 3FN e restrições de integridade foram analisadas, validadas, refinadas e compreendidas por todos os integrantes da equipe, estando os membros plenamente preparados para sua defesa técnica e justificativa na arguição oral individual.
