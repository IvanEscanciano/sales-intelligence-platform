import os
import uuid
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from backend.database.conexion import execute_query, fetch_one

router = APIRouter(prefix="/user")

# Carpeta donde se guardan los avatares
AVATAR_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "avatars")
os.makedirs(AVATAR_DIR, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_SIZE_MB = 2


@router.post("/{user_id}/avatar")
async def upload_avatar(user_id: str, file: UploadFile = File(...)):
    # Validar tipo
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Formato no permitido. Usa JPG, PNG o WebP.")

    # Leer contenido y validar tamaño
    contents = await file.read()
    if len(contents) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"El archivo supera los {MAX_SIZE_MB} MB.")

    # Generar nombre único
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "jpg"
    filename = f"{user_id}_{uuid.uuid4().hex[:8]}.{ext}"
    filepath = os.path.join(AVATAR_DIR, filename)

    # Borrar avatar anterior si existe
    user = fetch_one('SELECT avatar_url FROM users WHERE id = %s', (user_id,))
    if user and user.get("avatar_url"):
        old_filename = user["avatar_url"].rsplit("/", 1)[-1]
        old_path = os.path.join(AVATAR_DIR, old_filename)
        if os.path.exists(old_path):
            os.remove(old_path)

    # Guardar nuevo archivo
    with open(filepath, "wb") as f:
        f.write(contents)

    # Actualizar avatar_url en la BD
    avatar_url = f"/static/avatars/{filename}"
    execute_query(
        'UPDATE users SET avatar_url = %s, updated_at = NOW() WHERE id = %s',
        (avatar_url, user_id)
    )

    return {"avatar_url": avatar_url}
