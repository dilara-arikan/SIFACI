"""
Gelistirme ortaminda ChromaDB veritabanini temizleme scripti.

Bu script sadece proje icindeki backend/chroma_db klasorunu siler. Eski
embedding function ile olusturulmus collection conflict hatalarinda kullanilir.
Silme isleminden sonra yeniden:

    cd backend
    python ingest.py

komutu calistirilmalidir.
"""

from __future__ import annotations

import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHROMA_DIR = PROJECT_ROOT / "backend" / "chroma_db"


def main() -> None:
    print("ChromaDB reset islemi baslatiliyor.")
    print(f"Silinecek klasor: {CHROMA_DIR}")
    print("Bu islem yalnizca gelistirme ortami icindir; index verileri yeniden olusturulmalidir.")

    if not CHROMA_DIR.exists():
        print("chroma_db klasoru zaten yok. Silinecek bir sey bulunamadi.")
        return

    # Guvenlik: sadece beklenen proje ici backend/chroma_db klasoru silinir.
    beklenen = PROJECT_ROOT / "backend"
    resolved_chroma = CHROMA_DIR.resolve()
    resolved_backend = beklenen.resolve()
    if resolved_chroma.parent != resolved_backend or resolved_chroma.name != "chroma_db":
        raise RuntimeError(f"Guvenlik kontrolu basarisiz. Bu path silinmeyecek: {resolved_chroma}")

    shutil.rmtree(resolved_chroma)
    print("chroma_db klasoru silindi. Simdi 'cd backend' ve 'python ingest.py' calistirin.")


if __name__ == "__main__":
    main()
