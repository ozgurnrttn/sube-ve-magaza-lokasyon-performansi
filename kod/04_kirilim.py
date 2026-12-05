# -*- coding: utf-8 -*-
"""Bolge, magaza tipi, donem ve kategori kirilimlari + mevsimsellik + deprem etkisi."""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
g = pd.read_pickle(OUT / "gun.pkl"); kat = pd.read_pickle(OUT / "kategori.pkl")
T = pd.read_pickle(OUT / "sube.pkl")
S = json.load(open(OUT / "kpi.json", encoding="utf-8"))

a = g[g.acik].copy()
p = a[a.pencere & (a.store_nbr != 52)].copy()

def tab(d, k):
    t = d.groupby(k).agg(sube=("store_nbr", "nunique"), acik_gun=("acik", "size"),
                         birim=("birim", "sum"), islem=("transactions", "sum"),
                         gun_islem=("transactions", "mean"), gun_birim=("birim", "mean"),
                         kategori=("satan_kategori", "mean"))
    t["birim_islem"] = (t.birim / t.islem).round(2)
    t["kategori"] = (t.kategori / 33 * 100).round(1)
    t["gun_islem"] = t.gun_islem.round(0); t["gun_birim"] = t.gun_birim.round(0)
    t["pay"] = (t.birim / t.birim.sum() * 100).round(2)
    return t.reset_index().to_dict("records")

# ---------------------------------------------------------------- 1) BOLGE (madde 9, 10)
S["eyalet"] = tab(p, "state")
S["sehir"] = [r for r in tab(p, "city")]
S["harita_notu"] = ("Konum kaynagi stores.csv'deki sehir ve eyalet ADLARIDIR; veri setinde "
                    "koordinat, adres veya posta kodu yoktur. Harita bu yuzden nokta degil, "
                    "eyalet duzeyinde toplulastirilmis gorsellestirmedir. Sube duzeyinde konum "
                    "ifsa edilmez; eyalet adlari Ekvador'un resmi idari bolumleridir.")
S["bolge_yogunlasma"] = {
    "pichincha_sube": int((T.state == "Pichincha").sum()),
    "pichincha_pay": round(float(p[p.state == "Pichincha"].birim.sum() / p.birim.sum() * 100), 1),
    "guayas_sube": int((T.state == "Guayas").sum()),
    "guayas_pay": round(float(p[p.state == "Guayas"].birim.sum() / p.birim.sum() * 100), 1),
    "tek_subeli_eyalet": int((T.state.value_counts() == 1).sum()),
}

# ---------------------------------------------------------------- 2) MAGAZA TIPI
S["tip"] = tab(p, "type")
S["kume"] = tab(p[p.cluster.isin(T.cluster.value_counts()[lambda x: x >= 3].index)], "cluster")

# ---------------------------------------------------------------- 3) DONEM (madde 9)
ay = a.groupby("ay").agg(sube=("store_nbr", "nunique"), islem=("transactions", "sum"),
                         birim=("birim", "sum"), gun=("date", "nunique")).reset_index()
ay["sube_gun_islem"] = (ay.islem / a.groupby("ay").size().values).round(0)
S["ay"] = ay.round(0).to_dict("records")

# yillik buyume: ayni subeler, ayni aylar (like-for-like)
son = a[(a.date > "2016-08-15") & (a.date <= "2017-08-15")]
onc = a[(a.date > "2015-08-15") & (a.date <= "2016-08-15")]
ortak_s = sorted(set(son.store_nbr) & set(onc.store_nbr))
b1 = son[son.store_nbr.isin(ortak_s)].groupby("store_nbr").transactions.mean()
b0 = onc[onc.store_nbr.isin(ortak_s)].groupby("store_nbr").transactions.mean()
buy = ((b1 / b0 - 1) * 100).round(1)
S["buyume"] = {"sube": len(ortak_s), "medyan": float(buy.median()), "ort": round(float(buy.mean()), 1),
               "artan": int((buy > 0).sum()), "azalan": int((buy < 0).sum()),
               "en_iyi": [{"sube": int(i), "buyume": float(buy[i]), "sehir": T.city[i]} for i in buy.nlargest(5).index],
               "en_kotu": [{"sube": int(i), "buyume": float(buy[i]), "sehir": T.city[i]} for i in buy.nsmallest(5).index],
               "not": "Ayni subelerin ayni 12 aylik pencereleri karsilastirildi (like-for-like); "
                      "yeni acilan subeler bu hesaba girmez."}

# gun ve ay endeksleri
GUN = ["Pazartesi", "Sali", "Carsamba", "Persembe", "Cuma", "Cumartesi", "Pazar"]
hg = p.groupby("hafta_gunu").transactions.mean()
S["hafta_gunu"] = [{"gun": GUN[i], "islem": round(float(hg[i]), 0),
                    "endeks": round(float(hg[i] / hg.mean() * 100), 1)} for i in range(7)]
AY = ["Ocak", "Subat", "Mart", "Nisan", "Mayis", "Haziran", "Temmuz", "Agustos", "Eylul", "Ekim", "Kasim", "Aralik"]
mi = a.assign(m=a.date.dt.month).groupby("m").transactions.mean()
S["ay_endeks"] = [{"ay": AY[i - 1], "endeks": round(float(mi[i] / mi.mean() * 100), 1)} for i in range(1, 13)]
S["maas_gunu"] = {"maas": round(float(p[p.maas_gunu].transactions.mean()), 0),
                  "diger": round(float(p[~p.maas_gunu].transactions.mean()), 0),
                  "endeks": round(float(p[p.maas_gunu].transactions.mean() / p[~p.maas_gunu].transactions.mean() * 100), 1)}
S["tatil_etkisi"] = {"tatil": round(float(p[p.tatil].transactions.mean()), 0),
                     "normal": round(float(p[~p.tatil].transactions.mean()), 0),
                     "endeks": round(float(p[p.tatil].transactions.mean() / p[~p.tatil].transactions.mean() * 100), 1),
                     "tatil_gun": int(p.tatil.sum())}

# ---------------------------------------------------------------- 4) DEPREM (16 Nisan 2016)
D = pd.Timestamp("2016-04-16")
onc14 = a[(a.date >= D - pd.Timedelta(days=28)) & (a.date < D)].groupby("store_nbr").transactions.mean()
son14 = a[(a.date >= D) & (a.date < D + pd.Timedelta(days=14))].groupby("store_nbr").transactions.mean()
dep = ((son14 / onc14 - 1) * 100).dropna()
etk = T.join(dep.rename("degisim"), how="inner")
S["deprem"] = {"tarih": "2016-04-16", "sube": int(len(etk)),
               "ulke_medyan": round(float(dep.median()), 1),
               "manabi_esmeraldas": round(float(etk[etk.state.isin(["Manabi", "Esmeraldas"])].degisim.median()), 1),
               "manabi_esmeraldas_sube": int(etk.state.isin(["Manabi", "Esmeraldas"]).sum()),
               "diger": round(float(etk[~etk.state.isin(["Manabi", "Esmeraldas"])].degisim.median()), 1),
               "en_cok_artan": [{"sube": int(i), "sehir": etk.city[i], "degisim": round(float(etk.degisim[i]), 1)}
                                for i in etk.degisim.nlargest(4).index],
               "not": "16 Nisan 2016 Ekvador depremi. Oncesi 28 gun ile sonrasi 14 gun karsilastirildi. "
                      "Bu bir gozlemdir; depremin etkisini digerlerinden ayiran bir tasarim yoktur."}

# ---------------------------------------------------------------- 5) KATEGORI (madde 9)
kp = kat[kat.ay >= "2015-11"]
kt = kp.groupby("family").birim.sum().sort_values(ascending=False)
S["kategori"] = [{"kategori": k, "birim": float(v), "pay": round(float(v / kt.sum() * 100), 2)}
                 for k, v in kt.items()]
# sube x kategori payi -> uzmanlasma
pv = kp.pivot_table(index="store_nbr", columns="family", values="birim", aggfunc="sum").fillna(0)
pay = pv.div(pv.sum(axis=1), axis=0) * 100
ulke = kt / kt.sum() * 100
sapma = pay.sub(ulke, axis=1)
S["kategori_sapma"] = []
for k in kt.head(8).index:
    S["kategori_sapma"].append({"kategori": k, "ulke_pay": round(float(ulke[k]), 2),
                                "min": round(float(pay[k].min()), 2), "max": round(float(pay[k].max()), 2),
                                "min_sube": int(pay[k].idxmin()), "max_sube": int(pay[k].idxmax())})
S["uzmanlasma"] = [{"sube": int(i), "sehir": T.city.get(i), "kategori": sapma.loc[i].idxmax(),
                    "fazla_puan": round(float(sapma.loc[i].max()), 1)}
                   for i in sapma.max(axis=1).nlargest(6).index]
# bolge x kategori
bk = kp.groupby(["state", "family"]).birim.sum().unstack(fill_value=0)
bk = (bk.div(bk.sum(axis=1), axis=0) * 100).round(2)
S["bolge_kategori"] = bk[kt.head(6).index].reset_index().to_dict("records")

# ---------------------------------------------------------------- 6) BENZER MAGAZA GRUPLARI (madde 11)
oz = T[["gun_islem", "birim_islem", "kategori", "hafta_sonu", "tatil_endeks", "promo"]].copy()
oz["gun_islem"] = np.log(oz.gun_islem)
Z = (oz - oz.mean()) / oz.std()
from scipy.cluster.hierarchy import linkage, fcluster
L = linkage(Z.values, method="ward")
for k in (3, 4, 5, 6):
    T[f"grup{k}"] = fcluster(L, k, criterion="maxclust")
from sklearn.metrics import silhouette_score
sil = {k: round(float(silhouette_score(Z.values, T[f"grup{k}"])), 3) for k in (3, 4, 5, 6)}
KG = max(sil, key=sil.get)
T["grup"] = T[f"grup{KG}"]
S["grup"] = {"yontem": "Ward hiyerarsik kumeleme, 6 standartlastirilmis davranis ozelligi "
                       "(log gunluk islem, islem basina birim, kategori genisligi, hafta sonu endeksi, "
                       "tatil endeksi, promosyon yogunlugu)",
             "silhouette": sil, "secilen_k": int(KG),
             "gruplar": []}
for gid, sub in T.groupby("grup"):
    S["grup"]["gruplar"].append({
        "grup": int(gid), "sube": int(len(sub)),
        "gun_islem": round(float(sub.gun_islem.median()), 0),
        "birim_islem": round(float(sub.birim_islem.median()), 2),
        "kategori": round(float(sub.kategori.median()), 1),
        "hafta_sonu": round(float(sub.hafta_sonu.median()), 1),
        "tipler": ", ".join(f"{k}:{v}" for k, v in sub.type.value_counts().sort_index().items()),
        "sehirler": ", ".join(sorted(sub.city.unique())[:4]) + ("..." if sub.city.nunique() > 4 else ""),
        "uyeler": sorted(int(x) for x in sub.index)})
S["kume_uyari"] = {"tek_subeli_kume": sorted(int(k) for k, v in T.cluster.value_counts().items() if v == 1),
                   "iki_subeli_kume": sorted(int(k) for k, v in T.cluster.value_counts().items() if v == 2),
                   "not": "Uyesi 3'ten az olan kumelerde sube ici siralama yapilmaz; bu subeler "
                          "yalnizca davranis grubu icinde degerlendirilir."}

T.to_pickle(OUT / "sube.pkl")
json.dump(S, open(OUT / "kpi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("EYALET (ilk 6):")
for r in sorted(S["eyalet"], key=lambda x: -x["pay"])[:6]:
    print(f"  {r['state'][:24]:26s} {r['sube']:>2} sube  gunluk {r['gun_islem']:>6.0f} islem  pay %{r['pay']}")
print("\nTIP:")
for r in S["tip"]:
    print(f"  {r['type']}  {r['sube']:>2} sube  gunluk {r['gun_islem']:>6.0f} islem  sepet {r['birim_islem']}  kat %{r['kategori']}")
print(f"\nBUYUME (like-for-like, {S['buyume']['sube']} sube): medyan %{S['buyume']['medyan']}, "
      f"artan {S['buyume']['artan']} / azalan {S['buyume']['azalan']}")
print(f"HAFTA SONU: Cmt {S['hafta_gunu'][5]['endeks']} / Paz {S['hafta_gunu'][6]['endeks']} / Sali {S['hafta_gunu'][1]['endeks']}")
print(f"MAAS GUNU endeks {S['maas_gunu']['endeks']} | TATIL endeks {S['tatil_etkisi']['endeks']}")
print(f"DEPREM: ulke medyan %{S['deprem']['ulke_medyan']}, Manabi+Esmeraldas %{S['deprem']['manabi_esmeraldas']} "
      f"({S['deprem']['manabi_esmeraldas_sube']} sube), diger %{S['deprem']['diger']}")
print(f"\nGRUPLAR (silhouette {sil}, secilen k={KG}):")
for r in S["grup"]["gruplar"]:
    print(f"  grup {r['grup']}: {r['sube']:>2} sube  gunluk {r['gun_islem']:>6.0f}  sepet {r['birim_islem']:>5}  "
          f"kat %{r['kategori']:>5}  hs {r['hafta_sonu']:>5}  [{r['tipler']}]")
print("\nUZMANLASMA (ulke ortalamasindan en cok sapan):")
for r in S["uzmanlasma"]:
    print(f"  sube {r['sube']:>2} ({r['sehir']}): {r['kategori']} +{r['fazla_puan']} puan")
