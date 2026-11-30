"""
Inicializador local do SaaS Base com banco SQLite embutido.
Permite executar a API SaaS completa na porta 8000 sem depender do Docker!
Popula automaticamente o banco com as empresas e assinaturas de teste do edital.
"""
import os
import sys
from datetime import datetime

# Adiciona api-saas ao sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app import models
from app.main import app
import uvicorn

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saas_local.db")
SQLITE_URL = f"sqlite:///{DB_FILE}"

engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Sobrescreve o get_db da aplicação FastAPI
def override_get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db


def inicializar_banco_e_seeds():
    """Cria tabelas no SQLite e insere a carga de dados de teste do edital."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Verifica se já possui dados
    if db.query(models.Empresa).first() is not None:
        db.close()
        return

    print("🌱 Populando banco local com dados de teste do edital...")

    empresas = [
        models.Empresa(id=1, nome_fantasia="Logística Sul", cnpj="11.222.333/0001-44", dominio_corporativo="logisticasul.com.br"),
        models.Empresa(id=2, nome_fantasia="TechFlow Soluções", cnpj="22.333.444/0001-55", dominio_corporativo="techflow.io"),
        models.Empresa(id=3, nome_fantasia="Alpha Varejo Brasil", cnpj="33.444.555/0001-66", dominio_corporativo="alphavarejo.com.br"),
        models.Empresa(id=4, nome_fantasia="Alpha Cloud Sistemas", cnpj="44.555.666/0001-77", dominio_corporativo="alphacloud.com.br"),
    ]
    db.add_all(empresas)
    db.commit()

    assinaturas = [
        models.Assinatura(id=10, empresa_id=1, plano="STARTER", status="ATIVA", saldo_creditos_api=1200, limite_usuarios=10),
        models.Assinatura(id=11, empresa_id=2, plano="PRO", status="INATIVA", saldo_creditos_api=300, limite_usuarios=25),
        models.Assinatura(id=12, empresa_id=3, plano="STARTER", status="ATIVA", saldo_creditos_api=500, limite_usuarios=5),
        models.Assinatura(id=13, empresa_id=4, plano="ENTERPRISE", status="ATIVA", saldo_creditos_api=10000, limite_usuarios=100),
    ]
    db.add_all(assinaturas)
    db.commit()

    auditoria = models.AuditoriaCS(
        id=1,
        assinatura_id=10,
        acao="ATIVACAO_INICIAL",
        detalhes="Carga inicial de 1.200 créditos na contratação do plano STARTER."
    )
    db.add(auditoria)
    db.commit()
    db.close()
    print("✅ Dados de teste carregados com sucesso no SQLite local!")


if __name__ == "__main__":
    inicializar_banco_e_seeds()
    print("\n🚀 Iniciando SaaS Base API em http://127.0.0.1:8000 (Swagger: http://127.0.0.1:8000/docs)\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
