"""
Markdown veri dosyasini okuyup ChromaDB vektor veritabanina yukler.

Calistirma:
    cd backend
    python ingest.py
"""

from __future__ import annotations

from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.services.chroma_service import (
    COLLECTION_NAME,
    recreate_collection,
)


# Proje yollarini dosyanin konumuna gore hesapliyoruz.
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_FILE = DATA_DIR / "bitkisel_bilgiler.md"


def veri_dosyasini_oku() -> str:
    """bitkisel_bilgiler.md dosyasini okur ve temel kontrolleri yapar."""
    if not DATA_DIR.exists():
        raise FileNotFoundError("İşlenecek doküman bulunamadı.")

    if not DATA_FILE.exists():
        raise FileNotFoundError("İşlenecek doküman bulunamadı.")

    metin = DATA_FILE.read_text(encoding="utf-8").strip()
    if not metin:
        raise ValueError("İşlenecek doküman bulunamadı.")

    return metin


def chunklara_ayir(metin: str) -> list[str]:
    """Metni RAG icin anlamli ve kucuk parcalara ayirir."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=180,
        separators=["\n# ", "\n## ", "\n\n", "\n", ".", " ", ""],
    )
    return splitter.split_text(metin)


def ingest_documents() -> None:
    """Tum ingestion akisinin ana fonksiyonu."""
    metin = veri_dosyasini_oku()
    chunks = chunklara_ayir(metin)

    if not chunks:
        raise ValueError("Metin chunk'lara ayrilamadi. Veri dosyasinin icerigini kontrol edin.")

    # Collection merkezi servis uzerinden standart embedding function ile olusturulur.
    # Embedding'i Chroma collection kendisi uretir; boylece ingestion ve sorgu
    # ayni embedding_function standardini kullanir.
    collection = recreate_collection()

    ids = [f"bitkisel-bilgi-{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "kaynak": "bitkisel_bilgiler.md",
            "parca_no": i,
            "domain": "bitkisel_urun_takviye_guvenlik",
        }
        for i in range(len(chunks))
    ]

    # Her chunk, collection'in merkezi embedding_function'i ile vektor veritabanina eklenir.
    collection.add(ids=ids, documents=chunks, metadatas=metadatas)

    print(f"{len(chunks)} dokuman parcasi ChromaDB koleksiyonuna eklendi: {COLLECTION_NAME}")
    print(f"Collection toplam dokuman sayisi: {collection.count()}")


if __name__ == "__main__":
    try:
        ingest_documents()
    except Exception as hata:
        print(f"Ingestion hatasi: {hata}")
        raise
