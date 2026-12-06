-- Remove os telefones de um fornecedor. Chamada pelo serviço de remoção, antes do
-- DELETE do fornecedor, na mesma transação (a FK é RESTRICT, sem cascata no banco).
DELETE FROM telefone_fornecedor
 WHERE fornecedor_id = %(fornecedor_id)s