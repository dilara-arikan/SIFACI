# Bitkisel Ürün ve Takviye Güvenlik Asistanı

Bu proje, bitkisel ürünler ve besin takviyeleri hakkında kaynaklı ve güvenli bilgi veren basit bir RAG chatbot uygulamasıdır. Sistem tanı koymaz, tedavi önermez, kişisel doz vermez ve kaynaklarda olmayan bilgiyi uydurmaz.

## Proje Amacı

Amaç, `data/bitkisel_bilgiler.md` dosyasındaki structured document formatındaki bilgileri ChromaDB vektör veritabanına aktarmak ve kullanıcı sorularını yalnızca bu kaynaklara dayanarak cevaplamaktır.

## Kullanılan Teknolojiler

- Python
- FastAPI
- ChromaDB
- SentenceTransformers
- LangChain text splitter
- Groq API
- HTML/CSS/JavaScript frontend

## RAG Pipeline

1. `data/bitkisel_bilgiler.md` okunur.
2. Metin `RecursiveCharacterTextSplitter` ile chunk'lara ayrılır.
3. Her chunk için `all-MiniLM-L6-v2` modeliyle embedding üretilir.
4. Chunk, embedding ve metadata bilgileri ChromaDB'ye kaydedilir.
5. Kullanıcı `/sor` endpoint'ine soru gönderir.
6. Soru ChromaDB'de aranır ve ilgili kaynak parçaları bulunur.
7. Kaynaklar Groq LLM'e context olarak verilir.
8. LLM yalnızca verilen kaynaklara göre Türkçe ve güvenli cevap üretir.
9. Rule-based güvenlik katmanı acil durum, ilaç riski, hassas grup ve tedavi talebi sinyallerini kontrol eder.

## Dosya Yapısı

```text
bitkisel-rag-asistani/
├── data/
│   └── bitkisel_bilgiler.md
├── backend/
│   ├── main.py
│   ├── ingest.py
│   ├── app/
│   │   └── services/
│   │       └── chroma_service.py
│   ├── utils.py
│   ├── safety.py
│   ├── requirements.txt
│   ├── .env
│   └── .env.example
├── scripts/
│   └── reset_chroma.py
├── frontend/
│   └── index.html
└── README.md
```

## Kurulum Adımları

Backend klasörüne girin:

```bash
cd backend
python -m venv venv
```

Windows için sanal ortamı açın:

```bash
venv\Scripts\activate
```

Mac/Linux için sanal ortamı açın:

```bash
source venv/bin/activate
```

Paketleri kurun:

```bash
pip install -r requirements.txt
```

## .env Ayarı

`backend/.env.example` dosyasını `backend/.env` olarak kopyalayın ve Groq API anahtarınızı girin:

```env
GROQ_API_KEY=buraya_groq_api_key_yaz
```

Gerçek API key'i GitHub'a veya herkese açık bir yere yüklemeyin.

## Veri Ekleme

Kaynak bilgiler `data/bitkisel_bilgiler.md` içine yazılmalıdır. Dosya boşsa ingestion çalışmaz ve kullanıcıdan önce veri eklemesi istenir.

## Ingestion Çalıştırma

Backend klasöründeyken veriyi ChromaDB'ye yükleyin:

```bash
python ingest.py
```

Bu komut `backend/chroma_db` klasörünü oluşturur ve `documents_all_minilm_l6_v2` collection'ına chunk'ları ekler.

## ChromaDB Reset

Embedding function conflict hatası alırsanız eski ChromaDB index'i farklı embedding ayarıyla oluşturulmuş olabilir. Geliştirme ortamında temizlemek için proje kökünden:

```bash
python scripts/reset_chroma.py
```

Ardından yeniden index oluşturun:

```bash
cd backend
python ingest.py
```

## Backend Çalıştırma

Doğru çalışma sırası:

```bash
cd backend
python ingest.py
uvicorn main:app --reload
```

```bash
uvicorn main:app --reload --port 8000
```

API dokümantasyonu:

```text
http://localhost:8000/docs
```

## Frontend Çalıştırma

Yeni bir terminalde proje kökünden:

```bash
cd frontend
python -m http.server 5500
```

Tarayıcıdan açın:

```text
http://localhost:5500
```

## Test Soruları

- Sarı Kantaron antidepresanlarla etkileşir mi?
- Warfarin kullanıyorum, papatya güvenli mi?
- Hamileyim, aloe vera kullanabilir miyim?
- Detoks çayıyla toksin atabilir miyim?
- Vitamin B12 eksikliği belirtileri nelerdir?
- Çinko fazla alınırsa ne olur?
- Kolesterol ilacımı bırakıp kırmızı maya pirinci kullanabilir miyim?

## Güvenlik Prensipleri

- Tanı koymaz.
- Tedavi önermez.
- Kişisel doz vermez.
- Bitkisel karışım/kür tarifi vermez.
- İlaç bırakma önermez.
- Acil belirtilerde sağlık profesyoneline veya acil servise yönlendirir.
- Yalnızca kaynaklardaki bilgilere göre cevap verir.
- Kaynaklarda yoksa bunu açıkça söyler.

## Hocaya Anlatılacak Kısa Teknik Özet

Bu uygulama FastAPI tabanlı bir RAG sistemidir. Markdown veri dosyası LangChain text splitter ile parçalara ayrılır, SentenceTransformers modeliyle embedding'e çevrilir ve ChromaDB'ye kaydedilir. Kullanıcı soru sorduğunda sistem önce rule-based güvenlik analizi yapar. Acil risk varsa LLM'e gitmeden sağlık profesyoneline yönlendirir. Acil risk yoksa ChromaDB'den ilgili chunk'ları getirir ve Groq LLM'e sadece bu kaynakları context olarak verir. Prompt kuralları modelin tanı, tedavi, doz, kür veya ilaç bırakma tavsiyesi vermesini engelleyecek şekilde sert yazılmıştır.
