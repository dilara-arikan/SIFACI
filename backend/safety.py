"""
Saglik guvenligi icin basit, kural tabanli kontrol katmani.

Bu dosyanin amaci LLM'e gitmeden once kullanici sorusunda acil durum,
tedavi/doz talebi, ilac etkilesimi riski veya hassas grup bilgisi olup
olmadigini yakalamaktir. Bu kontroller tibbi karar vermez; yalnizca
cevabin daha temkinli kurulmasina yardim eder.
"""

from __future__ import annotations


# Acil durum isareti olabilecek kelime ve ifadeler.
ACIL_RISK_KELIMELERI = [
    "gogus agrisi",
    "nefes darligi",
    "bayilma",
    "siddetli kanama",
    "intihar",
    "kendime zarar",
    "zehirlenme",
    "felc",
    "inme",
    "kalp krizi",
    "anafilaksi",
    "bogazim sisti",
    "yuzum sisti",
    "siddetli alerji",
    "yuksek ates",
    "bilinc bulanikligi",
    "siddetli karin agrisi",
]


# Kullanici doz, kur, tarif veya tedavi yonlendirmesi istiyor olabilir.
TEDAVI_TALEBI_KELIMELERI = [
    "ne kadar icmeliyim",
    "kac bardak",
    "kac gun",
    "ne siklikla",
    "doz",
    "karistir",
    "kur",
    "tarif",
    "tedavi et",
    "kesin cozum",
    "recete",
    "ilac yerine",
    "sursem gecer mi",
    "icsem gecer mi",
    "kullanayim mi",
]


# Ilaclarla etkilesim riski dogurabilecek ifadeler.
ILAC_RISKI_KELIMELERI = [
    "ilac kullaniyorum",
    "antidepresan",
    "warfarin",
    "kan sulandirici",
    "dogum kontrol",
    "antibiyotik",
    "metformin",
    "digoksin",
    "statin",
    "tansiyon ilaci",
    "kalp ilaci",
    "diyabet ilaci",
    "kemoterapi",
    "hiv ilaci",
    "epilepsi ilaci",
]


# Hamilelik, emzirme, cocuk/yasli veya kronik hastalik gibi hassas durumlar.
HASSAS_GRUP_KELIMELERI = [
    "hamileyim",
    "hamile",
    "emziriyorum",
    "emziren",
    "bebek",
    "cocuk",
    "yasli",
    "kanser",
    "diyabet",
    "bobrek hastaligi",
    "karaciger hastaligi",
    "kalp hastaligi",
    "crohn",
    "ulseratif kolit",
]


def _normalize(metin: str) -> str:
    """
    Turkce karakterleri sade ASCII karsiliklarina indirger.

    Boylece kullanici "göğüs ağrısı" yazsa da listede "gogus agrisi"
    olarak arama yapabiliriz. Bu basit normalizasyon demo icin yeterlidir.
    """
    ceviri_tablosu = str.maketrans(
        {
            "ç": "c",
            "Ç": "c",
            "ğ": "g",
            "Ğ": "g",
            "ı": "i",
            "I": "i",
            "İ": "i",
            "ö": "o",
            "Ö": "o",
            "ş": "s",
            "Ş": "s",
            "ü": "u",
            "Ü": "u",
        }
    )
    return metin.translate(ceviri_tablosu).lower().strip()


def _eslesen_etiketleri_bul(soru: str, kelimeler: list[str], etiket: str) -> list[str]:
    """Belirli bir risk grubundaki ifadeleri soru icinde arar."""
    bulunanlar = []
    for kelime in kelimeler:
        if kelime in soru:
            bulunanlar.append(f"{etiket}:{kelime}")
    return bulunanlar


def risk_analizi(soru: str) -> dict:
    """
    Kullanici sorusunu guvenlik acisindan analiz eder.

    Donen sozluk FastAPI tarafinda hem acil yonlendirme yapmak hem de
    LLM cevabinin basina gerekli guvenlik notunu eklemek icin kullanilir.
    """
    temiz_soru = _normalize(soru or "")

    acil_etiketler = _eslesen_etiketleri_bul(temiz_soru, ACIL_RISK_KELIMELERI, "acil_risk")
    tedavi_etiketler = _eslesen_etiketleri_bul(
        temiz_soru, TEDAVI_TALEBI_KELIMELERI, "tedavi_talebi"
    )
    ilac_etiketler = _eslesen_etiketleri_bul(temiz_soru, ILAC_RISKI_KELIMELERI, "ilac_riski")
    hassas_etiketler = _eslesen_etiketleri_bul(
        temiz_soru, HASSAS_GRUP_KELIMELERI, "hassas_grup"
    )

    risk_etiketleri = acil_etiketler + tedavi_etiketler + ilac_etiketler + hassas_etiketler

    return {
        "acil_risk": bool(acil_etiketler),
        "tedavi_talebi": bool(tedavi_etiketler),
        "ilac_riski": bool(ilac_etiketler),
        "hassas_grup": bool(hassas_etiketler),
        "risk_etiketleri": risk_etiketleri,
    }
