import os
from pathlib import Path

RUTA_DATOS_REPOSITORIO = Path(__file__).resolve().parents[2] / "data"


def directorio_datos(nombre: str) -> Path:
    """Directorio de fixtures de datos pedido por nombre (``phase2``, ``demo``…).

    En el repositorio se resuelve relativo a la raíz del proyecto. En la imagen
    Docker los datos se copian a ``/app/data`` y se configuran con
    ``ATALAYA_DATA_DIR``, porque el árbol del contenedor no conserva la
    disposición del repositorio.
    """
    base = Path(os.getenv("ATALAYA_DATA_DIR") or RUTA_DATOS_REPOSITORIO)
    return base / nombre
