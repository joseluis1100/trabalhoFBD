-- Consulta 8 do TP2: escala de funcionários e telefones de contato (LEFT JOIN reflexivo)
SELECT f.id AS funcionario_id,
       f.cpf,
       f.nome AS funcionario,
       f.cargo,
       f.escala::TEXT AS escala,
       ger.nome AS supervisor_direto,
       COALESCE(tf.numero, 'Sem telefone cadastrado') AS telefone_contato
  FROM funcionario f
  LEFT JOIN funcionario ger ON f.gerente_id = ger.id
  LEFT JOIN telefone_funcionario tf ON f.id = tf.funcionario_id
 WHERE f.escala::TEXT ILIKE %(escala_padrao)s
 ORDER BY f.nome ASC, tf.numero ASC
