"""
Control de acceso a recursos por propietario.

Todas las operaciones sobre una imagen (metadatos, teselas, anotaciones,
análisis, COCO) deben pasar por estas funciones para que un usuario no pueda
acceder a imágenes ajenas cambiando el ID de la URL.

Si la imagen existe pero pertenece a otro usuario se responde 404, igual que
si no existiera, para no revelar qué IDs están en uso.
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.annotation import Annotation
from app.models.image import Image
from app.models.user import User


def get_owned_image_or_404(
    db: Session,
    image_id: int,
    user: User,
    detail: str = "Imagen no encontrada",
) -> Image:
    """Devuelve la imagen si existe y pertenece a ``user``; si no, 404."""
    image = (
        db.query(Image)
        .filter(Image.id == image_id, Image.user_id == user.id)
        .first()
    )
    if image is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    return image


def get_annotation_on_owned_image_or_404(
    db: Session, annotation_id: int, user: User
) -> Annotation:
    """Devuelve la anotación si su imagen pertenece a ``user``; si no, 404."""
    annotation = (
        db.query(Annotation)
        .join(Image, Annotation.image_id == Image.id)
        .filter(Annotation.id == annotation_id, Image.user_id == user.id)
        .first()
    )
    if annotation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Anotación no encontrada"
        )
    return annotation
