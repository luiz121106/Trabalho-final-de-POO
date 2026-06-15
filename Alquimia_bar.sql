create database Alquimia_bar;
use Alquimia_bar;
select * from alquimia_bar.pagamentos;

-- 1. Tabela de Locais
CREATE TABLE locais (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    identificacao VARCHAR(50) NOT NULL,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('BALCAO', 'MESA')),
    status VARCHAR(20) DEFAULT 'LIVRE' CHECK (status IN ('LIVRE', 'OCUPADO', 'RESERVADO'))
);

-- 2. Tabela de Insumos
CREATE TABLE insumos (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    nome VARCHAR(100) NOT NULL,
    unidade_medida VARCHAR(10) NOT NULL,
    quantidade_estoque DECIMAL(10, 2) NOT NULL DEFAULT 0,
    custo_unitario DECIMAL(10, 2) NOT NULL DEFAULT 0
);

-- 3. Tabela de Produtos
CREATE TABLE produtos (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    nome VARCHAR(100) NOT NULL,
    categoria VARCHAR(50) NOT NULL,
    preco_venda DECIMAL(10, 2) NOT NULL,
    ativo BOOLEAN DEFAULT TRUE
);

-- 4. Ficha Técnica
CREATE TABLE fichas_tecnicas (
    produto_id VARCHAR(36),
    insumo_id VARCHAR(36),
    quantidade_necessaria DECIMAL(10, 2) NOT NULL,
    PRIMARY KEY (produto_id, insumo_id),
    FOREIGN KEY (produto_id) REFERENCES produtos(id) ON DELETE CASCADE,
    FOREIGN KEY (insumo_id) REFERENCES insumos(id) ON DELETE RESTRICT
);

-- 5. Comandas
CREATE TABLE comandas (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    local_id VARCHAR(36),
    status VARCHAR(20) DEFAULT 'ABERTA' CHECK (status IN ('ABERTA', 'FECHADA', 'CANCELADA')),
    data_abertura TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_fechamento TIMESTAMP NULL,
    valor_total DECIMAL(10, 2) DEFAULT 0,
    FOREIGN KEY (local_id) REFERENCES locais(id) ON DELETE RESTRICT
);

-- 6. Itens da Comanda
CREATE TABLE itens_comanda (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    comanda_id VARCHAR(36),
    produto_id VARCHAR(36),
    quantidade INTEGER NOT NULL DEFAULT 1,
    preco_unitario DECIMAL(10, 2) NOT NULL,
    data_hora_pedido TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (comanda_id) REFERENCES comandas(id) ON DELETE CASCADE,
    FOREIGN KEY (produto_id) REFERENCES produtos(id) ON DELETE RESTRICT
);

-- 7. Pagamentos
CREATE TABLE pagamentos (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    comanda_id VARCHAR(36),
    metodo VARCHAR(30) NOT NULL CHECK (metodo IN ('PIX', 'CREDITO', 'DEBITO', 'DINHEIRO')),
    valor DECIMAL(10, 2) NOT NULL,
    data_pagamento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (comanda_id) REFERENCES comandas(id) ON DELETE RESTRICT
);

USE alquimia_bar;

-- 1. Criação da tabela de Pedidos/Comandas
CREATE TABLE pedidos (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    local_id VARCHAR(36),
    valor_total DECIMAL(10,2) DEFAULT 0.00,
    status VARCHAR(20) DEFAULT 'ABERTO',
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (local_id) REFERENCES locais(id)
);

-- 2. Criação da tabela que junta os produtos aos pedidos (Itens do Pedido)
CREATE TABLE itens_pedidos (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    pedido_id VARCHAR(36) NOT NULL,
    produto_id VARCHAR(36) NOT NULL,
    quantidade INT NOT NULL,
    preco_unitario DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (pedido_id) REFERENCES pedidos(id) ON DELETE CASCADE,
    FOREIGN KEY (produto_id) REFERENCES produtos(id)
);

ALTER TABLE produtos ADD COLUMN estoque_atual INT DEFAULT 0;

ALTER TABLE pedidos ADD COLUMN nome_cliente TEXT;
ALTER TABLE pedidos ADD COLUMN cpf_cliente TEXT;

ALTER TABLE locais ADD COLUMN nome_cliente VARCHAR(255) NULL;
ALTER TABLE locais ADD COLUMN cpf_cliente VARCHAR(20) NULL;