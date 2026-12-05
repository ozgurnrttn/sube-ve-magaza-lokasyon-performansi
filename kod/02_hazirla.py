# -*- coding: utf-8 -*-
"""Veri hazirlama. Her karar burada tek yerde alinir ve cikti/hazirlik.json'a yazilir.

KARAR 1 - "sales" para degil, MIKTAR.
  Kesirli degerler yalnizca tartiyla satilan kategorilerde gorulur (MEATS %99.9, POULTRY %99.9,
  PRODUCE %80.3, DELI %69.4...), paketli kategorilerin hicbirinde (BEVERAGES, CLEANING, LIQUOR,
  MAGAZINES...) tek bir kusurat yok. Para olsaydi hepsinde kurus olurdu. Bu yuzden tum rapor
  boyunca "satis hacmi (birim)" denir; parasal ciro ve parasal sepet hesaplanmaz.

KARAR 2 - Analiz birimi sube-gun. Bir subenin serisi ILK satis yaptigi gunde baslar.
  Acilis oncesi gunler (sube henuz yok) analizden tamamen cikarilir; kapali gun sayilmaz.

KARAR 3 - Acilis sonrasi toplam satisi 0 olan sube-gun = KAPALI gun. Ortalamalara girmez,
  ayri bir KPI olarak (acik gun / takvim gunu) raporlanir.

KARAR 4 - 25 Aralik takvimde hic yok (4 yil icin 4 gun). Zincir genelinde kapanis; eksik veri
  degil, kayit disi birakilmis gun olarak not edilir, doldurulmaz.

KARAR 5 - Islem sayisi eksik olan sube-gunler NaN kalir, 0 yapilmaz. Sepet ve donusum
  metrikleri yalnizca islem kaydi olan gunlerde hesaplanir, payda her tabloda yazilir.

KARAR 6 - Subeler arasi karsilastirma ORTAK PENCEREde yapilir: tum subelerin (52 haric) acik
  oldugu en genis araliktir. Sube 52 cok kisa seriye sahiptir; siralamalara alinmaz, ayri gosterilir.

KARAR 7 - Tatiller locale'e gore eslenir: National tum subeler, Regional eyalet, Local sehir.
  transferred=True olan kayit o tarihte kutlanmamistir (tatil sayilmaz); yerine type='Transfer'
  kaydinin tarihi tatildir. type='Work Day' telafi is gunudur, tatil degil.

KARAR 8 - Petrol fiyati finansal seri oldugu icin hafta sonu/tatilde kayit yok; son degerle
  ileri doldurulur. Yalnizca baglam degiskeni olarak kullanilir, nedensellik iddiasi kurulmaz.
"""
import sys, pathlib, json
import pandas as pd, numpy as np

V, OUT = pathlib.Path(sys.argv[1]), pathlib.Path("cikti")
OUT.mkdir(exist_ok=True)
K = {}

tr = pd.read_csv(V / "train.csv", parse_dates=["date"])
st = pd.read_csv(V / "stores.csv")
tx = pd.read_csv(V / "transactions.csv", parse_dates=["date"])
hol = pd.read_csv(V / "holidays_events.csv", parse_dates=["date"])
oil = pd.read_csv(V / "oil.csv", parse_dates=["date"])

K["ham"] = {"train_satir": len(tr), "sube": int(tr.store_nbr.nunique()), "kategori": int(tr.family.nunique()),
            "gun": int(tr.date.nunique()), "ilk": str(tr.date.min().date()), "son": str(tr.date.max().date())}

# ---------------------------------------------------------------- KARAR 1 kaniti
nz = tr[tr.sales > 0]
kes = nz.assign(k=(nz.sales % 1 != 0)).groupby("family").k.mean().mul(100).round(1)
K["miktar_kaniti"] = {"tartili": kes[kes > 5].sort_values(ascending=False).round(1).to_dict(),
                      "paketli_sifir": int((kes == 0).sum()), "kategori": int(len(kes))}

# ---------------------------------------------------------------- sube-gun paneli
g = tr.groupby(["store_nbr", "date"], as_index=False).agg(
    birim=("sales", "sum"), promosyon=("onpromotion", "sum"),
    satan_kategori=("sales", lambda s: int((s > 0).sum())))
K["sube_gun_ham"] = len(g)

# KARAR 2: acilis tarihi
acilis = g[g.birim > 0].groupby("store_nbr").date.min().rename("acilis")
g = g.merge(acilis, on="store_nbr")
oncesi = int((g.date < g.acilis).sum())
g = g[g.date >= g.acilis].copy()
K["acilis"] = {"oncesi_atilan_sube_gun": oncesi,
               "gec_acilan": {int(k): str(v.date()) for k, v in acilis[acilis > "2013-02-01"].sort_values().items()},
               "kalan_sube_gun": len(g)}

# KARAR 3: kapali gun
g["acik"] = g.birim > 0
kap = g[~g.acik]
K["kapali"] = {"adet": int((~g.acik).sum()), "oran": round(float((~g.acik).mean()) * 100, 2),
               "sube": int(kap.store_nbr.nunique()),
               "yil": {int(k): int(v) for k, v in kap.date.dt.year.value_counts().sort_index().items()},
               "en_cok_gun": {str(k.date()): int(v) for k, v in kap.date.value_counts().head(6).items()},
               "ocak1_disi": int((kap.date.dt.strftime("%m-%d") != "01-01").sum())}

# KARAR 4: takvimde olmayan gunler
tam = pd.date_range(tr.date.min(), tr.date.max(), freq="D")
eksik = sorted(set(tam) - set(tr.date.unique()))
K["takvim_disi_gun"] = [str(d.date()) for d in eksik]

# KARAR 5: islem sayisi
g = g.merge(tx, on=["store_nbr", "date"], how="left")
acik = g[g.acik]
K["islem"] = {"acik_sube_gun": int(len(acik)), "islem_kaydi_olan": int(acik.transactions.notna().sum()),
              "eksik": int(acik.transactions.isna().sum()),
              "eksik_oran": round(float(acik.transactions.isna().mean()) * 100, 2),
              "eksik_yil": {int(k): int(v) for k, v in acik[acik.transactions.isna()].date.dt.year.value_counts().sort_index().items()}}
g["sepet"] = np.where(g.transactions.notna() & (g.transactions > 0), g.birim / g.transactions, np.nan)

# ---------------------------------------------------------------- magaza nitelikleri
g = g.merge(st, on="store_nbr", how="left")
K["magaza"] = {"sube": int(len(st)), "sehir": int(st.city.nunique()), "eyalet": int(st.state.nunique()),
               "tip": {k: int(v) for k, v in st.type.value_counts().sort_index().items()},
               "kume": int(st.cluster.nunique()),
               "kume_buyukluk": {int(k): int(v) for k, v in st.cluster.value_counts().sort_index().items()},
               "tek_subeli_kume": sorted(int(k) for k, v in st.cluster.value_counts().items() if v == 1),
               "sehir_sube": {k: int(v) for k, v in st.city.value_counts().head(8).items()}}

# ---------------------------------------------------------------- KARAR 7 tatiller
h = hol.copy()
h = h[~((h.type == "Holiday") & (h.transferred))]        # tasinmis: o tarihte tatil degil
calisma = h[h.type == "Work Day"][["date"]].assign(telafi=True)
h = h[h.type != "Work Day"]
ulusal = set(h[h.locale == "National"].date)
bolge = h[h.locale == "Regional"].groupby("locale_name").date.apply(set).to_dict()
yerel = h[h.locale == "Local"].groupby("locale_name").date.apply(set).to_dict()
g["tatil_ulusal"] = g.date.isin(ulusal)
g["tatil_bolgesel"] = [d in bolge.get(s, set()) for d, s in zip(g.date, g.state)]
g["tatil_yerel"] = [d in yerel.get(c, set()) for d, c in zip(g.date, g.city)]
g["tatil"] = g.tatil_ulusal | g.tatil_bolgesel | g.tatil_yerel
g = g.merge(calisma, on="date", how="left")
g["telafi"] = g.telafi.fillna(False)
K["tatil"] = {"tasinmis_dusulen": int(hol.transferred.sum()), "telafi_is_gunu": int(len(calisma)),
              "ulusal_gun": len(ulusal), "bolgesel_eyalet": len(bolge), "yerel_sehir": len(yerel),
              "acik_gunde_tatil_orani": round(float(g[g.acik].tatil.mean()) * 100, 2)}

# ---------------------------------------------------------------- KARAR 8 petrol
o = oil.set_index("date").reindex(tam).dcoilwtico.ffill().bfill().rename("petrol")
g = g.merge(o, left_on="date", right_index=True, how="left")
K["petrol"] = {"ham_satir": len(oil), "eksik_ham": int(oil.dcoilwtico.isna().sum()),
               "min": float(oil.dcoilwtico.min()), "max": float(oil.dcoilwtico.max())}

# ---------------------------------------------------------------- takvim alanlari
g["yil"] = g.date.dt.year; g["ay"] = g.date.dt.to_period("M").astype(str)
g["hafta_gunu"] = g.date.dt.dayofweek; g["ayin_gunu"] = g.date.dt.day
g["maas_gunu"] = g.ayin_gunu.isin([15]) | (g.date.dt.is_month_end)   # Ekvador'da maas 15 ve ay sonu

# ---------------------------------------------------------------- KARAR 6 ortak pencere
son_acilis = acilis.drop(52).max()
PEN0 = (son_acilis + pd.Timedelta(days=1)).normalize()
PEN1 = tr.date.max()
pen = g[(g.date >= PEN0) & (g.date <= PEN1) & (g.store_nbr != 52)]
K["pencere"] = {"bas": str(PEN0.date()), "son": str(PEN1.date()),
                "takvim_gun": int((PEN1 - PEN0).days + 1),
                "sube": int(pen.store_nbr.nunique()),
                "disarida": {"52": {"acilis": str(acilis[52].date()),
                                    "acik_gun": int(g[(g.store_nbr == 52) & g.acik].shape[0])}},
                "en_az_acik_gun": int(pen[pen.acik].groupby("store_nbr").size().min()),
                "gerekce": "tum subelerin (52 haric) acik oldugu en genis aralik"}
g["pencere"] = (g.date >= PEN0) & (g.date <= PEN1)

# ---------------------------------------------------------------- kategori paneli (sube x kategori x ay)
tr2 = tr.merge(acilis, on="store_nbr")
tr2 = tr2[tr2.date >= tr2.acilis]
tr2["ay"] = tr2.date.dt.to_period("M").astype(str)
kat = tr2.groupby(["store_nbr", "family", "ay"], as_index=False).sales.sum().rename(columns={"sales": "birim"})
kat = kat.merge(st, on="store_nbr", how="left")

g.to_pickle(OUT / "gun.pkl"); kat.to_pickle(OUT / "kategori.pkl")
json.dump(K, open(OUT / "hazirlik.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"sube-gun paneli : {len(g):,} satir  ({g.acik.sum():,} acik)")
print(f"ortak pencere   : {K['pencere']['bas']} - {K['pencere']['son']}  "
      f"{K['pencere']['sube']} sube, en az {K['pencere']['en_az_acik_gun']} acik gun")
print(f"kategori paneli : {len(kat):,} satir")
print(f"kapali gun      : {K['kapali']['adet']:,} (%{K['kapali']['oran']}), 1 Ocak disi {K['kapali']['ocak1_disi']}")
print(f"islem eksik     : {K['islem']['eksik']} / {K['islem']['acik_sube_gun']:,} acik sube-gun")
print(f"gec acilan sube : {K['acilis']['gec_acilan']}")
print(f"sube 52         : {K['pencere']['disarida']['52']}")
