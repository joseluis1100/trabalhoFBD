from psycopg_pool import ConnectionPool

from mercado.dto import (
    Fornecedor,
    FornecedorAlteracao,
    FornecedorNovo,
    FornecedorRef,
    TelefoneNovo,
)
from mercado.erros import DadosInvalidos, NaoEncontrado, ReferenciaInvalida
from mercado.repositorios import FornecedorRepositorio
from mercado.servicos.base import id_fornecedor, transacao, validar_paginacao


class FornecedorServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def criar(self, novo: FornecedorNovo) -> Fornecedor:
        with transacao(self.pool) as conn:
            repo = FornecedorRepositorio(conn)
            fornecedor = repo.inserir(novo)
            for numero in novo.telefones:
                repo.adicionar_telefone(fornecedor.id, numero)
            return fornecedor

    def obter(self, ref: FornecedorRef) -> Fornecedor:
        with transacao(self.pool) as conn:
            repo = FornecedorRepositorio(conn)
            forn = repo.obter(ref.id) if ref.id is not None else repo.obter_por_cnpj(ref.cnpj)
        if forn is None:
            raise NaoEncontrado("fornecedor", ref.descricao())
        return forn

    def listar(
        self,
        *,
        razao_social: str | None = None,
        cnpj: str | None = None,
        limite: int = 20,
        pagina: int = 1,
    ) -> list[Fornecedor]:
        offset = validar_paginacao(limite, pagina)
        with transacao(self.pool) as conn:
            return FornecedorRepositorio(conn).buscar(
                razao_social=razao_social, cnpj=cnpj, limite=limite, offset=offset
            )

    def atualizar(self, ref: FornecedorRef, alteracao: FornecedorAlteracao) -> Fornecedor:
        mudancas = alteracao.model_dump(exclude_unset=True)
        if not mudancas:
            raise DadosInvalidos("Informe ao menos um campo para atualizar")
        with transacao(self.pool) as conn:
            forn_id = id_fornecedor(conn, ref)
            return FornecedorRepositorio(conn).atualizar(forn_id, mudancas["razao_social"])

    def remover(self, ref: FornecedorRef) -> None:
        # os telefones são removidos aqui, explicitamente, na mesma transação;
        # o banco não faz essa cascata sozinho (FK RESTRICT). Se o fornecedor
        # tiver entradas, o DELETE falha e a transação inteira é desfeita.
        try:
            with transacao(self.pool) as conn:
                forn_id = id_fornecedor(conn, ref)
                repo = FornecedorRepositorio(conn)
                repo.remover_todos_telefones(forn_id)
                repo.remover(forn_id)
        except ReferenciaInvalida as e:
            raise ReferenciaInvalida(
                f"Fornecedor ({ref.descricao()}) ainda possui entradas registradas"
            ) from e.__cause__

    def listar_telefones(self, ref: FornecedorRef) -> list[str]:
        with transacao(self.pool) as conn:
            forn_id = id_fornecedor(conn, ref)
            return FornecedorRepositorio(conn).listar_telefones(forn_id)

    def adicionar_telefone(self, ref: FornecedorRef, tel: TelefoneNovo) -> list[str]:
        with transacao(self.pool) as conn:
            forn_id = id_fornecedor(conn, ref)
            repo = FornecedorRepositorio(conn)
            repo.adicionar_telefone(forn_id, tel.numero)
            return repo.listar_telefones(forn_id)

    def remover_telefone(self, ref: FornecedorRef, tel: TelefoneNovo) -> list[str]:
        with transacao(self.pool) as conn:
            forn_id = id_fornecedor(conn, ref)
            repo = FornecedorRepositorio(conn)
            if not repo.remover_telefone(forn_id, tel.numero):
                raise NaoEncontrado("telefone", tel.numero)
            return repo.listar_telefones(forn_id)
