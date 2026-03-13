from database import engine, get_session, Base
from models import seed_catalogs

def main():
    Base.metadata.create_all(bind=engine)

    with get_session() as session:
        seed_catalogs(session)

    print("✅ Base de datos inicializada correctamente.")

if __name__ == "__main__":
    main()