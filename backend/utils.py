"""
Groq API yardimci fonksiyonlari.

Bu dosyada LLM ile konusma tek bir fonksiyona indirildi. Boylece FastAPI
tarafi sadece sistem mesaji ve kullanici sorusunu hazirlar; API ayrintilari
burada kalir.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# .env dosyasini backend klasorunden yukleriz. Kullanici uygulamayi farkli
# klasorden calistirsa bile API anahtari dogru yerden okunur.
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH)


def llm_yanit(sistem_mesaji: str, kullanici_sorusu: str) -> str:
    """
    Groq uzerinden dusuk sicaklikli, kontrollu bir LLM cevabi uretir.

    Args:
        sistem_mesaji: Modelin uymasi gereken kati kurallar.
        kullanici_sorusu: Context ile birlikte modele verilecek kullanici girdisi.

    Returns:
        Modelin urettigi metin cevap.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return (
            "GROQ_API_KEY bulunamadi. Lutfen backend/.env dosyasina "
            "GROQ_API_KEY=... satirini ekleyin."
        )

    try:
        # Groq istemcisi API anahtari ile olusturulur.
        client = Groq(api_key=api_key)

        # Dusuk temperature, saglik alaninda daha tutarli ve az yaratici cevap icin secildi.
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": sistem_mesaji},
                {"role": "user", "content": kullanici_sorusu},
            ],
            temperature=0.1,
            max_tokens=700,
        )

        return completion.choices[0].message.content.strip()
    except Exception as hata:
        # API veya ag hatalarini kullaniciya anlasilir bicimde dondururuz.
        return f"LLM cevabi alinirken hata olustu: {hata}"
