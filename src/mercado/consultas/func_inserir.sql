INSERT INTO funcionario (cpf, nome, cargo, escala, gerente_id)
VALUES (%(cpf)s, %(nome)s, %(cargo)s, %(escala)s, %(gerente_id)s)
RETURNING id, cpf, nome, cargo, escala, gerente_id
