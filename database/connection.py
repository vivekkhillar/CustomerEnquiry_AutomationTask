from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


# Create SQLAlchemy engine with connection health checks (pool_pre_ping).
def get_engine(database_url: str):
    return create_engine(database_url, pool_pre_ping=True)


# Return a sessionmaker bound to the database for repository queries.
def get_session_factory(database_url: str):
    engine = get_engine(database_url)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)
