# 🍸 Alquimia Bar - Sistema de Gestão Operacional

Um sistema de ponto de venda (PDV) e gestão de comandas ágil, desenvolvido com foco em performance, experiência do usuário (UX) e simplicidade. O projeto opera como um *Single Page Application* (SPA) que unifica o controle de mesas, fluxo de caixa e gestão de estoque em uma única tela responsiva.

## 🚀 Funcionalidades Principais

* **Gestão Inteligente de Mesas:** Abertura, monitoramento e fechamento de comandas em tempo real. O painel se mantém limpo ocultando automaticamente as mesas livres.
* **Lançamento Ágil de Pedidos:** Interface fluida onde cliques no cardápio disparam lançamentos diretos na mesa ativa.
* **Extrato Dinâmico:** Acompanhamento instantâneo dos itens consumidos, subtotais e valor total da comanda.
* **Área do Gerente (Protegida):** Módulo administrativo protegido por senha com validação no servidor (API) para cadastro de novos produtos, ajuste de preços e controle de estoque.
* **Banco de Dados Seguro:** Tratamento de exceções robusto com *rollbacks* automáticos para prevenir dados corrompidos.

## 🛠️ Tecnologias Utilizadas

**Backend:**
* **Python 3.x**
* **FastAPI:** Roteamento de alta performance e validação de dados nativa.
* **Pydantic:** Tipagem e modelagem estrita dos payloads (`BaseModel`).
* **SQLAlchemy:** Gerenciamento de sessões de banco de dados (`get_db`) executando *Raw SQL* otimizado.
* **Uvicorn:** Servidor web ASGI super-rápido.
* **SQLite:** Banco de dados relacional leve (pode ser facilmente migrado para PostgreSQL/MySQL).

**Frontend:**
* **HTML5:** Estrutura semântica limpa.
* **Tailwind CSS:** Estilização utilitária e responsiva via CDN, com tema customizado (Dark/Amber).
* **JavaScript Vanilla:** Lógica de interface assíncrona, consumindo a API nativamente através do `fetch()`.

---

## ⚙️ Como Executar o Projeto Localmente

O projeto foi desenhado para ter um *setup* praticamente zero, sem necessidade de complexas ferramentas de *build* no frontend.

### 1. Pré-requisitos
Certifique-se de ter o [Python](https://www.python.org/downloads/) instalado na sua máquina. 

### 2. Preparando o Backend
Abra o terminal na pasta raiz do projeto e instale as dependências essenciais:

```bash
pip install fastapi uvicorn sqlalchemy pydantic
