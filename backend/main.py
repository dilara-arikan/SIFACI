"""
Bitkisel Urun ve Takviye Guvenlik Asistani FastAPI uygulamasi.

Bu API, ChromaDB uzerinden ilgili kaynak parcalarini getirir ve Groq LLM'e
yalnizca bu kaynaklara dayanarak kisa, guvenli ve kaynakli cevap urettirir.
"""

from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.services.chroma_service import COLLECTION_NAME, EMBEDDING_CONFLICT_MESSAGE, get_collection
from safety import risk_analizi
from utils import llm_yanit


# FastAPI uygulamasi ve temel metadata.
app = FastAPI(
    title="Bitkisel Urun ve Takviye Guvenlik RAG API",
    version="1.0.0",
    description="Kaynakli ve guvenlik sinirli bitkisel urun/takviye RAG asistani.",
)


# Frontend ayri porttan calisacagi icin CORS acilir.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SoruIstek(BaseModel):
    soru: str = Field(..., min_length=1)
    top_k: int = 4
    esik: float = 0.3


class KaynakBilgi(BaseModel):
    dosya: str
    parca_no: int
    benzerlik: float


class SoruYanit(BaseModel):
    yanit: str
    kaynaklar: list[KaynakBilgi]
    sure_ms: int
    bulunamadi: bool
    guvenlik_uyarisi: bool
    risk_etiketleri: list[str]


def koleksiyon_al():
    """
    ChromaDB koleksiyonunu merkezi servis uzerinden alir.

    Embedding function conflict varsa teknik Chroma hatasi yerine kullanicinin
    uygulayabilecegi net bir gelistirme ortami mesaji dondurulur.
    """
    try:
        return get_collection()
    except RuntimeError as hata:
        if str(hata) == EMBEDDING_CONFLICT_MESSAGE:
            raise HTTPException(status_code=500, detail=EMBEDDING_CONFLICT_MESSAGE) from hata
        raise


def sureyi_hesapla(baslangic: float) -> int:
    """Milisaniye cinsinden gecen sureyi hesaplar."""
    return int((time.perf_counter() - baslangic) * 1000)


@app.get("/")
def kok():
    """API'nin ayakta oldugunu ve koleksiyondaki belge sayisini dondurur."""
    collection = koleksiyon_al()
    return {
        "mesaj": "Bitkisel Ürün ve Takviye Güvenlik RAG API çalışıyor",
        "belge_sayisi": collection.count(),
    }


@app.get("/belgeler")
def belgeler():
    """Yuklu kaynak dosyalarini ve toplam chunk sayisini listeler."""
    collection = koleksiyon_al()
    toplam = collection.count()

    kaynaklar: set[str] = set()
    if toplam > 0:
        sonuc = collection.get(include=["metadatas"], limit=toplam)
        for metadata in sonuc.get("metadatas", []):
            if metadata and metadata.get("kaynak"):
                kaynaklar.add(metadata["kaynak"])

    return {
        "kaynaklar": sorted(kaynaklar),
        "toplam_chunk": toplam,
        "collection": COLLECTION_NAME,
    }


@app.get("/saglik")
def saglik():
    """Basit health check endpoint'i."""
    return {"status": "ok"}


def kaynaklari_filtrele(sonuc: dict[str, Any], esik: float) -> tuple[list[str], list[KaynakBilgi]]:
    """
    ChromaDB sonucunu benzerlik esigine gore filtreler.

    Chroma distance degeri kuculdukce yakinlik artar. Basit demo icin
    benzerlik skoru 1 - distance olarak hesaplanir.
    """
    documents = sonuc.get("documents", [[]])[0] or []
    metadatas = sonuc.get("metadatas", [[]])[0] or []
    distances = sonuc.get("distances", [[]])[0] or []

    secilen_dokumanlar: list[str] = []
    kaynaklar: list[KaynakBilgi] = []

    for document, metadata, distance in zip(documents, metadatas, distances):
        benzerlik = 1 - float(distance)
        if benzerlik < esik:
            continue

        secilen_dokumanlar.append(document)
        kaynaklar.append(
            KaynakBilgi(
                dosya=str(metadata.get("kaynak", "bilinmeyen")),
                parca_no=int(metadata.get("parca_no", -1)),
                benzerlik=round(benzerlik, 3),
            )
        )

    return secilen_dokumanlar, kaynaklar


def sistem_promptu_olustur(context: str) -> str:
    """LLM'e verilecek kati sistem promptunu ve kaynak context'ini olusturur."""
    return f"""
Sen Bitkisel Ürün ve Takviye Güvenlik Asistanısın.

Kurallar:
- Tanı koyma.
- Tedavi önermeme.
- Kişiye özel doz, kür, karışım, içme sıklığı, sürme talimatı verme.
- İlaç bırakma tavsiyesi verme.
- Yalnızca aşağıdaki kaynaklardaki bilgileri kullan.
- Kaynaklarda yoksa bunu açıkça söyle.
- Kullanıcı ilaç kullanıyorsa, hamileyse, emziriyorsa, çocuksa, yaşlıysa veya kronik hastalığı varsa sağlık profesyoneline danışmasını söyle.
- Bitkisel ürünlerin ve takviyelerin yan etki ve ilaç etkileşimi olabileceğini belirt.
- Ciddi belirtilerde doktora veya acil servise yönlendir.
- Cevabı Türkçe ver.
- Cevabı sade, anlaşılır ve kısa paragraflarla ver.
- Cevabın sonunda “Bu bilgi tanı veya tedavi yerine geçmez.” cümlesini ekle.

Kaynak context:
{context}
""".strip()


def guvenlik_notu_olustur(analiz: dict) -> str:
    """Acil olmayan fakat riskli sorularda cevabin basina eklenecek not."""
    if not (analiz["tedavi_talebi"] or analiz["ilac_riski"] or analiz["hassas_grup"]):
        return ""

    return (
        "Güvenlik notu: Bu soru kişisel kullanım, ilaç etkileşimi veya hassas grup "
        "riski içerebilir. Bu nedenle doz, kür veya tedavi talimatı veremem; "
        "sağlık profesyoneline danışmanız önemlidir.\n\n"
    )


@app.post("/sor", response_model=SoruYanit)
def sor(istek: SoruIstek):
    """Kullanici sorusunu guvenli RAG akisi ile cevaplar."""
    baslangic = time.perf_counter()
    soru = istek.soru.strip()

    analiz = risk_analizi(soru)

    # Acil risk varsa RAG ve LLM calistirmadan dogrudan guvenli yonlendirme yapilir.
    if analiz["acil_risk"]:
        return SoruYanit(
            yanit=(
                "Bu belirttiğiniz durum ciddi veya acil olabilir. Bitkisel ürün, "
                "takviye veya evde uygulanacak bir yöntem önermek güvenli değil. "
                "Lütfen acil sağlık hizmetlerine veya bir sağlık profesyoneline başvurun."
            ),
            kaynaklar=[],
            sure_ms=sureyi_hesapla(baslangic),
            bulunamadi=False,
            guvenlik_uyarisi=True,
            risk_etiketleri=analiz["risk_etiketleri"],
        )

    try:
        collection = koleksiyon_al()
        if collection.count() == 0:
            raise HTTPException(
                status_code=400,
                detail="ChromaDB koleksiyonu boş. Önce backend klasöründe python ingest.py çalıştırın.",
            )

        sonuc = collection.query(
            query_texts=[soru],
            n_results=istek.top_k,
            include=["documents", "metadatas", "distances"],
        )
    except HTTPException:
        raise
    except Exception as hata:
        raise HTTPException(status_code=500, detail=f"ChromaDB sorgu hatasi: {hata}") from hata

    dokumanlar, kaynaklar = kaynaklari_filtrele(sonuc, istek.esik)

    if not dokumanlar:
        return SoruYanit(
            yanit=(
                "Bu soruyla ilgili kaynaklarda yeterli bilgi bulamadım. "
                "Sağlıkla ilgili konularda tahmin yapmam doğru olmaz."
            ),
            kaynaklar=[],
            sure_ms=sureyi_hesapla(baslangic),
            bulunamadi=True,
            guvenlik_uyarisi=bool(
                analiz["tedavi_talebi"] or analiz["ilac_riski"] or analiz["hassas_grup"]
            ),
            risk_etiketleri=analiz["risk_etiketleri"],
        )

    # Kaynaklari modelin okuyabilecegi duzenli bir context haline getiririz.
    context = "\n\n---\n\n".join(
        f"[Kaynak {i + 1} | {kaynaklar[i].dosya} | parca {kaynaklar[i].parca_no}]\n{dokuman}"
        for i, dokuman in enumerate(dokumanlar)
    )

    sistem_mesaji = sistem_promptu_olustur(context)
    kullanici_mesaji = f"Kullanıcı sorusu: {soru}"

    yanit = llm_yanit(sistem_mesaji, kullanici_mesaji)
    yanit = guvenlik_notu_olustur(analiz) + yanit

    return SoruYanit(
        yanit=yanit,
        kaynaklar=kaynaklar,
        sure_ms=sureyi_hesapla(baslangic),
        bulunamadi=False,
        guvenlik_uyarisi=bool(
            analiz["tedavi_talebi"] or analiz["ilac_riski"] or analiz["hassas_grup"]
        ),
        risk_etiketleri=analiz["risk_etiketleri"],
    )
