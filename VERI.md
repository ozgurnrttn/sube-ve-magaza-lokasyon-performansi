# Veri seti

**Corporación Favorita — Store Sales (Time Series Forecasting)**
https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data

Ekvador merkezli Favorita market zincirinin gerçek satış kaydı. Anonimleştirilmemiş: şehir ve
eyalet adları açık, şubeler numarayla anılıyor.

| Dosya | Boyut | İçerik |
|---|---|---|
| `train.csv` | 122 MB | `date`, `store_nbr`, `family`, `sales`, `onpromotion` — 3 000 888 satır, 2013-01-01 → 2017-08-15 |
| `stores.csv` | 1,4 KB | `store_nbr`, `city`, `state`, `type`, `cluster` — 54 şube, 22 şehir, 16 eyalet |
| `transactions.csv` | 1,5 MB | `date`, `store_nbr`, `transactions` — günlük işlem (fiş) sayısı |
| `holidays_events.csv` | 22 KB | ulusal / bölgesel / yerel tatiller, taşınan tatiller, telafi iş günleri |
| `oil.csv` | 21 KB | günlük WTI petrol fiyatı |
| `test.csv`, `sample_submission.csv` | — | yarışma dosyaları, bu projede kullanılmadı |

## İndirme

Kaggle hesabı ve `~/.kaggle/credentials.json` gerekir; yarışma kurallarının bir kez kabul edilmesi
gerekebilir.

```
mkdir -p veri
python -m kaggle competitions download -c store-sales-time-series-forecasting -p veri
cd veri && unzip store-sales-time-series-forecasting.zip && rm store-sales-time-series-forecasting.zip
```

## Lisans ve kullanım

Kaggle yarışma kurallarına tabi: araştırma ve kişisel kullanım serbest, **ham verinin yeniden
dağıtımı değil**. Bu yüzden:

- `veri/` klasörü yereldir, depoya veya siteye konmaz.
- `rapor.html` tek bir ham satır içermez; yalnızca toplulaştırılmış sonuçlar yayımlanır.
- Ham dosyalar indirilen veri olarak güvenilmez kabul edilir: betikler `kod/` altında durur,
  veri yolu komut satırı argümanı olarak geçirilir, Python `-P` ile çalıştırılır.

## Bu veride olmayan alanlar

Projenin doğal olarak beklediği ama veri setinde **bulunmayan** alanlar. Hiçbiri uydurulmadı;
rapor bunları formülleriyle tanımlayıp sayı üretmedi.

- **Fiyat / tutar** — `sales` alanı para değil miktar (kanıt: kesirli değerler yalnızca tartıyla
  satılan kategorilerde; paketli 24 kategoride tek bir küsurat yok). Parasal ciro, sepet tutarı,
  marj ve kârlılık hesaplanamaz.
- **Ziyaretçi sayısı (footfall)** — `transactions` fiş sayısıdır, ziyaretçi değil. Dönüşüm oranı yok.
- **Mağaza alanı (m²)** — metrekare başına satış yok.
- **Konum koordinatı** — enlem/boylam, adres, posta kodu yok. Bu yüzden nokta haritası çizilmedi;
  bölge analizi eyalet adları üzerinden yapıldı.
- **Çalışma saatleri / saat kırılımı** — saat bazlı yoğunluk analizi yapılamaz.
- **Personel, maliyet, stok tükenmesi** — operasyonel verimlilik ölçülemez.
- **`type` ve `cluster` tanımları** — alanlar var ama ne anlama geldikleri belgelenmemiş.
