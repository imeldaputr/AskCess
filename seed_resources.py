from app.database import SessionLocal
from app.models.resource import Resource

# Open a database session
db = SessionLocal()

try:
    resources = [
        Resource(
            name="Finance Database",
            description="Database containing financial records.",
        ),
        Resource(
            name="Marketing Dashboard",
            description="Dashboard for marketing analytics.",
        ),
    ]

    # Add resources to the session
    db.add_all(resources)

    # Save changes to the database
    db.commit()

    print("Resources inserted successfully!")

except Exception:
    db.rollback()
    raise

finally:
    db.close()