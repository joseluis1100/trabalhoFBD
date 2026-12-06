-- Remove os telefones de um funcionário. Chamada pelo serviço de remoção, antes do
-- DELETE do funcionário, na mesma transação (a FK é RESTRICT, sem cascata no banco).
DELETE FROM telefone_funcionario
 WHERE funcionario_id = %(funcionario_id)s