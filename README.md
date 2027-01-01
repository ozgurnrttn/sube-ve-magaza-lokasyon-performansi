# Şube ve Mağaza Lokasyon Performansı

Ekvador'da 54 şubeli bir market zincirinin 4,6 yıllık gerçek satış kaydıyla lokasyon performansı
analizi. Ana teslimat tek dosyalık, çevrimdışı çalışan bir HTML rapordur.

| | |
|---|---|
| Rapor | `rapor.html` (~178 KB, Türkçe, mobil uyumlu, 14 bölüm, 13 gömülü SVG) |
| Veri | Corporación Favorita — Store Sales (Kaggle), ayrıntısı [VERI.md](VERI.md) |
| Dönem | 01.01.2013 – 15.08.2017 · 1 684 gün |
| Hacim | 3 000 888 ham satır · 83 606 açık şube-gün · 54 şube · 16 eyalet · 33 kategori |
| Çalıştırma | `python -P kod/01_incele.py veri` … `python -P kod/07_rapor.py` |

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | 54 şubeli bir market zincirinde hangi şubenin gerçekten iyi, hangisinin zayıf olduğunu adil biçimde karşılaştırmak. |
| **Yaklaşım** | Ekvador'daki zincirin 4,6 yıllık 3 milyon satırlık satış kaydında önce ölçüm sorusunu çözdüm, sonra şubeleri açık gün başına ve ortak bir zaman penceresinde, eş gruplar içinde karşılaştırdım. |
| **Bulgu** | Veri setindeki “satış” alanı para değil miktar; bu yüzden beş KPI hesaplanamıyor. Toplam hacimle yapılan sıralama ile açık gün başına sıralama arasında 15 sıraya varan fark var. |
| **Önerilen aksiyon** | Şubeleri açık gün başına ve eş grup içinde karşılaştırmak; düşük sepetli 15 şubede çapraz yerleşim, eksik kategorili 12 şube-kategori çiftinde raf testi gibi beş öneriyi kontrol gruplu deney olarak uygulamak. |

Ayrıntılı anlatım: [ozgurnurettinozturk.com/projeler/sube-ve-magaza-lokasyon-performansi](https://ozgurnurettinozturk.com/projeler/sube-ve-magaza-lokasyon-performansi)
<!-- /ozet -->

## Çalıştırma

Önce veriyi indir ([VERI.md](VERI.md)), sonra proje kökünden sırayla:

```
python -P kod/01_incele.py veri     # yapı, bütünlük, boşluk raporu (ekrana)
python -P kod/02_hazirla.py veri    # 8 hazırlık kararı -> cikti/gun.pkl, kategori.pkl, hazirlik.json
python -P kod/03_kpi.py             # KPI tanımları ve şube tablosu -> cikti/kpi.json, sube.pkl
python -P kod/04_kirilim.py         # bölge, tip, dönem, kategori, davranış grupları
python -P kod/05_firsat.py          # bulgular ve test edilebilir öneriler
python -P kod/06_grafik.py          # 13 SVG -> cikti/grafik.json
python -P kod/07_rapor.py           # rapor.html
```

`kod/_ek.py` Türkçe sayı eki üretecidir (`%54,0'ını` gibi), `kod/stil.css` raporun stil dosyasıdır;
ikisi de `07_rapor.py` tarafından okunur. Gereken paketler: pandas, numpy, scipy, scikit-learn.

## Yöntem notları

**1 · `sales` alanı para değil, miktar.** Raporun çıkış noktası bu. Kesirli değerler yalnızca
tartıyla satılan kategorilerde görülüyor (MEATS %99,9, POULTRY %99,9, PRODUCE %80,3, DELI %69,4);
paketli 24 kategorinin hiçbirinde tek bir küsurat yok. Para olsaydı hepsinde olurdu. Bu yüzden
parasal ciro, sepet tutarı, dönüşüm oranı ve metrekare başına satış **hesaplanmadı** — formülleri
ve her biri için eksik olan alan raporda yazılı, sayıları boş.

**2 · Açılış öncesi günler kapalı gün değildir.** Sıfır satışlı şube-günlerin büyük kısmı şubenin
henüz var olmadığı günlere ait. 8 şube 2013'ten sonra açılmış (en geci 52 numaralı şube,
20.04.2017). Bu günler analizden tamamen çıkarıldı; kalan 601 sıfır gün gerçek kapalı gün olarak
ele alındı (405'i 1 Ocak dışında, 6 şubede beş günden uzun kesintisiz blok — en uzunu 110 gün).

**3 · Toplam hacimle sıralamanın etkisi ölçüldü.** Tüm geçmişin toplamına göre sıra ile ortak
pencerede günlük işleme göre sıra arasında ortalama 4,3, en fazla 15 sıra fark var; 19 şube beş
sıradan fazla oynuyor. Tüm karşılaştırmalar açık gün paydasıyla ve ortak pencerede (10.10.2015 –
15.08.2017) yapıldı.

**4 · Küçük örneklemde sıralama yok.** Şube 52'nin yalnızca 118 açık günü var ve bu günler sadece
2017 Nisan–Ağustos'u kapsıyor; sıralamalara alınmadı, ayrı gösterildi. Üyesi üçten az olan
kümelerde küme endeksi hesaplanmadı.

**5 · Benzer mağaza grupları ve zayıflığı.** Zincirin kendi `cluster` alanı belgelenmemiş ve 4
küme tek şubeli. Davranışa dayalı kendi gruplamamı kurdum (Ward hiyerarşik kümeleme, 6
standartlaştırılmış özellik, k silhouette ile seçildi). Seçilen k=3'te silhouette 0,284 — zayıftan
ortaya bir ayrışma. Bu rapora açıkça yazıldı; gruplar kesin sınıf olarak sunulmadı.

**6 · Harita çizilmedi.** Veri setinde koordinat, adres veya posta kodu yok; yalnızca şehir ve
eyalet adı var. Nokta haritası üretmek olmayan bir kesinlik uydurmak olurdu. Bölge analizi eyalet
düzeyinde yapıldı ve şube düzeyinde hiçbir konum ifşa edilmedi.

**7 · Nedensellik iddiası yok.** Promosyon yoğunluğu ile işlem arasındaki 0,707'lik şubeler arası
korelasyon raporda açıkça bir tuzak olarak işaretlendi (ters nedensellik). 16 Nisan 2016 depreminde
beklenen bölgesel fark **bulunamadı** (deprem bölgesi %5,6, diğerleri %5,0) ve bu boş sonuç olduğu
gibi yazıldı. Beş aksiyon önerisinin hepsi hipotez + test tasarımı biçiminde; hiçbirinde kazanç
vaadi yok.

## Dosyalar

| Yol | İçerik |
|---|---|
| `rapor.html` | ana teslimat, tek dosya, çevrimdışı |
| `kod/01_incele.py` … `07_rapor.py` | yedi aşamalı boru hattı |
| `kod/_ek.py`, `kod/stil.css` | Türkçe sayı eki üreteci, stil dosyası |
| `cikti/*.json` | ara çıktılar; rapor bunlardan üretilir |
| `cikti/*.pkl` | büyük ara dosyalar — depoya alınmaz, boru hattı yeniden üretir |
| `requirements.txt` | gereken paketler |
| `veri/` | ham CSV'ler — **yerel, paylaşılmaz** |

## Sınırlamalar

Raporun 14. bölümü bunları ayrıntılı yazıyor. Özetle: para, ziyaretçi, metrekare, saat, personel
ve rekabet verisi yok; müşteri profili ve fiziksel bağlam ölçülmemiş; tek zincir, tek ülke,
2013–2017. Şubeler arası 8 kata varan işlem farkının ne kadarının lokasyondan, ne kadarının mağaza
büyüklüğünden geldiği bu veriyle ayrılamıyor.
