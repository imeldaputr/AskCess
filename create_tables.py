from app.database import Base, engine
from app.models.resource import Resource

Base.metadata.create_all(bind=engine)

print("Database tables created successfully.")