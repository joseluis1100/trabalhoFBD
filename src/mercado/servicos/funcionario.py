from psycopg_pool import ConnectionPool

from mercado.dto import (
    Funcionario,
    FuncionarioAlteracao,
    FuncionarioNovo,
    FuncionarioRef,
    TelefoneNovo,
)
from mercado.erros import DadosInvalidos, NaoEncontrado, ReferenciaInvalida
from mercado.repositorios import FuncionarioRepositorio
from mercado.servicos.base import id_funcionario, transacao, validar_paginacao


class FuncionarioServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def criar(self, novo: FuncionarioNovo) -> Funcionario:
        with transacao(self.pool) as conn:
            ger = None if novo.gerente is None else id_funcionario(conn, novo.gerente)
            repo = FuncionarioRepositorio(conn)
            func = repo.inserir(novo, ger)
            for numero in novo.telefones:
                repo.adicionar_telefone(func.id, numero)
            return func

    def obter(self, ref: FuncionarioRef) -> Funcionario:
        with transacao(self.pool) as conn:
            repo = FuncionarioRepositorio(conn)
            func = repo.obter(ref.id) if ref.id is not None else repo.obter_por_cpf(ref.cpf)
        if func is None:
            raise NaoEncontrado("funcionário", ref.descricao())
        return func

    def listar(
        self,
        *,
        nome: str | None = None,
        cargo: str | None = None,
        escala: str | None = None,
        gerente_id: int | None = None,
        limite: int = 20,
        pagina: int = 1,
    ) -> list[Funcionario]:
        offset = validar_paginacao(limite, pagina)
        with transacao(self.pool) as conn:
            return FuncionarioRepositorio(conn).buscar(
                nome=nome,
                cargo=cargo,
                escala=escala,
                gerente_id=gerente_id,
                limite=limite,
                offset=offset,
            )

    def atualizar(self, ref: FuncionarioRef, alteracao: FuncionarioAlteracao) -> Funcionario:
        mudancas = alteracao.model_dump(exclude_unset=True, exclude={"gerente"})
        informou_gerente = "gerente" in alteracao.model_fields_set
        if not mudancas and not informou_gerente:
            raise DadosInvalidos("Informe ao menos um campo para atualizar")
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, ref)
            if informou_gerente:
                ger = alteracao.gerente
                mudancas["gerente_id"] = None if ger is None else id_funcionario(conn, ger)
            return FuncionarioRepositorio(conn).atualizar(fid, mudancas)

    def remover(self, ref: FuncionarioRef) -> None:
        # os telefones são removidos explicitamente na mesma transação;
        # o banco não faz cascata (FK RESTRICT). Se o funcionário tiver
        # movimentações, o DELETE falha e a transação inteira é desfeita.
        try:
            with transacao(self.pool) as conn:
                fid = id_funcionario(conn, ref)
                repo = FuncionarioRepositorio(conn)
                repo.remover_todos_telefones(fid)
                repo.remover(fid)
        except ReferenciaInvalida as e:
            raise ReferenciaInvalida(
                f"Funcionário ({ref.descricao()}) ainda possui movimentações registradas"
            ) from e.__cause__

    def listar_telefones(self, ref: FuncionarioRef) -> list[str]:
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, ref)
            return FuncionarioRepositorio(conn).listar_telefones(fid)

    def adicionar_telefone(self, ref: FuncionarioRef, tel: TelefoneNovo) -> list[str]:
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, ref)
            repo = FuncionarioRepositorio(conn)
            repo.adicionar_telefone(fid, tel.numero)
            return repo.listar_telefones(fid)

    def remover_telefone(self, ref: FuncionarioRef, tel: TelefoneNovo) -> list[str]:
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, ref)
            repo = FuncionarioRepositorio(conn)
            if not repo.remover_telefone(fid, tel.numero):
                raise NaoEncontrado("telefone", tel.numero)
            return repo.listar_telefones(fid)
