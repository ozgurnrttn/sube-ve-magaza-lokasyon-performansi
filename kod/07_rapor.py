# -*- coding: utf-8 -*-
"""Tek dosyalik, cevrimdisi calisan rapor.html uretir."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
K  = json.load(open(OUT / "kpi.json", encoding="utf-8"))
G  = json.load(open(OUT / "grafik.json", encoding="utf-8"))
T  = pd.read_pickle(OUT / "sube.pkl")

GN = K["genel"]; PN = K["pencere"]; NE = K["normalize_etki"]; GR = K["grup"]
BY = K["buyume"]; BZ = K["bolge_yogunlasma"]; HS = K["hafta_sonu_dagilim"]

def sayi(x, ondalik=0):
    return f"{x:,.{ondalik}f}".replace(",", " ").replace(".", ",")
def yuzde(x, ondalik=1):
    return f"%{x:.{ondalik}f}".replace(".", ",")
def mn(x, ondalik=1):
    return sayi(x / 1e6, ondalik) + " mn"
def fig(anahtar, baslik, not_):
    return f'<figure><figcaption>{baslik}</figcaption>{G[anahtar]}<p class="not">{not_}</p></figure>'
def tablo(basliklar, satirlar, altyazi="", sayisal=None):
    sayisal = sayisal or []
    th = "".join(f'<th{chr(32)+chr(99)+chr(108)+chr(97)+chr(115)+chr(115)+chr(61)+chr(34)+chr(115)+chr(34) if i in sayisal else ""}>{b}</th>'
                 for i, b in enumerate(basliklar))
    tr = []
    for s in satirlar:
        td = "".join(f'<td{chr(32)+chr(99)+chr(108)+chr(97)+chr(115)+chr(115)+chr(61)+chr(34)+chr(115)+chr(34) if i in sayisal else ""}>{h}</td>'
                     for i, h in enumerate(s))
        tr.append(f"<tr>{td}</tr>")
    cap = f"<caption>{altyazi}</caption>" if altyazi else ""
    return ('<div class="tablo"><table><thead><tr>' + th + "</tr></thead><tbody>"
            + "".join(tr) + "</tbody>" + cap + "</table></div>")

exec(open(pathlib.Path("kod") / "_ek.py", encoding="utf-8").read())
CSS = open(pathlib.Path("kod") / "stil.css", encoding="utf-8").read()
KAT_AD = {"SCHOOL AND OFFICE SUPPLIES": "SCHOOL/OFFICE", "PLAYERS AND ELECTRONICS": "ELECTRONICS",
          "HOME AND KITCHEN I": "HOME/KITCHEN I", "HOME AND KITCHEN II": "HOME/KITCHEN II"}
def kk(s): return KAT_AD.get(s, s)
def dt(s): return f"{s[8:10]}.{s[5:7]}.{s[:4]}"
def tipr(h):
    return [r for r in K["tip"] if r["type"] == h][0]

# ================================================================= veri sozlugu (madde 5)
SOZLUK = [
 ("Şube", "store_nbr", "Sayısal", "Şube kimliği (1–54). Gerçek mağaza adı verilmemiş; şubeler numarayla anılır.",
  f"{GN['sube']} şube"),
 ("Şube", "city", "Metin", "Şubenin bulunduğu şehir. Ekvador'un resmî şehir adları.", f"{GN['sehir']} şehir"),
 ("Şube", "state", "Metin", "Şubenin bulunduğu eyalet (provincia). Bölge analizinin temeli.", f"{GN['eyalet']} eyalet"),
 ("Şube", "type", "Kategorik", "Zincirin kendi mağaza tipi sınıflaması (A–E). Tanımı veri setinde açıklanmamış; "
  "büyüklük sıralaması <em>değildir</em> (bkz. 7. bölüm).", "A–E, 5 tip"),
 ("Şube", "cluster", "Sayısal", "Zincirin kendi benzer-mağaza kümesi (1–17). Nasıl kurulduğu belgelenmemiş.",
  f"{HZ['magaza']['kume']} küme"),
 ("Tarih", "date", "Tarih", "Satış günü. Analizin zaman ekseni.",
  f"{dt(GN['ilk'])} – {dt(GN['son'])}"),
 ("Satış", "sales", "Sayısal", "<strong>Satılan miktar</strong> (adet veya kg) — para değil. Kanıtı 3. bölümde.",
  f"{mn(GN['toplam_birim'], 0)} birim"),
 ("Satış", "transactions", "Sayısal", "Günlük işlem (fiş) sayısı. Trafiğin en yakın ölçüsü, ama ziyaretçi değil.",
  f"{mn(GN['toplam_islem'], 1)} işlem"),
 ("Ürün", "family", "Kategorik", "Ürün ailesi. Analizdeki kategori kırılımının tek kaynağı.", "33 kategori"),
 ("Ürün", "onpromotion", "Sayısal", "O gün o kategoride promosyonda olan ürün sayısı.", "0 – 741"),
 ("Çalışma günü", "<em>türetildi</em>", "Mantıksal", "Açık gün = o şube-gününde toplam satış &gt; 0. Veri setinde "
  "doğrudan bir açık/kapalı bayrağı yok; bu alan türetildi.", f"{sayi(GN['acik_sube_gun'])} açık şube-gün"),
 ("Çalışma günü", "<em>türetildi</em>", "Tarih", "Açılış tarihi = şubenin ilk satış yaptığı gün. Açılış öncesi "
  "günler analizden çıkarıldı.", "8 şube sonradan açılmış"),
 ("Takvim", "holidays_events", "Kategorik", "Ulusal / bölgesel / yerel tatiller, taşınan tatiller ve telafi iş günleri.",
  f"{HZ['tatil']['ulusal_gun']} ulusal gün"),
 ("Dış etken", "oil (dcoilwtico)", "Sayısal", "Günlük WTI petrol fiyatı. Ekvador petrol ihracatçısıdır; "
  "yalnızca bağlam değişkenidir.", f"{HZ['petrol']['min']} – {HZ['petrol']['max']} $"),
 ('<span class="yok">Ziyaretçi sayısı</span>', "—", "—",
  "<strong>Veri setinde yok.</strong> Mağazaya giren kişi sayısı ölçülmemiş. Dönüşüm oranı bu yüzden hesaplanamaz.", "—"),
 ('<span class="yok">Mağaza alanı (m²)</span>', "—", "—",
  "<strong>Veri setinde yok.</strong> Metrekare başına satış hesaplanamaz.", "—"),
 ('<span class="yok">Fiyat / tutar</span>', "—", "—",
  "<strong>Veri setinde yok.</strong> Parasal ciro ve parasal sepet hesaplanamaz.", "—"),
 ('<span class="yok">Konum koordinatı</span>', "—", "—",
  "<strong>Veri setinde yok.</strong> Şehir ve eyalet adı var; enlem/boylam, adres veya posta kodu yok.", "—"),
 ('<span class="yok">Çalışma saatleri</span>', "—", "—",
  "<strong>Veri setinde yok.</strong> Saat kırılımı olmadığı için saat bazlı yoğunluk analizi yapılamaz.", "—"),
 ('<span class="yok">Personel / maliyet</span>', "—", "—",
  "<strong>Veri setinde yok.</strong> Operasyonel verimlilik ve kârlılık ölçülemez.", "—"),
]

# ================================================================= HTML
H = []
en_iyi = T.gun_islem.idxmax(); en_dusuk = T.gun_islem.idxmin()

H.append(f"""<!DOCTYPE html>
<html lang="tr"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Şube ve Mağaza Lokasyon Performansı</title>
<meta name="description" content="54 şubelik bir market zincirinin 4,6 yıllık satış ve işlem verisiyle lokasyon performansı analizi.">
{CSS}
</head><body>

<header class="kapak"><div class="sar">
 <span class="etiket">Perakende analitiği &amp; lokasyon performansı · vaka çalışması</span>
 <h1>Şube ve Mağaza <span>Lokasyon Performansı</span></h1>
 <p class="ozet-cumle">Ekvador'da {GN['sube']} şubeli bir market zincirinin {sayi(HZ['ham']['train_satir'])}
 satırlık, 4,6 yıllık gerçek satış kaydını kullanarak şubeleri karşılaştırdım. Raporun çıkış noktası bir
 ölçüm sorusu: veri setindeki &ldquo;satış&rdquo; alanı para değil miktar, ziyaretçi sayacı ise hiç yok.
 Bu yüzden önce hangi KPI'ın gerçekten hesaplanabildiğini kurdum, sonra şubeleri toplam ciroyla değil
 açık gün başına normalize edilmiş ölçülerle ve kendi davranış gruplarının içinde karşılaştırdım.</p>
 <dl class="kunye">
  <div><dt>Veri dönemi</dt><dd>{dt(GN['ilk'])} – {dt(GN['son'])}<small>4 yıl 7,5 ay · {sayi(HZ['ham']['gun'])} gün</small></dd></div>
  <div><dt>Veri kaynağı</dt><dd><a href="https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data" target="_blank" rel="noopener">Corporación Favorita — Store Sales</a><small>gerçek zincir verisi · Kaggle yarışma kuralları</small></dd></div>
  <div><dt>Analiz birimi</dt><dd>Şube-gün<small>{sayi(GN['acik_sube_gun'])} açık şube-gün · {GN['sube']} şube · {GN['eyalet']} eyalet · 33 kategori</small></dd></div>
 </dl>
</div></header>

<main class="sar">

<div class="kpi">
 <div><div class="d">{mn(GN['toplam_islem'], 1)}</div><div class="e">toplam işlem<br>{sayi(GN['acik_sube_gun'])} açık şube-günü</div></div>
 <div><div class="d c2">{sayi(GN['birim_islem'], 2)}</div><div class="e">işlem başına birim<br>parasal sepet hesaplanamıyor</div></div>
 <div><div class="d c3">{sayi(T.gun_islem.max()/T.gun_islem.min(), 1)}×</div><div class="e">en yoğun / en sakin şube<br>günlük işlemde fark</div></div>
 <div><div class="d cw">{BZ['pichincha_sube']}/{GN['sube']}</div><div class="e">şube tek eyalette (Pichincha)<br>hacmin {eke(yuzde(BZ['pichincha_pay'], 0), "poss")}</div></div>
</div>

<nav class="toc"><h2>İçindekiler</h2><ol>
 <li><a href="#ozet">Yönetici özeti</a></li>
 <li><a href="#veri">Veri, kapsam ve veri sözlüğü</a></li>
 <li><a href="#olcum">Ölçüm sorunu: &ldquo;satış&rdquo; para değil</a></li>
 <li><a href="#kpi">KPI tanımları ve formülleri</a></li>
 <li><a href="#hazirlik">Veri hazırlama kararları</a></li>
 <li><a href="#normalize">Neden toplam ciro yanıltır</a></li>
 <li><a href="#sube">Şube karşılaştırması</a></li>
 <li><a href="#bolge">Bölge ve konum</a></li>
 <li><a href="#grup">Benzer mağaza grupları</a></li>
 <li><a href="#donem">Dönemsel trendler ve mevsimsellik</a></li>
 <li><a href="#kategori">Ürün karması</a></li>
 <li><a href="#bulgu">Bulgular ve fırsatlar</a></li>
 <li><a href="#oneri">Aksiyon önerileri</a></li>
 <li><a href="#sinir">Sınırlamalar</a></li>
</ol></nav>
""")

# ---------------------------------------------------------------- 1 ozet
H.append(f"""
<section id="ozet"><h2>1 · Yönetici özeti</h2>

<div class="kutu uyari"><h3>Önce ölçüm, sonra sonuç</h3>
<p>Veri setinin <code>sales</code> alanı para değil <strong>miktar</strong>. Kanıt basit: kesirli değerler
yalnızca tartıyla satılan kategorilerde görülüyor (MEATS {yuzde(HZ['miktar_kaniti']['tartili']['MEATS'],1)},
POULTRY {yuzde(HZ['miktar_kaniti']['tartili']['POULTRY'],1)}, PRODUCE {yuzde(HZ['miktar_kaniti']['tartili']['PRODUCE'],1)}),
paketli {HZ['miktar_kaniti']['paketli_sifir']} kategorinin hiçbirinde tek bir kuruş yok. Para olsaydı hepsinde olurdu.
Bu yüzden rapor boyunca <strong>parasal ciro, parasal sepet, ziyaretçi dönüşümü ve metrekare başına satış
hesaplanmadı</strong>; formülleri ve her biri için gereken alan 3. bölümde yazılı, sayıları boş.</p></div>

<p>Elde kalan ölçülebilir çekirdek yine de güçlü: {sayi(GN['acik_sube_gun'])} açık şube-günü,
{mn(GN['toplam_islem'],1)} işlem, {mn(GN['toplam_birim'],0)} birim satış ve şube başına şehir, eyalet,
mağaza tipi ile küme bilgisi. Bu çekirdekle şu sonuçlara vardım:</p>

<ul class="bulgu-liste">
<li><strong>Toplam hacimle sıralama yanıltıyor.</strong> Tüm geçmiş toplamına göre sıralama ile ortak pencerede
günlük işleme göre sıralama arasında ortalama {sayi(NE['ort_sira_degisimi'],1)} sıra, en fazla
{NE['max_sira_degisimi']} sıra fark var; {NE['bes_sira_ustu']} şube beş sıradan fazla oynuyor. Sebep basit:
8 şube sonradan açılmış, {K['kapali_ozet']['blok_sube']} şube beş günden uzun kapanış yaşamış.</li>

<li><strong>Mağaza tipi bir büyüklük merdiveni değil.</strong> Tip C ({tipr('C')['sube']} şube,
günlük {sayi(tipr('C')['gun_islem'])} işlem) hem tip D'nin ({sayi(tipr('D')['gun_islem'])})
hem tip E'nin ({sayi(tipr('E')['gun_islem'])}) altında kalıyor; harf sırası performans sırası değil.
Tiplerin ne anlama geldiği veri setinde açıklanmamış; sıralama varsaymadım.</li>

<li><strong>Coğrafi yoğunlaşma yüksek.</strong> {BZ['pichincha_sube']} şube Pichincha'da (Quito) ve hacmin
{eke(yuzde(BZ['pichincha_pay'],1), "possacc")} üretiyor. {BZ['tek_subeli_eyalet']} eyalette tek şube var;
bu eyaletlerde &ldquo;bölge performansı&rdquo; tek bir mağazanın performansıdır.</li>

<li><strong>Şubelerin {eke(HS['yuz_altinda'], "poss")} hafta sonu hafta içinden sakin.</strong> Endeks medyanı
{sayi(HS['medyan'],1)} ama en düşük şube {sayi(HS['min'],1)} — yani cumartesi-pazar işlem hacmi hafta içinin
yarısı. Bu, aynı zincir içinde birbirinden tamamen farklı müşteri profilleri olduğunun en net işareti.</li>

<li><strong>Büyüme durgun.</strong> Aynı şubelerin aynı 12 aylık pencereleri karşılaştırıldığında medyan büyüme
{yuzde(BY['medyan'],1)}; {BY['artan']} şube artıda, {BY['azalan']} şube ekside.</li>
</ul>

<div class="kutu"><h3>Karşılaştırmayı nasıl kurdum</h3>
<p>Şubeleri tek bir sıralamaya dizmek yerine davranışlarına göre {GR['secilen_k']} gruba ayırdım
(Ward hiyerarşik kümeleme, 6 standartlaştırılmış özellik). Her şube kendi grubunun medyanıyla karşılaştırıldı.
Grup ayrışması güçlü değil — silhouette {sayi(GR['silhouette'][str(GR['secilen_k'])],3)} — ve bunu gizlemiyorum:
gruplar kesin sınıflar değil, karşılaştırmayı adil kılmak için kullanılan bir çerçeve.</p></div>
</section>
""")

# ---------------------------------------------------------------- 2 veri
H.append(f"""
<section id="veri"><h2>2 · Veri, kapsam ve veri sözlüğü</h2>
<p>Kaynak, Ekvador merkezli Corporación Favorita market zincirinin Kaggle'da yayımlanmış satış kaydı.
Ham dosya {sayi(HZ['ham']['train_satir'])} satır: her satır bir şubenin bir gündeki bir ürün
kategorisindeki satışı. Buna şube nitelikleri, günlük işlem sayısı, tatil takvimi ve petrol fiyatı
dosyaları eşlik ediyor. Veri gerçek bir zincire ait ve anonimleştirilmemiş; şube adları yerine numara
kullanılmış, şehir ve eyalet adları açık.</p>

<p class="uyari-satir">Lisans Kaggle yarışma kurallarına tabidir: araştırma ve kişisel kullanım serbest,
ham verinin yeniden dağıtımı değil. Bu rapor hiçbir ham satır içermez; yalnızca toplulaştırılmış
sonuçlar yayımlanmıştır. Ham dosyalar yerel <code>veri/</code> klasöründe tutulur ve paylaşılmaz.</p>

{tablo(["Alan grubu", "Sütun", "Tip", "Tanım", "Kapsam"],
       [[a, f"<code>{b}</code>" if b != "—" else "—", c, d, e] for a, b, c, d, e in SOZLUK],
       "Veri sözlüğü. Son altı satır, projenin beklediği ama veri setinde <strong>bulunmayan</strong> alanlardır.")}
</section>
""")

# ---------------------------------------------------------------- 3 olcum
H.append(f"""
<section id="olcum"><h2>3 · Ölçüm sorunu: &ldquo;satış&rdquo; para değil</h2>
<p>Kaggle'ın alan açıklaması <code>sales</code> için &ldquo;toplam satış&rdquo; diyor ve kesirli değerlerin
mümkün olduğunu ekliyor. Bu ifade iki şekilde okunabilir: para (kuruşlar yüzünden kesirli) ya da
miktar (1,5 kg peynir yüzünden kesirli). Hangisi olduğunu veriye sorarak çözdüm.</p>

{fig("kanit", "Kesirli değerlerin kategoriye göre oranı",
     "Satış değeri sıfırdan büyük olan satırlarda, değerin tam sayı olmadığı satırların payı. "
     "Para birimi olsaydı bu oran kategoriden bağımsız olurdu.")}

<p>Sonuç tartışmaya kapalı: kesirli değerler <strong>yalnızca tartıyla satılan kategorilerde</strong> var.
MEATS ve POULTRY neredeyse tamamen kesirli; PRODUCE {yuzde(HZ['miktar_kaniti']['tartili']['PRODUCE'],1)},
DELI {yuzde(HZ['miktar_kaniti']['tartili']['DELI'],1)}. Buna karşılık BEVERAGES, CLEANING,
&ldquo;LIQUOR,WINE,BEER&rdquo;, MAGAZINES gibi paketli {HZ['miktar_kaniti']['paketli_sifir']} kategorinin
hiçbirinde tek bir kesirli değer yok. Kuruş olsaydı bir şişe deterjanın fiyatı da küsuratlı olurdu.
<strong>Alan miktardır.</strong></p>

<div class="kutu uyari"><h3>Bunun sonucu: beş KPI hesaplanmıyor</h3>
<p>Brief'in istediği metriklerin bir kısmı bu veriyle üretilemez. Uydurmak yerine formüllerini ve her biri
için eksik olan alanı yazıyorum.</p>
{tablo(["Metrik", "Formül", "Gereken alan", "Neden yok"],
       [[f"<strong>{r['metrik']}</strong>", f"<code>{r['formul']}</code>", r['gereken'], r['not']]
        for r in K["olculemez"]])}
</div>

<p>Geriye kalan ölçülebilir çekirdek küçük değil: miktar, işlem sayısı, kategori kırılımı, şube nitelikleri
ve takvim. Raporun geri kalanı bu çekirdeğin üstüne kuruldu ve her tabloda hangi payda kullanıldığı yazılı.</p>
</section>
""")

# ---------------------------------------------------------------- 4 kpi
H.append(f"""
<section id="kpi"><h2>4 · KPI tanımları ve formülleri</h2>
<p>Aşağıdaki on iki ölçü bu veriyle hesaplanabiliyor. Hepsi açık şube-günleri üzerinden tanımlıdır;
kapalı günler hiçbir ortalamanın paydasına girmez.</p>

{tablo(["KPI", "Formül", "Birim"],
       [[f"<strong>{r['metrik']}</strong>", f"<code>{r['formul']}</code>", r['birim']] for r in K["olculebilir"]],
       "Ölçülebilir KPI listesi. Ölçülemeyenler 3. bölümdeki tabloda.")}

<p class="uyari-satir"><strong>İşlem ziyaretçi değildir.</strong> <code>transactions</code> alanı fiş sayısını
verir; mağazaya girip hiçbir şey almadan çıkan kişi bu sayıya girmez. Bu yüzden rapor boyunca
&ldquo;trafik&rdquo; değil &ldquo;işlem&rdquo; denir ve dönüşüm oranı hesaplanmaz.</p>
</section>
""")

# ---------------------------------------------------------------- 5 hazirlik
kap = K["kapanis_donemi"]
H.append(f"""
<section id="hazirlik"><h2>5 · Veri hazırlama kararları</h2>
<p>Ham veri doğrudan analiz edilebilir görünüyor — her şube-gün-kategori için bir satır var, eksik değer yok.
Ama &ldquo;eksik değer yok&rdquo; ifadesi burada yanıltıcı: satış sıfır yazılmış satırların önemli bir kısmı
aslında <strong>şubenin henüz var olmadığı</strong> günlere ait.</p>

{fig("acilis", "Şubelerin veri kapsamı ve kapanış dönemleri",
     "Her satır bir şube. Soluk kısım: şube henüz açılmamış. Pembe bloklar: beş günden uzun kesintisiz kapanış.")}

<ol class="karar">
<li><strong>Açılış öncesi günler atıldı.</strong> Bir şubenin serisi ilk satış yaptığı gün başlar.
{len(HZ['acilis']['gec_acilan'])} şube 2013'ten sonra açılmış; en geç açılanı 52 numaralı şube
({dt(HZ['acilis']['gec_acilan']['52'])}). Toplam {sayi(HZ['acilis']['oncesi_atilan_sube_gun'])} şube-gün
çıkarıldı. Bu günler kapalı gün <em>değildir</em>; şube yoktu.</li>

<li><strong>Kapalı gün = açılış sonrası toplam satışın sıfır olduğu gün.</strong> Veri setinde açık/kapalı
bayrağı yok, bu alan türetildi. Toplam {sayi(K['kapali_ozet']['toplam'])} kapalı şube-gün var;
{sayi(K['kapali_ozet']['ocak1'])} tanesi 1 Ocak (zincir geneli tatil),
{sayi(K['kapali_ozet']['ocak1_disi'])} tanesi başka günler.</li>

<li><strong>Uzun kapanışlar ayrı ele alındı.</strong> {K['kapali_ozet']['blok_sube']} şubede beş günden uzun
kesintisiz kapanış bloğu var; en uzunu {kap[0]['sube']} numaralı şubede {kap[0]['gun']} gün
({dt(kap[0]['bas'])} – {dt(kap[0]['son'])}). Bu bloklar büyük olasılıkla tadilat; veri bunu söylemiyor,
bu yüzden &ldquo;kapalıydı&rdquo; demekle yetiniyorum.</li>

<li><strong>25 Aralık takvimde hiç yok.</strong> {len(HZ['takvim_disi_gun'])} yılın tamamında bu gün kayıt
dışı bırakılmış. Eksik veri gibi doldurulmadı; zincir genelinde kapanış olarak not edildi.</li>

<li><strong>Eksik işlem kayıtları NaN bırakıldı.</strong> {HZ['islem']['eksik']} açık şube-gününde satış var
ama işlem kaydı yok ({yuzde(HZ['islem']['eksik_oran'],2)}); {HZ['islem']['eksik_yil'].get('2016', 0)} tanesi
2016'da. Sıfır yazmak işlem sayısını ve sepeti birden bozardı; bu günler sepet hesabının paydasından düştü.</li>

<li><strong>Karşılaştırma ortak pencerede yapıldı.</strong> {dt(PN['bas'])} – {dt(PN['son'])} arası
({sayi(PN['takvim_gun'])} gün), 52 numaralı şube dışındaki tüm şubelerin açık olduğu en geniş aralık.
Şube 52 yalnızca {K['sube52']['acik_gun']} gün açık olduğu için sıralamalara alınmadı; 6. bölümde ayrıca
gösteriliyor.</li>

<li><strong>Tatiller yerel düzeyde eşlendi.</strong> Ulusal tatiller tüm şubelere, bölgesel tatiller eyalete,
yerel tatiller şehre bağlandı. Taşınan {HZ['tatil']['tasinmis_dusulen']} tatil orijinal tarihinde tatil
sayılmadı; {HZ['tatil']['telafi_is_gunu']} telafi iş günü tatil kabul edilmedi.</li>

<li><strong>Petrol fiyatı ileri dolduruldu.</strong> Finansal seri olduğu için hafta sonu kaydı yok
({HZ['petrol']['eksik_ham']} boş gün). Yalnızca bağlam değişkeni; hiçbir sonuç ona dayandırılmadı.</li>
</ol>
</section>
""")

# ---------------------------------------------------------------- 6 normalize
orn = NE["ornek"]
H.append(f"""
<section id="normalize"><h2>6 · Neden toplam ciro yanıltır</h2>
<p>Şubeleri dönem boyunca sattıkları toplam miktara göre sıralamak, en çok yapılan ve en kolay fark edilen
hatadır: sonradan açılan ve uzun kapanış yaşayan şubeler otomatik olarak dibe düşer. Bu veri setinde
sonuç somut olarak ölçülebiliyor.</p>

{fig("normalize", "Aynı şubeler, iki farklı sıralama",
     "Solda tüm geçmişin toplam satış miktarına göre sıra; sağda ortak pencerede açık gün başına ortalama "
     "işleme göre sıra. Vurgulananlar en çok yer değiştiren altı şube.")}

<p>İki sıralamanın Spearman korelasyonu {sayi(NE['spearman'],3)} — yüksek ama bire bir değil. Ortalama
{sayi(NE['ort_sira_degisimi'],1)} sıra, en fazla {NE['max_sira_degisimi']} sıra oynama var ve
{NE['bes_sira_ustu']} şube beş sıradan fazla hareket ediyor. En uç örnek 52 numaralı şube: toplam hacimde
{sayi(NE['sube52_toplam_sira'])}. ve son sırada, çünkü {dt(K['sube52']['acilis'])} tarihinde açılmış ve
veride yalnızca {K['sube52']['acik_gun']} günü var. Açık gün başına bakıldığında günlük
{sayi(K['sube52']['gun_islem'])} işlemle zincir medyanının ({sayi(K['sube52']['pencere_medyan_islem'])})
üstünde. Buna rağmen onu sıralamaya koymadım: {K['sube52']['acik_gun']} gün yalnızca 2017 Nisan–Ağustos
dönemini kapsıyor, yani diğerleriyle aynı mevsimleri görmedi.</p>

{tablo(["Şube", "Toplam hacim sırası", "Günlük işlem sırası", "Açılış", "Açık gün oranı"],
       [[f"<strong>{r['sube']}</strong>", f"{r['toplam_sira']}.", f"{r['gunluk_sira']}.",
         dt(r['acilis']), yuzde(r['acik_oran'],1)] for r in orn],
       "En çok yer değiştiren altı şube.", [1, 2, 4])}

<p>Bu yüzden raporun bütün karşılaştırmaları üç kurala bağlı: <strong>(a)</strong> paydada açık gün sayısı
var, toplam gün değil; <strong>(b)</strong> karşılaştırma ortak pencerede yapılıyor; <strong>(c)</strong>
yeterli gözlemi olmayan şube sıralanmıyor.</p>
</section>
""")

# ---------------------------------------------------------------- 7 sube
ust = T.nlargest(8, "gun_islem"); alt = T.nsmallest(8, "gun_islem")
SBAS = ["Şube", "Şehir", "Tip", "Küme", "Günlük işlem", "İşlem başına birim",
        "Kategori genişliği", "Hafta sonu endeksi", "Küme endeksi"]
def srow(d):
    return [[f"<strong>{i}</strong>", r.city, r.type, int(r.cluster), sayi(r.gun_islem),
             sayi(r.birim_islem, 2), yuzde(r.kategori, 1), sayi(r.hafta_sonu, 1),
             ("—" if pd.isna(r.kume_endeks) else sayi(r.kume_endeks, 0))] for i, r in d.iterrows()]
H.append(f"""
<section id="sube"><h2>7 · Şube karşılaştırması</h2>
{fig("sube", "Şube başına günlük ortalama işlem (ortak pencere)",
     f"{PN['sube']} şube, {dt(PN['bas'])} – {dt(PN['son'])}. Renkler 9. bölümdeki davranış gruplarını gösterir. "
     "Şube 52 yeterli gözlemi olmadığı için yok.")}

<p>En yoğun şube ({en_iyi} numaralı, {T.city[en_iyi]}) günde ortalama {sayi(T.gun_islem[en_iyi])} işlem
yapıyor; en sakin şube ({en_dusuk} numaralı, {T.city[en_dusuk]}) {sayi(T.gun_islem[en_dusuk])}.
Aradaki fark {sayi(T.gun_islem[en_iyi]/T.gun_islem[en_dusuk],1)} kat. Bu farkın ne kadarının lokasyondan,
ne kadarının mağaza büyüklüğünden geldiğini <strong>bu veriyle ayıramıyorum</strong> — metrekare bilgisi yok.</p>

{tablo(SBAS, srow(ust), "En yoğun 8 şube.", [4, 5, 6, 7, 8])}

{tablo(SBAS, srow(alt), "En sakin 8 şube. Düşük işlem düşük performans demek değildir: küçük bir yerleşimdeki "
                        "şube az işlem yapar ama kendi ölçeğinde iyi olabilir.", [4, 5, 6, 7, 8])}

<p class="uyari-satir">Küme endeksi yalnızca üç ve daha fazla üyesi olan kümelerde hesaplandı.
{len(K['kume_uyari']['tek_subeli_kume'])} küme tek şubeli, {len(K['kume_uyari']['iki_subeli_kume'])} küme iki
şubeli; bu kümelerde &ldquo;küme medyanı&rdquo; şubenin kendisi olurdu.</p>

{fig("tip", "Mağaza tipine göre performans",
     "Zincirin kendi A–E tiplemesi. Tiplerin tanımı veri setinde açıklanmamıştır.")}

<p>Tip sıralaması beklenen gibi çıkmıyor. Tip A açık ara önde
(günlük {sayi(tipr('A')['gun_islem'])} işlem), ama geri kalan dört tip harf sırasını izlemiyor:
tip C ({tipr('C')['sube']} şube) günlük {sayi(tipr('C')['gun_islem'])} işlemle hem tip D'nin
({sayi(tipr('D')['gun_islem'])}) hem tip E'nin ({sayi(tipr('E')['gun_islem'])}) altında.
Tip B ile tip D ise şube sayıları {tipr('B')['sube']}'e {tipr('D')['sube']} olmasına rağmen
şube başına neredeyse aynı yoğunlukta ({sayi(tipr('B')['gun_islem'])} / {sayi(tipr('D')['gun_islem'])}).
Tip E ise işlem sayısında en düşüklerden biri olmasına rağmen işlem başına birimde en yüksek
({sayi(tipr('E')['birim_islem'],2)}). Yani tipler bir büyüklük merdiveni
değil, farklı formatlar. Tanımlarını bilmediğim için tip üzerinden performans yorumu yapmıyorum;
tipi yalnızca betimleyici olarak kullanıyorum.</p>
</section>
""")

# ---------------------------------------------------------------- 8 bolge
ey = sorted(K["eyalet"], key=lambda r: -r["pay"])
H.append(f"""
<section id="bolge"><h2>8 · Bölge ve konum</h2>

<div class="kutu"><h3>Konum kaynağı ve harita kararı</h3>
<p>Konum kaynağı <code>stores.csv</code> dosyasındaki şehir ve eyalet <strong>adlarıdır</strong>; veri
setinde koordinat, adres veya posta kodu yoktur. Bu yüzden nokta haritası çizmedim — koordinat üretmek,
olmayan bir kesinliği uydurmak olurdu. Bölge analizi eyalet adlarının kendisi üzerinden yapıldı ve şube
düzeyinde hiçbir konum ifşa edilmedi; eyalet adları Ekvador'un resmî idari bölümleridir.</p></div>

{fig("eyalet", "Eyalet bazında şube başına günlük işlem ve hacim payı",
     "Çubuk uzunluğu şube başına günlük ortalama işlem; sağdaki yüzde eyaletin toplam hacimdeki payı. "
     "Tek şubeli eyaletlerde bu değerler tek bir mağazanın performansıdır.")}

<p>Zincir coğrafi olarak dengesiz: {BZ['pichincha_sube']} şube Pichincha'da (başkent Quito) ve hacmin
{eke(yuzde(BZ['pichincha_pay'],1), "possacc")} üretiyor. İkinci sırada {BZ['guayas_sube']} şubeyle Guayas
({yuzde(BZ['guayas_pay'],1)}). Geri kalan {GN['eyalet'] - 2} eyalet hacmin dörtte birinden azını oluşturuyor
ve {BZ['tek_subeli_eyalet']} eyalette tek bir şube var.</p>

<p class="uyari-satir"><strong>Bu bir bölge performansı karşılaştırması değil, bir yoğunlaşma tablosudur.</strong>
Tek şubeli bir eyaletin &ldquo;ortalaması&rdquo; o şubenin kendisidir; o eyaletin pazar potansiyeli hakkında
hiçbir şey söylemez. Eyaletler arası farkların ne kadarının nüfus, gelir ve rekabetten geldiğini ölçecek
veri bu sette yok.</p>

{tablo(["Eyalet", "Şube", "Günlük işlem", "İşlem başına birim", "Kategori genişliği", "Hacim payı"],
       [[r["state"], r["sube"], sayi(r["gun_islem"]), sayi(r["birim_islem"],2),
         yuzde(r["kategori"],1), yuzde(r["pay"],2)] for r in ey],
       f"{GN['eyalet']} eyalet, hacim payına göre sıralı.", [1, 2, 3, 4, 5])}
</section>
""")

# ---------------------------------------------------------------- 9 grup
g1 = [r for r in GR["gruplar"] if r["grup"] == 1][0]
g2 = [r for r in GR["gruplar"] if r["grup"] == 2][0]
H.append(f"""
<section id="grup"><h2>9 · Benzer mağaza grupları</h2>
<p>Zincirin kendi <code>cluster</code> alanı var ({HZ['magaza']['kume']} küme) ama nasıl kurulduğu
belgelenmemiş ve {len(K['kume_uyari']['tek_subeli_kume'])} küme tek şubeli. Karşılaştırmayı adil kılmak için
davranışa dayalı kendi gruplamamı da kurdum.</p>

<p><strong>Yöntem:</strong> {GR['yontem']}. Küme sayısı silhouette skoruna göre seçildi
({", ".join(f"k={k}: {sayi(v,3)}" for k, v in GR['silhouette'].items())}) ve
k={GR['secilen_k']} seçildi.</p>

<div class="kutu uyari"><h3>Grupların gücü sınırlı</h3>
<p>En iyi silhouette {sayi(GR['silhouette'][str(GR['secilen_k'])],3)}. Bu, &ldquo;zayıftan ortaya&rdquo;
bir ayrışmadır: şubeler net kümelere ayrılmıyor, sürekli bir yelpaze oluşturuyor. Grupları kesin
sınıflar gibi sunmuyorum; tek işlevleri, bir şubeyi tüm zincirin yerine kendine benzeyen şubelerle
karşılaştırmak.</p></div>

{fig("grup", "Davranış grupları: işlem hacmi ve hafta sonu davranışı",
     "Her daire bir şube. Daire çapı işlem başına birimi gösterir. Sarı çizginin altındaki şubelerde "
     "hafta sonu hafta içinden sakindir.")}

{tablo(["Grup", "Şube", "Günlük işlem (medyan)", "İşlem başına birim", "Kategori genişliği", "Hafta sonu endeksi", "Tipler"],
       [[f"<strong>Grup {r['grup']}</strong>", r["sube"], sayi(r["gun_islem"]), sayi(r["birim_islem"],2),
         yuzde(r["kategori"],1), sayi(r["hafta_sonu"],1), r["tipler"]] for r in GR["gruplar"]],
       "Grup profilleri. Medyan değerler.", [1, 2, 3, 4, 5])}

<p>Grupları ayıran asıl değişken hafta sonu davranışı. Grup 2'nin {g2['sube']} şubesinde hafta sonu endeksi
medyanı {sayi(g2['hafta_sonu'],1)} — yani cumartesi ve pazar hafta içinden <em>daha sakin</em>. Grup 1'de
aynı endeks {sayi(g1['hafta_sonu'],1)}. İşlem hacimleri birbirine yakın olmasına rağmen
({sayi(g2['gun_islem'])} ve {sayi(g1['gun_islem'])}) bu iki grup farklı müşteri profillerine hizmet ediyor
olmalı. Veri bunun sebebini söylemiyor; iş bölgesi, ulaşım veya yerleşim farkı olabilir.</p>

<p class="uyari-satir">Üç ve daha az üyeli gruplarda kesin sıralama yapılmadı. Bir şubenin grup medyanının
altında kalması &ldquo;kötü&rdquo; demek değildir; grup medyanı yalnızca bir referans noktasıdır ve
küçük gruplarda tek bir şube bu medyanı belirleyebilir.</p>
</section>
""")

# ---------------------------------------------------------------- 10 donem
DP = K["deprem"]; HG = K["hafta_gunu"]
H.append(f"""
<section id="donem"><h2>10 · Dönemsel trendler ve mevsimsellik</h2>
{fig("trend", "Açık şube-günü başına ortalama işlem, aylık",
     "Şube sayısı dönem boyunca arttığı için toplam değil, şube-gün başına ortalama gösteriliyor.")}

<p>Seri yükselen bir eğilim ve çok güçlü bir aralık tepesi gösteriyor. Aralık endeksi
{sayi(max(r['endeks'] for r in K['ay_endeks']),1)} ile yılın en yüksek ayı; en düşük ay
{min(K['ay_endeks'], key=lambda r: r['endeks'])['ay']}
({sayi(min(r['endeks'] for r in K['ay_endeks']),1)}).</p>

{fig("mevsim", "Mevsimsellik: ay ve hafta günü endeksleri",
     "100 = dönem ortalaması. Hafta günü endeksleri ortak pencereden, ay endeksleri tüm geçmişten.")}

<p>Hafta içinde en sakin gün {min(HG, key=lambda r: r['endeks'])['gun']}
({sayi(min(r['endeks'] for r in HG),1)}), en yoğun gün {max(HG, key=lambda r: r['endeks'])['gun']}
({sayi(max(r['endeks'] for r in HG),1)}). Tatil günleri sanılanın aksine sakin değil:
tatillerde ortalama işlem {sayi(K['tatil_etkisi']['tatil'])}, normal günlerde
{sayi(K['tatil_etkisi']['normal'])} — endeks {sayi(K['tatil_etkisi']['endeks'],1)}. Markette tatil, kapanma
değil hazırlık günü demek. Maaş günü etkisi ise beklenenden küçük: endeks
{sayi(K['maas_gunu']['endeks'],1)}.</p>

<div class="kutu"><h3>16 Nisan 2016 depremi: beklediğim sonucu bulamadım</h3>
<p>Ekvador'un kıyı kesimini vuran depremin Manabí ve Esmeraldas'taki şubelerde ayrı bir iz bırakacağını
varsaydım. Depremden önceki 28 günle sonraki 14 günü karşılaştırdığımda ülke genelinde medyan değişim
{yuzde(DP['ulke_medyan'],1)}, deprem bölgesindeki {DP['manabi_esmeraldas_sube']} şubede
{yuzde(DP['manabi_esmeraldas'],1)}, diğer şubelerde {yuzde(DP['diger'],1)}. <strong>Ayırt edilebilir bir
bölgesel fark yok.</strong> Bunu bir sonuç olarak bırakıyorum: gözlemlenen artış ülke genelinde ve
muhtemelen stoklama davranışıyla ilgili, ama bu veriyle depremin etkisini diğer etkenlerden ayıracak bir
tasarım kurulamaz.</p></div>

{fig("buyume", "Like-for-like yıllık büyüme, şube bazında",
     f"{BY['sube']} şubenin aynı 12 aylık pencerelerindeki günlük ortalama işlem değişimi. "
     "Yeni açılan şubeler bu hesaba girmez.")}

<p>Medyan büyüme {yuzde(BY['medyan'],1)}: zincir büyümüyor da küçülmüyor da. {BY['artan']} şube artıda,
{BY['azalan']} şube ekside. En hızlı büyüyen {BY['en_iyi'][0]['sube']} numaralı şube
({BY['en_iyi'][0]['sehir']}, {yuzde(BY['en_iyi'][0]['buyume'],1)}); en çok gerileyen
{BY['en_kotu'][0]['sube']} numaralı şube ({BY['en_kotu'][0]['sehir']},
{yuzde(BY['en_kotu'][0]['buyume'],1)}).</p>
</section>
""")

# ---------------------------------------------------------------- 11 kategori
KT = K["kategori"]
gi = [r for r in K["kategori_sapma"] if r["kategori"] == "GROCERY I"][0]
H.append(f"""
<section id="kategori"><h2>11 · Ürün karması</h2>
{fig("kategori", "Kategori payları (ortak pencere)",
     "Satış miktarının kategorilere dağılımı. Miktar bazlı olduğu için pahalı ama az satan kategoriler "
     "burada küçük görünür; parasal pay farklı olurdu.")}

<p>Karma son derece yoğun: ilk üç kategori
({", ".join(kk(r['kategori']) for r in KT[:3])}) hacmin
{eke(yuzde(sum(r['pay'] for r in KT[:3]),1), "possacc")} oluşturuyor. En küçük beş kategorinin toplam payı
{yuzde(sum(r['pay'] for r in KT[-5:]),2)}.</p>

{fig("sapma", "Şubelerin kategori karmasının ülke ortalamasından sapması",
     "En çok sapan 20 şube ve en büyük 8 kategori. Yeşil: ülke payının üstünde, pembe: altında. "
     "Sayılar yüzde puan farkıdır.")}

<p>Sapmalar küçük değil. {K['uzmanlasma'][0]['sube']} numaralı şubede
({K['uzmanlasma'][0]['sehir']}) {kk(K['uzmanlasma'][0]['kategori'])} payı ülke ortalamasının
{sayi(K['uzmanlasma'][0]['fazla_puan'],1)} puan üstünde. En büyük kategori GROCERY I'in şubeler arası payı
{yuzde(gi['min'],1)} ile {yuzde(gi['max'],1)} arasında değişiyor — ülke ortalaması
{yuzde(gi['ulke_pay'],1)}.</p>

<p class="uyari-satir">Bu sapmaların nedeni iki farklı şey olabilir ve veri ikisini ayırt etmiyor:
yerel talep farkı (müşteri gerçekten o kategoriyi az alıyor) ya da arz kararı (raf alanı az, tedarik zayıf).
13. bölümdeki üçüncü öneri tam olarak bu ayrımı yapmak için tasarlandı.</p>
</section>
""")

# ---------------------------------------------------------------- 12 bulgu
BO = K["bulgu_ozet"]
H.append(f"""
<section id="bulgu"><h2>12 · Bulgular ve fırsatlar</h2>
<p>Her şubeyi kendi davranış grubunun medyanıyla karşılaştırıp eşiği aşan farkları topladım:
işlem başına birimde %10, kategori genişliğinde %8, hafta sonu endeksinde %12 altta kalmak, açık gün oranının
%97'nin altına düşmesi ve büyümenin grup medyanının 8 puan altında kalması. Sonuç
{BO['toplam']} bulgu, {BO['sube']} şubede.</p>

{fig("firsat", "Bulgu matrisi",
     "Satırlar bulgu türü, sütunlar şube. Renk yoğunluğu farkın büyüklüğünü gösterir.")}

{tablo(["Şube", "Şehir", "Tip", "Grup", "Günlük işlem", "Bulgu", "Türler"],
       [[f"<strong>{r['sube']}</strong>", r["sehir"], r["tip"], r["grup"], sayi(r["gun_islem"]),
         r["bulgu"], r["turler"]] for r in K["oncelik"]],
       "En çok bulgusu olan 8 şube.", [4, 5])}

<p><strong>Hafta sonu bulgusu en net olanı.</strong> {HS['yuz_altinda']} şubede hafta sonu endeksi 100'ün
altında; en düşüğü {sayi(HS['min'],1)}. Zincir medyanı {sayi(HS['medyan'],1)} olduğu için bu şubeler
gerçekten farklı bir ritimde çalışıyor.</p>

{tablo(["Şube", "Şehir", "Tip", "Grup", "Hafta sonu endeksi", "Günlük işlem"],
       [[f"<strong>{r['sube']}</strong>", r["sehir"], r["tip"], r["grup"], sayi(r["endeks"],1), sayi(r["gun_islem"])]
        for r in K["hafta_sonu_dusuk"]],
       "Hafta sonu endeksi en düşük 7 şube.", [4, 5])}

{tablo(["Şube", "Grup", "Kategori", "Şube payı", "Grup medyanı", "Fark"],
       [[f"<strong>{r['sube']}</strong>", r["grup"], kk(r["kategori"]), yuzde(r["sube_pay"],2),
         yuzde(r["grup_pay"],2), f"−{sayi(r['fark'],2)} puan"] for r in K["eksik_kategori"][:8]],
       "Kendi grubuna göre en zayıf kategori payları.", [3, 4, 5])}

<div class="kutu uyari"><h3>Promosyon verisi bir tuzak</h3>
<p>Promosyon yoğunluğu ile günlük işlem arasında şubeler arası korelasyon {sayi(K['promosyon']['ulke_kor'],3)}.
Bu, &ldquo;promosyon işlemi artırıyor&rdquo; demek <strong>değildir</strong>. {K['promosyon']['not']}
Promosyonun etkisini ölçmek için şubeler arası değil, zaman içinde rastgeleleştirilmiş bir tasarım gerekir.</p></div>
</section>
""")

# ---------------------------------------------------------------- 13 oneri
H.append("""
<section id="oneri"><h2>13 · Aksiyon önerileri</h2>
<p>Aşağıdaki beş öneri birer <strong>hipotez ve test tasarımı</strong>dır, vaat değil. Her biri için
ölçülecek metrik, kontrol grubu ve uyarı ayrı yazıldı. Hiçbirinde &ldquo;şu kadar kazanç sağlar&rdquo;
denmiyor: elimdeki veri gözlemsel, farklar nedensel değil.</p>
""")
for i, r in enumerate(K["oneri"], 1):
    H.append(f"""
<div class="oneri"><h3>{i} · {r['baslik']}</h3>
<dl>
 <div><dt>Kime</dt><dd>{r['kime']}</dd></div>
 <div><dt>Hipotez</dt><dd>{r['hipotez']}</dd></div>
 <div><dt>Test tasarımı</dt><dd>{r['tasarim']}</dd></div>
 <div><dt>Ölçülecek</dt><dd>{r['metrik']}</dd></div>
 <div><dt>Uyarı</dt><dd class="uy">{r['uyari']}</dd></div>
</dl></div>""")
H.append("</section>")

# ---------------------------------------------------------------- 14 sinirlamalar
H.append(f"""
<section id="sinir"><h2>14 · Sınırlamalar</h2>

<h3>Veri kapsamından gelenler</h3>
<ul class="sinir">
<li><strong>Para yok.</strong> Ciro, sepet tutarı, marj ve kârlılık hesaplanamadı. Miktar bazlı sıralama,
pahalı ürün satan şubeyi olduğundan küçük gösterir.</li>
<li><strong>Ziyaretçi yok.</strong> Dönüşüm oranı hesaplanamadı. Düşük işlem sayısının sebebinin az ziyaretçi
mi yoksa düşük dönüşüm mü olduğu ayırt edilemiyor — bu, raporun en büyük ölçüm boşluğu.</li>
<li><strong>Metrekare yok.</strong> Alan verimliliği hesaplanamadı. Şubeler arası
{sayi(T.gun_islem.max()/T.gun_islem.min(),1)} kat farkın ne kadarı büyüklükten, bilinmiyor.</li>
<li><strong>Saat yok.</strong> Günün hangi saatlerinin yoğun olduğu görülemiyor; çalışma saati önerisi bu
yüzden önce bir ölçüm önerisi.</li>
<li><strong>Tek zincir, tek ülke, 4,6 yıl.</strong> Sonuçlar Ekvador'daki bu zincire aittir; başka bir
perakendeciye genellenemez. Dönem 2013–2017; bugünün tüketici davranışını yansıtmaz.</li>
<li><strong>Mağaza tipi ve küme tanımsız.</strong> <code>type</code> ve <code>cluster</code> alanlarının ne
anlama geldiği belgelenmemiş. Betimleyici olarak kullanıldılar, açıklayıcı olarak değil.</li>
<li><strong>Şube 52 sıralanmadı.</strong> {K['sube52']['acik_gun']} günlük veri, mevsimsel olarak
karşılaştırılabilir değil.</li>
</ul>

<h3>Ölçülmeyen etkenlerden gelenler</h3>
<ul class="sinir">
<li><strong>Müşteri profili yok.</strong> Nüfus, gelir, yaş dağılımı, araç sahipliği — hiçbiri veride yok.
Şubeler arası farkların büyük kısmı bu etkenlerden geliyor olabilir.</li>
<li><strong>Rekabet yok.</strong> Yakındaki rakip mağazalar ölçülmemiş. Düşük performanslı bir şubenin
karşısında yeni bir rakip açılmış olabilir.</li>
<li><strong>Fiziksel bağlam yok.</strong> Otopark, toplu taşıma, AVM içi mi cadde mi, giriş sayısı —
hiçbiri bilinmiyor. Hafta sonu endeksi düşük şubelerin iş bölgesinde olduğu <em>tahmini</em> bu yüzden
bir tahmin olarak kaldı.</li>
<li><strong>Operasyon yok.</strong> Personel sayısı, kasa adedi, stok tükenmesi, kuyruk süresi ölçülmemiş.
&ldquo;Operasyon göstergesi&rdquo; olarak kullanabildiğim tek şey açık gün oranı ve kategori genişliği.</li>
</ul>

<h3>Yöntemden gelenler</h3>
<ul class="sinir">
<li><strong>Korelasyon nedensellik değildir.</strong> Raporda hiçbir fark &ldquo;şundan kaynaklanıyor&rdquo;
diye sunulmadı. Promosyon–işlem ilişkisi ve deprem karşılaştırması bu kuralın özellikle altının çizildiği
iki yer.</li>
<li><strong>Davranış grupları zayıf ayrışıyor.</strong> Silhouette {sayi(GR['silhouette'][str(GR['secilen_k'])],3)};
şubeler net kümelere değil, sürekli bir yelpazeye yayılıyor. Grup medyanına göre hesaplanan farklar bu
belirsizliği taşır.</li>
<li><strong>Eşikler seçimdir.</strong> Bulgu üretirken kullanılan %10, %8, %12 eşikleri analitik tercihtir;
başka eşikler başka bir bulgu listesi üretir.</li>
<li><strong>Kapalı gün türetildi.</strong> &ldquo;Satış sıfır = kapalı&rdquo; varsayımı, gerçekten açıkken
hiç satış yapmamış bir şube-gününü de kapalı sayar. Böyle bir gün büyük olasılıkla yok ama veri bunu
kanıtlamıyor.</li>
</ul>
</section>

</main>
<footer class="sar">
<p>Tüm sayılar <code>kod/</code> klasöründeki yedi Python betiğiyle ham veriden yeniden üretilebilir.
Rapor çevrimdışı çalışır; tüm grafikler HTML içine gömülü SVG'dir.</p>
</footer>
</body></html>""")

html = "\n".join(H)
pathlib.Path("rapor.html").write_text(html, encoding="utf-8")
print(f"rapor.html yazildi: {len(html):,} karakter / {len(html.encode('utf-8'))/1024:.1f} KB")
print(f"  {html.count('<svg')} SVG, {html.count('<table')} tablo, {html.count('<section')} bolum")
