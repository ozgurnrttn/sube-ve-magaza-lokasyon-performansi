# -*- coding: utf-8 -*-
"""Dusuk performans tespiti ve TEST EDILEBILIR oneriler (madde 12).

Mantik: her sube kendi davranis grubunun medyanina gore olculur. Fark bir "kayip" degil,
bir FARKTIR; nedeni bu veriyle bilinemez. Her oneri bir hipotez + olculecek metrik +
tasarim olarak yazilir, vaat olarak degil.
"""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
g = pd.read_pickle(OUT / "gun.pkl"); kat = pd.read_pickle(OUT / "kategori.pkl")
T = pd.read_pickle(OUT / "sube.pkl")
S = json.load(open(OUT / "kpi.json", encoding="utf-8"))

a = g[g.acik]
p = a[a.pencere & (a.store_nbr != 52)]

# grup medyanlari
M = T.groupby("grup")[["gun_islem", "birim_islem", "kategori", "hafta_sonu", "promo", "acik_oran"]].median()
T2 = T.join(M, on="grup", rsuffix="_grp")
for k in ["gun_islem", "birim_islem", "kategori", "hafta_sonu", "promo", "acik_oran"]:
    T2[k + "_fark"] = (T2[k] / T2[k + "_grp"] - 1) * 100

# buyume
son = a[(a.date > "2016-08-15")]; onc = a[(a.date > "2015-08-15") & (a.date <= "2016-08-15")]
ortak = sorted(set(son.store_nbr) & set(onc.store_nbr))
buy = (son[son.store_nbr.isin(ortak)].groupby("store_nbr").transactions.mean() /
       onc[onc.store_nbr.isin(ortak)].groupby("store_nbr").transactions.mean() - 1) * 100
T2["buyume"] = buy
T2["buyume_grp"] = T2.groupby("grup").buyume.transform("median")
T2["buyume_fark"] = T2.buyume - T2.buyume_grp

# ---------------------------------------------------------------- bulgu uretimi
B = []
for i, r in T2.iterrows():
    if r.birim_islem_fark < -10:
        B.append({"sube": int(i), "tur": "Sepet", "olcu": "islem basina birim",
                  "deger": round(float(r.birim_islem), 2), "grup": round(float(r.birim_islem_grp), 2),
                  "fark": round(float(r.birim_islem_fark), 1)})
    if r.kategori_fark < -8:
        B.append({"sube": int(i), "tur": "Kategori genisligi", "olcu": "gunde satis goren kategori %",
                  "deger": round(float(r.kategori), 1), "grup": round(float(r.kategori_grp), 1),
                  "fark": round(float(r.kategori_fark), 1)})
    if r.hafta_sonu_fark < -12:
        B.append({"sube": int(i), "tur": "Hafta sonu", "olcu": "hafta sonu endeksi",
                  "deger": round(float(r.hafta_sonu), 1), "grup": round(float(r.hafta_sonu_grp), 1),
                  "fark": round(float(r.hafta_sonu_fark), 1)})
    if r.acik_oran < 97:
        B.append({"sube": int(i), "tur": "Acik gun", "olcu": "acik gun orani %",
                  "deger": round(float(r.acik_oran), 1), "grup": round(float(r.acik_oran_grp), 1),
                  "fark": round(float(r.acik_oran_fark), 1)})
    if pd.notna(r.buyume_fark) and r.buyume_fark < -8:
        B.append({"sube": int(i), "tur": "Buyume", "olcu": "yillik islem buyumesi %",
                  "deger": round(float(r.buyume), 1), "grup": round(float(r.buyume_grp), 1),
                  "fark": round(float(r.buyume_fark), 1)})
S["bulgu"] = sorted(B, key=lambda x: x["fark"])
S["bulgu_ozet"] = {"toplam": len(B), "sube": len({b["sube"] for b in B}),
                   "tur": {k: sum(1 for b in B if b["tur"] == k) for k in sorted({b["tur"] for b in B})}}

# en cok bulgusu olan subeler
ck = pd.Series([b["sube"] for b in B]).value_counts()
S["oncelik"] = [{"sube": int(i), "bulgu": int(v), "sehir": T.city[i], "tip": T.type[i],
                 "grup": int(T.grup[i]), "gun_islem": round(float(T.gun_islem[i]), 0),
                 "turler": ", ".join(sorted({b["tur"] for b in B if b["sube"] == i}))}
                for i, v in ck.head(8).items()]

# ---------------------------------------------------------------- hafta sonu gorunumu (calisma saati onerisi)
hs = T2.nsmallest(7, "hafta_sonu")[["city", "type", "grup", "hafta_sonu", "gun_islem"]]
S["hafta_sonu_dusuk"] = [{"sube": int(i), "sehir": r.city, "tip": r.type, "grup": int(r.grup),
                          "endeks": round(float(r.hafta_sonu), 1), "gun_islem": round(float(r.gun_islem), 0)}
                         for i, r in hs.iterrows()]
S["hafta_sonu_dagilim"] = {"medyan": round(float(T.hafta_sonu.median()), 1),
                           "min": round(float(T.hafta_sonu.min()), 1), "max": round(float(T.hafta_sonu.max()), 1),
                           "yuz_altinda": int((T.hafta_sonu < 100).sum())}

# ---------------------------------------------------------------- eksik kategori (urun karmasi onerisi)
kp = kat[(kat.ay >= "2015-11") & (kat.store_nbr != 52)]
pv = kp.pivot_table(index="store_nbr", columns="family", values="birim", aggfunc="sum").fillna(0)
pay = pv.div(pv.sum(axis=1), axis=0) * 100
grp = T.grup
eks = []
for gid in sorted(grp.unique()):
    uy = [s for s in pay.index if grp.get(s) == gid]
    med = pay.loc[uy].median()
    for s in uy:
        d = med - pay.loc[s]
        for k in d.nlargest(2).index:
            if d[k] > 1.5 and med[k] > 2:
                eks.append({"sube": int(s), "sehir": T.city[s], "grup": int(gid), "kategori": k,
                            "sube_pay": round(float(pay.loc[s, k]), 2), "grup_pay": round(float(med[k]), 2),
                            "fark": round(float(d[k]), 2)})
S["eksik_kategori"] = sorted(eks, key=lambda x: -x["fark"])[:12]

# ---------------------------------------------------------------- promosyon verimi
pr = p.groupby("store_nbr").agg(promo=("promosyon", "mean"), islem=("transactions", "mean"))
pr["grup"] = T.grup
kor = pr.groupby("grup").apply(lambda d: d.promo.corr(d.islem), include_groups=False)
S["promosyon"] = {"ulke_kor": round(float(pr.promo.corr(pr.islem)), 3),
                  "grup_kor": {int(k): (None if pd.isna(v) else round(float(v), 3)) for k, v in kor.items()},
                  "medyan": round(float(pr.promo.median()), 1),
                  "en_yuksek": [{"sube": int(i), "promo": round(float(pr.promo[i]), 1),
                                 "islem": round(float(pr.islem[i]), 0)} for i in pr.promo.nlargest(4).index],
                  "en_dusuk": [{"sube": int(i), "promo": round(float(pr.promo[i]), 1),
                                "islem": round(float(pr.islem[i]), 0)} for i in pr.promo.nsmallest(4).index],
                  "not": "Subeler arasi korelasyon, promosyonun etkisini OLCMEZ; promosyon karari "
                         "zaten subenin durumuna gore verilmis olabilir (ters nedensellik)."}

# ---------------------------------------------------------------- oneriler (test tasarimiyla)
S["oneri"] = [
 {"baslik": "Dusuk sepetli subelerde capraz yerlesim denemesi",
  "kime": f"{sum(1 for b in B if b['tur']=='Sepet')} subede islem basina birim grup medyaninin %10 altinda",
  "hipotez": "Tamamlayici kategorilerin yan yana yerlesimi islem basina birim sayisini artirir.",
  "tasarim": "Es gruptan eslestirilmis sube ciftleri; yarisinda yerlesim degisir, yarisi kontrol. "
             "8 hafta, haftalik olcum.",
  "metrik": "Islem basina birim (birincil), islem sayisi (koruyucu: dusmemeli)",
  "uyari": "Fark gozlemseldir; yerlesim disindaki etkenler (musteri profili, rekabet) olculmemistir."},
 {"baslik": "Hafta sonu endeksi dusuk subelerde calisma saati testi",
  "kime": f"{S['hafta_sonu_dagilim']['yuz_altinda']} subede hafta sonu hafta ici ortalamasinin altinda",
  "hipotez": "Bu subelerin musteri profili hafta ici agirlikli; hafta sonu saatlerini kisaltip "
             "hafta ici aksam saatlerini uzatmak ayni kadroyla daha cok islem getirir.",
  "tasarim": "Once saat bazli islem verisi toplanmali (bu veri setinde saat yok). "
             "Sonra 6 subede 10 hafta kademeli uygulama.",
  "metrik": "Acik saat basina islem; toplam haftalik islem (dusmemeli)",
  "uyari": "Saat kirilimi olmadan hangi saatlerin bos oldugu bilinemez; bu oneri once OLCUM onerisidir."},
 {"baslik": "Es gruba gore eksik kategorilerin raf testi",
  "kime": f"{len(S['eksik_kategori'])} sube-kategori ciftinde pay grup medyaninin en az 1,5 puan altinda",
  "hipotez": "Eksik pay talep yoklugundan degil, raf alani veya tedarik tercihinden kaynaklaniyor.",
  "tasarim": "Her cift icin 12 hafta raf genisletme; ayni gruptan 2 kontrol sube.",
  "metrik": "Kategori payi ve kategori birim satisi; toplam sube hacmi (yamyamlik kontrolu)",
  "uyari": "Dusuk pay gercek bir yerel talep farki da olabilir; test bunu ayirt etmek icindir."},
 {"baslik": "Planli kapanislarin takvime cekilmesi",
  "kime": f"{S['kapali_ozet']['bes_gun_ustu_blok']} subede 5 gunden uzun kapanis blogu "
          f"(en uzunu {S['kapanis_donemi'][0]['gun']} gun)",
  "hipotez": "Uzun kapanislar yilin dusuk endeksli aylarina alinirsa kayip islem azalir.",
  "tasarim": "Gecmis kapanislarin ay endeksiyle yeniden hesabi; sonraki tadilatlarin planlanmasi.",
  "metrik": "Kapanis gunlerinin ay endeksi agirlikli toplami",
  "uyari": "Tadilat takvimi operasyonel kisitlara bagli olabilir; endeks tek basina karar vermez."},
 {"baslik": "Trafik olcumunun kurulmasi",
  "kime": "54 subenin tamami",
  "hipotez": "Donusum orani (islem/ziyaretci) olmadan dusuk islemin nedeni -az ziyaretci mi, "
             "dusuk donusum mu- ayirt edilemez.",
  "tasarim": "Kapi sayaci pilotu: her davranis grubundan 3 sube, 3 ay.",
  "metrik": "Ziyaretci, donusum orani, saat bazli dagilim",
  "uyari": "Bu bir analiz sonucu degil, bu raporun en buyuk olcum boslugudur."},
]

json.dump(S, open(OUT / "kpi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"bulgu: {S['bulgu_ozet']['toplam']} adet, {S['bulgu_ozet']['sube']} subede")
print("  tur dagilimi:", S["bulgu_ozet"]["tur"])
print("\noncelikli subeler:")
for r in S["oncelik"]:
    print(f"  sube {r['sube']:>2} ({r['sehir'][:14]:14s}) tip {r['tip']} grup {r['grup']}  "
          f"{r['bulgu']} bulgu: {r['turler']}")
print(f"\nhafta sonu endeksi: medyan {S['hafta_sonu_dagilim']['medyan']}, "
      f"min {S['hafta_sonu_dagilim']['min']}, 100 altinda {S['hafta_sonu_dagilim']['yuz_altinda']} sube")
print("\neksik kategori (ilk 6):")
for r in S["eksik_kategori"][:6]:
    print(f"  sube {r['sube']:>2} grup {r['grup']}  {r['kategori'][:22]:24s} %{r['sube_pay']:>5} vs grup %{r['grup_pay']:>5}  (-{r['fark']})")
print(f"\npromosyon-islem korelasyonu: ulke {S['promosyon']['ulke_kor']}, grup {S['promosyon']['grup_kor']}")
