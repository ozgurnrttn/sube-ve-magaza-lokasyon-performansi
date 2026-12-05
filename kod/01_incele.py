# -*- coding: utf-8 -*-
"""Ham dosyalarin yapisini, butunlugunu ve bosluklarini cikarir. Hicbir sey uretmez, sadece rapor eder."""
import sys, pathlib
import pandas as pd, numpy as np

V = pathlib.Path(sys.argv[1])
pd.set_option("display.width", 200)

tr = pd.read_csv(V / "train.csv", parse_dates=["date"])
st = pd.read_csv(V / "stores.csv")
tx = pd.read_csv(V / "transactions.csv", parse_dates=["date"])
hol = pd.read_csv(V / "holidays_events.csv", parse_dates=["date"])
oil = pd.read_csv(V / "oil.csv", parse_dates=["date"])

print("=== BOYUTLAR")
for ad, d in [("train", tr), ("stores", st), ("transactions", tx), ("holidays", hol), ("oil", oil)]:
    print(f"  {ad:14s} {len(d):>9,} satir x {d.shape[1]} sutun")

print("\n=== TRAIN")
print(f"  tarih araligi : {tr.date.min().date()} - {tr.date.max().date()}  ({tr.date.nunique()} ayri gun)")
print(f"  sube          : {tr.store_nbr.nunique()}")
print(f"  kategori      : {tr.family.nunique()}")
print(f"  beklenen satir: {tr.date.nunique() * tr.store_nbr.nunique() * tr.family.nunique():,}  gercek: {len(tr):,}")
print(f"  eksik deger   : {tr.isna().sum().to_dict()}")
print(f"  negatif satis : {(tr.sales < 0).sum()}")
print(f"  sifir satis   : {(tr.sales == 0).sum():,} (%{(tr.sales==0).mean()*100:.1f})")
print(f"  sales ondalik : {(tr.sales % 1 != 0).sum():,} satir tam sayi degil (tartili urun)")
print(f"  onpromotion   : min {tr.onpromotion.min()} max {tr.onpromotion.max()}")

# takvim bosluklari
gun = pd.Series(sorted(tr.date.unique()))
tam = pd.date_range(gun.min(), gun.max(), freq="D")
eksik_gun = sorted(set(tam) - set(gun))
print(f"  takvimde olmayan gun: {len(eksik_gun)} -> {[str(d.date()) for d in eksik_gun][:8]}")

print("\n=== SUBE x GUN: kapali gun adayi (tum kategorilerde satis 0)")
sg = tr.groupby(["store_nbr", "date"], as_index=False).sales.sum()
kapali = sg[sg.sales == 0]
print(f"  sube-gun sayisi      : {len(sg):,}")
print(f"  toplam satis 0 olan  : {len(kapali):,} (%{len(kapali)/len(sg)*100:.2f})")
print(f"  kac subede goruluyor : {kapali.store_nbr.nunique()}")
ilk = kapali.groupby("store_nbr").date.agg(["min", "max", "size"]).sort_values("size", ascending=False)
print("  en cok kapali gunu olan 8 sube:")
print(ilk.head(8).to_string())
print("  kapali gunlerin yil dagilimi:", kapali.date.dt.year.value_counts().sort_index().to_dict())
print("  en cok kapali olan 8 takvim gunu:")
print(kapali.date.value_counts().head(8).to_string())

print("\n=== SUBE ACILIS: ilk satis tarihi subelere gore")
acilis = sg[sg.sales > 0].groupby("store_nbr").date.min()
print("  2013-01 sonrasi ilk satis yapan subeler:")
gec = acilis[acilis > "2013-02-01"].sort_values()
print("   ", {int(k): str(v.date()) for k, v in gec.items()})

print("\n=== TRANSACTIONS")
print(f"  tarih araligi : {tx.date.min().date()} - {tx.date.max().date()}")
print(f"  sube          : {tx.store_nbr.nunique()}")
print(f"  eksik deger   : {tx.isna().sum().to_dict()}")
print(f"  islem min/med/max: {tx.transactions.min()} / {tx.transactions.median()} / {tx.transactions.max()}")
# train'de satis var ama transactions yok olan sube-gunler
acik = sg[sg.sales > 0][["store_nbr", "date"]]
bir = acik.merge(tx, on=["store_nbr", "date"], how="left", indicator=True)
print(f"  satis>0 olup islem kaydi OLMAYAN sube-gun: {(bir._merge=='left_only').sum():,} (%{(bir._merge=='left_only').mean()*100:.2f})")
yok = bir[bir._merge == "left_only"]
print("  bunlarin yil dagilimi:", yok.date.dt.year.value_counts().sort_index().to_dict())
print("  en cok etkilenen 8 sube:", yok.store_nbr.value_counts().head(8).to_dict())
# ters yon
ters = tx.merge(sg, on=["store_nbr", "date"], how="left")
print(f"  islem kaydi olup satis 0 olan sube-gun: {int(((ters.sales.fillna(0)==0)).sum())}")

print("\n=== STORES")
print(f"  sube {len(st)} | sehir {st.city.nunique()} | eyalet {st.state.nunique()} | tip {sorted(st.type.unique())} | kume {st.cluster.nunique()}")
print(st.groupby("type").agg(sube=("store_nbr","size"), sehir=("city","nunique")).to_string())
print("  kume buyuklukleri:", st.cluster.value_counts().sort_index().to_dict())
print("  en cok subesi olan sehirler:", st.city.value_counts().head(6).to_dict())
print(f"  train'de olup stores'ta olmayan sube: {set(tr.store_nbr.unique()) - set(st.store_nbr)}")

print("\n=== HOLIDAYS")
print(f"  tarih araligi : {hol.date.min().date()} - {hol.date.max().date()}")
print("  type :", hol.type.value_counts().to_dict())
print("  locale:", hol.locale.value_counts().to_dict())
print(f"  transferred=True: {int(hol.transferred.sum())}")
print(f"  ayni tarihte birden fazla kayit: {int((hol.date.value_counts() > 1).sum())} tarih")
print("  locale_name ornekleri:", sorted(hol.locale_name.unique())[:10])
print(f"  locale_name'ler stores'taki sehir/eyalet adlariyla eslesiyor mu:")
ad = set(st.city) | set(st.state) | {"Ecuador"}
print("   ", sorted(set(hol.locale_name) - ad), "<- eslesmeyenler")

print("\n=== OIL")
print(f"  tarih araligi : {oil.date.min().date()} - {oil.date.max().date()}  satir {len(oil)}")
print(f"  eksik fiyat   : {oil.dcoilwtico.isna().sum()} (%{oil.dcoilwtico.isna().mean()*100:.1f})")
print(f"  fiyat min/max : {oil.dcoilwtico.min()} - {oil.dcoilwtico.max()}")
print(f"  takvim gunu   : {len(pd.date_range(oil.date.min(), oil.date.max(), freq='D'))} (hafta sonu kaydi yok)")

print("\n=== KATEGORILER")
kf = tr.groupby("family").sales.agg(["sum", "mean"]).sort_values("sum", ascending=False)
kf["pay"] = (kf["sum"] / kf["sum"].sum() * 100).round(2)
print(kf.head(12).to_string())
print(f"  ... toplam {len(kf)} kategori; en kucuk 5:", list(kf.tail(5).index))
