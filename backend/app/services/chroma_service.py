"""
ChromaDB erisim katmani.

Projede collection adi, embedding modeli ve PersistentClient burada merkezi
olarak tanimlanir. Diger dosyalar dogrudan chromadb client olusturmaz; bu
sayede embedding function conflict riski azalir.
"""

from __future__ import annotations

from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions


BACKEND_DIR = Path(__file__).resolve().parents[2]
CHROMA_PATH = str(BACKEND_DIR / "chroma_db")
COLLECTION_NAME = "documents_all_minilm_l6_v2"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# Uygulamanin tamaminda ayni embedding_function ve client kullanilir.
embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name=EMBEDDING_MODEL_NAME
)
client = chromadb.PersistentClient(path=CHROMA_PATH)

EMBEDDING_CONFLICT_MESSAGE = (
    "ChromaDB collection eski embedding ayarıyla oluşturulmuş. "
    "Geliştirme ortamında chroma_db klasörünü silip yeniden index oluşturun."
)


def get_embedding_function():
    """Chroma sorgulari ve collection icin standart embedding function."""
    return embedding_function


def get_client():
    """Kalici ChromaDB client nesnesini olusturur."""
    return client


def get_or_create_collection():
    """Standart collection'i merkezi client ve embedding function ile acar."""
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function,
    )


def get_collection():
    """
    Standart collection'i tek embedding function ile acar veya olusturur.

    ChromaDB ayni collection icin farkli embedding function gorurse hata verir.
    Bu hatayi yakalayip kullaniciya ne yapmasi gerektigini net soyluyoruz.
    """
    try:
        return get_or_create_collection()
    except Exception as hata:
        if _embedding_conflict_mi(hata):
            raise RuntimeError(EMBEDDING_CONFLICT_MESSAGE) from hata
        raise


def recreate_collection():
    """
    Ingestion icin collection'i temizler ve standart ayarla yeniden olusturur.

    Yeni embeddinglerle eski embeddinglerin karismamasi icin ingestion oncesi
    sadece merkezi collection silinir. Gerekirse gelistirme ortaminda tum
    chroma_db klasoru scripts/reset_chroma.py ile temizlenebilir.
    """
    client = get_client()
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        # Collection yoksa silme hatasi beklenen bir durumdur.
        pass

    try:
        return get_or_create_collection()
    except Exception as hata:
        if _embedding_conflict_mi(hata):
            raise RuntimeError(EMBEDDING_CONFLICT_MESSAGE) from hata
        raise


def _embedding_conflict_mi(hata: Exception) -> bool:
    """ChromaDB embedding function conflict mesajini tanir."""
    mesaj = str(hata).lower()
    return "embedding function conflict" in mesaj or "embedding function already exists" in mesaj
