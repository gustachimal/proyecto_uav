import os
import uvicorn
from app.core.config import settings
from pydantic import field_validator
if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", settings.host),
        port=int(os.getenv("PORT", settings.port)),
        reload=False,  # <--- APAGA LA RECARGA AUTOMÁTICA AQUÍ
    )