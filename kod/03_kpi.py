# -*- coding: utf-8 -*-
"""KPI tanimlari ve sube duzeyi olculer. Olculemeyen metrikler acikca ilan edilir, uydurulmaz."""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
g = pd.read_pickle(OUT / "gun.pkl")
kat = pd.read_pickle(OUT / "kategori.pkl")
H = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
S = {}

a = g[g.acik].copy()                       # acik sube-gunler
p = a[a.pencere & (a.store_nbr != 52)]     # ortak pencere, siralanabilir subeler

# ---------------------------------------------------------------- olculemeyenler
S["olculemez"] = [
 {"metrik": "Parasal ciro", "formul": "Σ (satilan birim × birim fiyat)",
  "gereken": "urun veya islem duzeyinde fiyat / tutar alani",
  "not": "Veri setinde para birimi iceren tek bir alan yok; 'sales' miktardir."},
 {"metrik": "Ortalama sepet tutari", "formul": "Parasal ciro ÷ islem sayisi",
  "gereken": "ayni fiyat alani",
  "not": "Yerine islem basina BIRIM hesaplanir; ikisi ayni sey degildir."},
 {"metrik": "Ziyaretci basina donusum", "formul": "Islem sayisi ÷ magazaya giren ziyaretci",
  "gereken": "kapi sayaci, kamera veya Wi-Fi tabanli trafik olcumu",
  "not": "transactions alani ziyaretciyi degil, satin alan musteriyi sayar."},
 {"metrik": "Metrekare basina satis", "formul": "Satis ÷ satis alani (m²)",
  "gereken": "magaza alani alani", "not": "stores.csv'de alan bilgisi yok."},
 {"metrik": "Personel verimliligi", "formul": "Satis ÷ calisan-saat",
  "gereken": "vardiya / bordro kayitlari", "not": "Operasyon verisi bu veri setinde yok."},
]
S["olculebilir"] = [
 {"metrik": "Satis hacmi", "formul": "Σ birim (adet veya kg)", "birim": "birim"},
 {"metrik": "Islem sayisi", "formul": "Σ transactions", "birim": "islem"},
 {"metrik": "Islem basina birim", "formul": "Σ birim ÷ Σ islem", "birim": "birim/islem"},
 {"metrik": "Gunluk ortalama islem", "formul": "Σ islem ÷ acik gun sayisi", "birim": "islem/gun"},
 {"metrik": "Gunluk ortalama hacim", "formul": "Σ birim ÷ acik gun sayisi", "birim": "birim/gun"},
 {"metrik": "Acik gun orani", "formul": "Acik gun ÷ (acilis sonrasi takvim gunu)", "birim": "%"},
 {"metrik": "Kategori genisligi", "formul": "Gunde satis goren kategori ÷ 33", "birim": "%"},
 {"metrik": "Promosyon yogunlugu", "formul": "Σ onpromotion ÷ acik gun", "birim": "urun/gun"},
 {"metrik": "Hafta sonu endeksi", "formul": "Cmt-Paz ort. ÷ Pzt-Cum ort. × 100", "birim": "endeks"},
 {"metrik": "Tatil endeksi", "formul": "Tatil gunu ort. ÷ tatil disi ort. × 100", "birim": "endeks"},
 {"metrik": "Kume endeksi", "formul": "Sube degeri ÷ kume medyani × 100", "birim": "endeks"},
 {"metrik": "Yillik buyume", "formul": "Son 12 ay ÷ onceki 12 ay − 1", "birim": "%"},
]

# ---------------------------------------------------------------- genel
S["genel"] = {
 "sube": int(g.store_nbr.nunique()), "sehir": int(g.city.nunique()), "eyalet": int(g.state.nunique()),
 "kategori": 33, "ilk": str(g.date.min().date()), "son": str(g.date.max().date()),
 "acik_sube_gun": int(len(a)), "toplam_birim": float(a.birim.sum()),
 "toplam_islem": float(a.transactions.sum()),
 "birim_islem": round(float(a.birim.sum() / a.transactions.sum()), 2),
 "gunluk_islem_ort": round(float(a.transactions.mean()), 0),
 "kategori_genislik": round(float(a.satan_kategori.mean() / 33 * 100), 1),
}

# ---------------------------------------------------------------- gecici kapanis donemleri
kp = g[~g.acik & (g.date.dt.strftime("%m-%d") != "01-01")].sort_values(["store_nbr", "date"])
kp["blok"] = (kp.groupby("store_nbr").date.diff().dt.days.fillna(99) != 1).cumsum()
bl = kp.groupby(["store_nbr", "blok"]).date.agg(["min", "max", "size"]).reset_index()
bl = bl[bl["size"] >= 5].sort_values("size", ascending=False)
S["kapanis_donemi"] = [{"sube": int(r.store_nbr), "bas": str(r["min"].date()), "son": str(r["max"].date()),
                        "gun": int(r["size"])} for _, r in bl.iterrows()]
S["kapali_ozet"] = {"toplam": H["kapali"]["adet"], "ocak1": H["kapali"]["adet"] - H["kapali"]["ocak1_disi"],
                    "ocak1_disi": H["kapali"]["ocak1_disi"],
                    "bes_gun_ustu_blok": len(S["kapanis_donemi"]),
                    "blok_sube": int(bl.store_nbr.nunique())}

# ---------------------------------------------------------------- sube tablosu (ortak pencere)
def sube_tablo(d):
    t = d.groupby("store_nbr").agg(
        acik_gun=("acik", "size"), birim=("birim", "sum"),
        islem=("transactions", "sum"), islem_gun=("transactions", "count"),
        gun_birim=("birim", "mean"), kategori=("satan_kategori", "mean"),
        promo=("promosyon", "mean"))
    t["gun_islem"] = d.groupby("store_nbr").transactions.mean()
    t["birim_islem"] = t.birim / t.islem
    t["kategori"] = t.kategori / 33 * 100
    hs = d[d.hafta_gunu >= 5].groupby("store_nbr").transactions.mean()
    hi = d[d.hafta_gunu < 5].groupby("store_nbr").transactions.mean()
    t["hafta_sonu"] = hs / hi * 100
    tt = d[d.tatil].groupby("store_nbr").transactions.mean()
    td = d[~d.tatil].groupby("store_nbr").transactions.mean()
    t["tatil_endeks"] = tt / td * 100
    return t.join(d.groupby("store_nbr")[["city", "state", "type", "cluster"]].first())

T = sube_tablo(p)
# acik gun orani: acilis sonrasi takvimdeki gun sayisina gore
tak = g[g.pencere & (g.store_nbr != 52)].groupby("store_nbr").size()
T["acik_oran"] = T.acik_gun / tak * 100
T["pay"] = T.birim / T.birim.sum() * 100

# kume endeksi (yalnizca >=3 subeli kumelerde anlamli)
km = T.groupby("cluster").gun_islem.agg(["median", "size"])
T = T.join(km, on="cluster")
T["kume_endeks"] = np.where(T["size"] >= 3, T.gun_islem / T["median"] * 100, np.nan)
T["kume_n"] = T["size"]

S["sube"] = [{"sube": int(i), **{k: (None if pd.isna(v) else (round(float(v), 2) if isinstance(v, (int, float, np.floating)) else v))
              for k, v in r.items() if k not in ("median", "size")}} for i, r in T.iterrows()]
S["pencere"] = H["pencere"]

# ---------------------------------------------------------------- toplam hacim vs normalize (madde 8)
# Portfolyoda en sik yapilan hata: subeleri TUM GECMISteki toplam hacimle siralamak.
# Gec acilan ve uzun kapanis yasayan subeler bu siralamada otomatik olarak dibe duser.
tum = a.groupby("store_nbr").birim.sum()
sira_top = tum.rank(ascending=False).astype(int)
sira_gun = T.gun_islem.rank(ascending=False).astype(int)
ortak = sira_gun.index
fark = (sira_top[ortak] - sira_gun).abs()
S["normalize_etki"] = {
 "spearman": round(float(tum[ortak].corr(T.gun_islem, method="spearman")), 3),
 "ort_sira_degisimi": round(float(fark.mean()), 1), "max_sira_degisimi": int(fark.max()),
 "bes_sira_ustu": int((fark > 5).sum()), "sube_sayisi": int(len(T)),
 "sube52_toplam_sira": int(tum.rank(ascending=False)[52]),
 "ornek": [{"sube": int(i), "toplam_sira": int(sira_top[i]), "gunluk_sira": int(sira_gun[i]),
            "acilis": str(a[a.store_nbr == i].date.min().date()),
            "acik_oran": round(float(T.acik_oran[i]), 1)} for i in fark.nlargest(6).index],
}
S["acik_oran_dusuk"] = [{"sube": int(i), "acik_oran": round(float(T.acik_oran[i]), 1),
                         "kapali_gun": int(round((100 - T.acik_oran[i]) / 100 * (T.acik_gun[i] / (T.acik_oran[i] / 100))))}
                        for i in T.nsmallest(5, "acik_oran").index]

# ---------------------------------------------------------------- 52 numarali sube ayri
s52 = g[(g.store_nbr == 52) & g.acik]
S["sube52"] = {"acilis": H["acilis"]["gec_acilan"]["52"], "acik_gun": int(len(s52)),
               "gun_islem": round(float(s52.transactions.mean()), 0),
               "gun_birim": round(float(s52.birim.mean()), 0),
               "pencere_medyan_islem": round(float(T.gun_islem.median()), 0),
               "not": "118 acik gun yalnizca 2017 Nisan-Agustos arasini kapsar; mevsimsel olarak "
                      "diger subelerle ayni donemi gormedigi icin siralamaya alinmadi."}

json.dump(S, open(OUT / "kpi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T.to_pickle(OUT / "sube.pkl")

print(f"genel: {S['genel']['sube']} sube, {S['genel']['acik_sube_gun']:,} acik sube-gun")
print(f"  toplam {S['genel']['toplam_birim']:,.0f} birim / {S['genel']['toplam_islem']:,.0f} islem "
      f"= {S['genel']['birim_islem']} birim/islem")
print(f"kapanis donemleri (>=5 gun): {len(S['kapanis_donemi'])} blok, {S['kapali_ozet']['blok_sube']} sube")
for r in S["kapanis_donemi"][:6]:
    print(f"   sube {r['sube']:>2}  {r['bas']} - {r['son']}  {r['gun']} gun")
print(f"\ntoplam hacim vs gunluk islem sirasi: spearman {S['normalize_etki']['spearman']}, "
      f"ort sira degisimi {S['normalize_etki']['ort_sira_degisimi']}, max {S['normalize_etki']['max_sira_degisimi']}")
for r in S["normalize_etki"]["ornek"]:
    print(f"   sube {r['sube']:>2}: toplam {r['toplam_sira']:>2}. -> gunluk {r['gunluk_sira']:>2}.  "
          f"acilis {r['acilis']}  acik %{r['acik_oran']}")
print("  en dusuk acik orani:", S["acik_oran_dusuk"])
print("\nen yuksek gunluk islem 6 sube:")
print(T.nlargest(6, "gun_islem")[["city", "type", "cluster", "gun_islem", "birim_islem", "acik_oran"]].round(1).to_string())
print("\nen dusuk gunluk islem 6 sube:")
print(T.nsmallest(6, "gun_islem")[["city", "type", "cluster", "gun_islem", "birim_islem", "acik_oran"]].round(1).to_string())
