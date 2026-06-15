# =============================================================================
# ALQUIMIA BAR — Backend Principal
# Stack: FastAPI + SQLAlchemy (queries nativas via text()) + Uvicorn
# =============================================================================

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from typing import Optional
import os

# ---------------------------------------------------------------------------
# Configuração do Banco de Dados
# ---------------------------------------------------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./alquimia.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Injeção de dependência — fornece sessão e garante fechamento."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Inicialização do Schema (cria tabelas se não existirem)
# ---------------------------------------------------------------------------
def init_db():
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS locais (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                identificacao VARCHAR(50)  NOT NULL,
                status        VARCHAR(20)  NOT NULL DEFAULT 'LIVRE',
                nome_cliente  VARCHAR(100)
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS pedidos (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                local_id INTEGER     NOT NULL,
                status   VARCHAR(20) NOT NULL DEFAULT 'ABERTO',
                total    REAL        NOT NULL DEFAULT 0.0
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS produtos (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                nome          VARCHAR(100) NOT NULL,
                preco         REAL         NOT NULL,
                estoque_atual INTEGER      NOT NULL DEFAULT 0
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS itens_pedido (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                pedido_id      INTEGER NOT NULL,
                produto_id     INTEGER NOT NULL,
                quantidade     INTEGER NOT NULL,
                preco_unitario REAL    NOT NULL
            )
        """))
        conn.commit()


# ---------------------------------------------------------------------------
# Aplicação FastAPI
# ---------------------------------------------------------------------------
app = FastAPI(title="Alquimia Bar API", version="1.0.0")

# CORS — permite todas as origens para consumo local pelo front-end
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------
class ItemPedido(BaseModel):
    """Payload para adicionar um item ao pedido."""
    pedido_id:  int
    produto_id: int
    quantidade: int


class NovoLocal(BaseModel):
    """Payload para abertura de nova mesa/comanda."""
    identificacao: str
    nome_cliente:  Optional[str] = ""


class NovoProduto(BaseModel):
    """Payload para criação de produto no cardápio."""
    nome:    str
    preco:   float
    estoque: int  # campo do front-end; mapeado para estoque_atual no banco


class AtualizaEstoque(BaseModel):
    """Payload para atualização direta de estoque."""
    estoque_atual: int


# =============================================================================
# ROTAS — LOCAIS / MESAS
# =============================================================================

@app.get("/api/locais")
def listar_locais(db: Session = Depends(get_db)):
    """Retorna a lista de mesas/comandas que estão ativas (as fechadas somem)."""
    try:
        # ALTERAÇÃO CRÍTICA: Adicionado o filtro WHERE para sumir com as mesas fechadas
        rows = db.execute(
            text("SELECT * FROM locais WHERE status = 'ABERTO' ORDER BY id")
        ).fetchall()
        return [dict(row._mapping) for row in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/locais")
def criar_local(payload: NovoLocal, db: Session = Depends(get_db)):
    """
    Abre uma nova mesa/comanda.
    — Extrai 'identificacao' e 'nome_cliente' do modelo Pydantic (sem acesso
      inseguro a dicionários brutos).
    — Insere em 'locais' com status 'ABERTO'.
    — Cria automaticamente um pedido vinculado com status 'ABERTO' e total 0.
    """
    try:
        # Extração segura dos campos via Pydantic (sem .get() de dict bruto)
        identificacao = payload.identificacao.strip()
        nome_cliente  = (payload.nome_cliente or "").strip()

        # INSERT na tabela locais
        result = db.execute(
            text("""
                INSERT INTO locais (identificacao, status, nome_cliente)
                VALUES (:identificacao, 'ABERTO', :nome_cliente)
            """),
            {"identificacao": identificacao, "nome_cliente": nome_cliente}
        )
        db.flush()  # garante o lastrowid antes do commit
        local_id = result.lastrowid

        # Cria pedido vinculado automaticamente
        db.execute(
            text("""
                INSERT INTO pedidos (local_id, status, total)
                VALUES (:local_id, 'ABERTO', 0.0)
            """),
            {"local_id": local_id}
        )
        db.commit()

        # Retorna o local recém-criado
        novo = db.execute(
            text("SELECT * FROM locais WHERE id = :id"),
            {"id": local_id}
        ).fetchone()
        return {"status": "ok", "local": dict(novo._mapping)}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# ROTAS — PEDIDOS
# =============================================================================

@app.get("/api/pedidos/ativo/{local_id}")
def pedido_ativo(local_id: int, db: Session = Depends(get_db)):
    """
    Busca o pedido ABERTO de uma mesa.
    Se não existir (edge case), cria um na hora.
    Retorna: dados do pedido + total + lista de itens com nome do produto (JOIN).
    """
    try:
        pedido = db.execute(
            text("""
                SELECT * FROM pedidos
                WHERE local_id = :local_id AND status = 'ABERTO'
                LIMIT 1
            """),
            {"local_id": local_id}
        ).fetchone()

        # Edge case: pedido não existe — cria um novo
        if not pedido:
            result = db.execute(
                text("""
                    INSERT INTO pedidos (local_id, status, total)
                    VALUES (:local_id, 'ABERTO', 0.0)
                """),
                {"local_id": local_id}
            )
            db.commit()
            pedido = db.execute(
                text("SELECT * FROM pedidos WHERE id = :id"),
                {"id": result.lastrowid}
            ).fetchone()

        pedido_dict = dict(pedido._mapping)

        # JOIN para trazer nome do produto junto com cada item
        itens = db.execute(
            text("""
                SELECT
                    ip.id,
                    ip.quantidade,
                    ip.preco_unitario,
                    p.nome AS produto_nome,
                    (ip.quantidade * ip.preco_unitario) AS subtotal
                FROM itens_pedido ip
                JOIN produtos p ON p.id = ip.produto_id
                WHERE ip.pedido_id = :pedido_id
            """),
            {"pedido_id": pedido_dict["id"]}
        ).fetchall()

        pedido_dict["itens"] = [dict(item._mapping) for item in itens]
        return pedido_dict

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pedidos/adicionar")
def adicionar_item(payload: ItemPedido, db: Session = Depends(get_db)):
    """
    Adiciona um item ao pedido.
    Fluxo:
      1. Valida existência do produto e estoque suficiente.
      2. Busca o preço atual do produto (snapshot no momento do lançamento).
      3. INSERT em itens_pedido.
      4. UPDATE no total do pedido (soma o subtotal).
      5. UPDATE no estoque_atual do produto (subtrai a quantidade).
    """
    try:
        # 1. Valida produto e estoque
        produto = db.execute(
            text("SELECT * FROM produtos WHERE id = :id"),
            {"id": payload.produto_id}
        ).fetchone()

        if not produto:
            raise HTTPException(status_code=404, detail="Produto não encontrado.")

        produto_dict = dict(produto._mapping)

        if produto_dict["estoque_atual"] < payload.quantidade:
            raise HTTPException(
                status_code=400,
                detail=f"Estoque insuficiente. Disponível: {produto_dict['estoque_atual']}"
            )

        preco_unitario = produto_dict["preco"]
        subtotal       = preco_unitario * payload.quantidade

        # 2. INSERT em itens_pedido
        db.execute(
            text("""
                INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)
                VALUES (:pedido_id, :produto_id, :quantidade, :preco_unitario)
            """),
            {
                "pedido_id":      payload.pedido_id,
                "produto_id":     payload.produto_id,
                "quantidade":     payload.quantidade,
                "preco_unitario": preco_unitario
            }
        )

        # 3. UPDATE no total do pedido
        db.execute(
            text("""
                UPDATE pedidos
                SET total = total + :subtotal
                WHERE id = :pedido_id
            """),
            {"subtotal": subtotal, "pedido_id": payload.pedido_id}
        )

        # 4. UPDATE no estoque_atual (subtrai quantidade consumida)
        db.execute(
            text("""
                UPDATE produtos
                SET estoque_atual = estoque_atual - :quantidade
                WHERE id = :produto_id
            """),
            {"quantidade": payload.quantidade, "produto_id": payload.produto_id}
        )

        db.commit()
        return {"status": "ok", "subtotal": subtotal}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pedidos/fechar/{pedido_id}")
def fechar_pedido(pedido_id: int, db: Session = Depends(get_db)):
    """
    Fecha o pedido e libera a mesa.
    — UPDATE em pedidos: status → 'FECHADO'.
    — UPDATE em locais: status → 'LIVRE', nome_cliente → NULL.
    """
    try:
        # Busca o pedido para obter o local_id
        pedido = db.execute(
            text("SELECT * FROM pedidos WHERE id = :id"),
            {"id": pedido_id}
        ).fetchone()

        if not pedido:
            raise HTTPException(status_code=404, detail="Pedido não encontrado.")

        pedido_dict = dict(pedido._mapping)

        # Fecha o pedido
        db.execute(
            text("UPDATE pedidos SET status = 'FECHADO' WHERE id = :id"),
            {"id": pedido_id}
        )

        # Libera a mesa: status LIVRE, limpa nome_cliente
        db.execute(
            text("""
                UPDATE locais
                SET status = 'LIVRE', nome_cliente = ''
                WHERE id = :local_id
            """),
            {"local_id": pedido_dict["local_id"]}
        )

        db.commit()
        return {"status": "ok", "pedido_id": pedido_id}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Libera a mesa: status LIVRE, limpa nome_cliente definindo como NULL
        db.execute(
            text("""
                UPDATE locais
                SET status = 'LIVRE', nome_cliente = NULL
                WHERE id = :local_id
            """),
            {"local_id": pedido_dict["local_id"]}
        )
# =============================================================================
# ROTAS — CARDÁPIO / PRODUTOS (Área do Gerente)
# =============================================================================

@app.get("/produtos")
def listar_produtos(db: Session = Depends(get_db)):
    """Lista todos os produtos do cardápio."""
    try:
        rows = db.execute(
            text("SELECT * FROM produtos ORDER BY nome")
        ).fetchall()
        return [dict(row._mapping) for row in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/produtos")
def criar_produto(payload: NovoProduto, db: Session = Depends(get_db)):
    """
    Cria novo produto no cardápio.
    MAPEAMENTO EXPLÍCITO: payload.estoque (campo do front) → coluna estoque_atual no banco.
    """
    try:
        result = db.execute(
            text("""
                INSERT INTO produtos (nome, preco, estoque_atual)
                VALUES (:nome, :preco, :estoque_atual)
            """),
            {
                "nome":          payload.nome.strip(),
                "preco":         payload.preco,
                "estoque_atual": payload.estoque  # mapeamento front → banco
            }
        )
        db.commit()

        novo = db.execute(
            text("SELECT * FROM produtos WHERE id = :id"),
            {"id": result.lastrowid}
        ).fetchone()
        return {"status": "ok", "produto": dict(novo._mapping)}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/produtos/{produto_id}/estoque")
def atualizar_estoque(
    produto_id: int,
    payload: AtualizaEstoque,
    db: Session = Depends(get_db)
):
    """Atualiza diretamente o estoque_atual de um produto."""
    try:
        db.execute(
            text("""
                UPDATE produtos
                SET estoque_atual = :estoque_atual
                WHERE id = :produto_id
            """),
            {"estoque_atual": payload.estoque_atual, "produto_id": produto_id}
        )
        db.commit()
        return {"status": "ok", "produto_id": produto_id, "estoque_atual": payload.estoque_atual}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/produtos/{produto_id}")
def deletar_produto(produto_id: int, db: Session = Depends(get_db)):
    """Remove um produto do cardápio."""
    try:
        db.execute(
            text("DELETE FROM produtos WHERE id = :id"),
            {"id": produto_id}
        )
        db.commit()
        return {"status": "ok", "deletado": produto_id}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
@app.post("/api/gerente/login")
def login_gerente(dados: dict):
    """Valida a senha de acesso para a área do gerente."""
    if dados.get("senha") == "123":
        return {"sucesso": True, "mensagem": "Acesso concedido"}
    raise HTTPException(status_code=401, detail="Senha incorreta! Acesso negado.")


# =============================================================================
# Entry Point
# =============================================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)