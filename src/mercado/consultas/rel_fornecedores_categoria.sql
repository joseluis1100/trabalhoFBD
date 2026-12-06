-- Consulta 4 do TP2: fornecedores homologados de uma categoria.
-- Sem DISTINCT: a chave primária de telefone_fornecedor é (fornecedor_id, numero),
-- então cada par fornecedor/telefone já aparece uma única vez.
SELECT f.id,
       f.cnpj,
       f.razao_social,
       tf.numero AS telefone
  FROM fornecedor f
  LEFT JOIN telefone_fornecedor tf ON f.id = tf.fornecedor_id
 WHERE f.id IN (
       SELECT e.fornecedor_id
         FROM entrada e
         JOIN movimentacao m ON e.movimentacao_id = m.id
         JOIN produto p ON m.produto_id = p.id
         JOIN categoria c ON p.categoria_id = c.id
        WHERE LOWER(c.nome) = LOWER(%(categoria)s)
 )
 ORDER BY f.razao_social, tf.numero