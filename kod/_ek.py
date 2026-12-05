# ---------------------------------------------------------------- Turkce sayi eki
# Sayilara gelen ekler, sayinin okunusunun SON kelimesine gore belirlenir.
_OKU = {  # kelime: (son harf, dar unlu, kalin mi)
 "sıfır": ("r", "ı", True), "bir": ("r", "i", False), "iki": ("i", "i", False),
 "üç": ("ç", "ü", False), "dört": ("t", "ü", False), "beş": ("ş", "i", False),
 "altı": ("ı", "ı", True), "yedi": ("i", "i", False), "sekiz": ("z", "i", False),
 "dokuz": ("z", "u", True), "on": ("n", "u", True), "yirmi": ("i", "i", False),
 "otuz": ("z", "u", True), "kırk": ("k", "ı", True), "elli": ("i", "i", False),
 "altmış": ("ş", "ı", True), "yetmiş": ("ş", "i", False), "seksen": ("n", "i", False),
 "doksan": ("n", "ı", True), "yüz": ("z", "ü", False), "bin": ("n", "i", False),
 "milyon": ("n", "u", True), "milyar": ("r", "ı", True),
}
_BIRLER = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_UNLU = "aeıioöuü"
_SERT = "pçtksşhf"

def _son_kelime(n):
    n = abs(int(n))
    if n == 0: return "sıfır"
    if n >= 1_000_000_000 and n % 1_000_000_000 == 0: return "milyar"
    if n >= 1_000_000 and n % 1_000_000 == 0: return "milyon"
    if n >= 1000 and n % 1000 == 0: return "bin"
    if n >= 100 and n % 100 == 0: return "yüz"
    if n % 10: return _BIRLER[n % 10]
    return _ONLAR[(n % 100) // 10]

def _coz(metin):
    s = metin.replace(" ", "").replace("%", "").replace("+", "").replace("−", "").strip()
    s = s.split(" ")[0]
    if "," in s: s = s.split(",")[-1]
    s = "".join(c for c in s if c.isdigit()) or "0"
    return _son_kelime(int(s))

def eke(metin, kip="poss"):
    """Sayiya dogru Turkce eki ekler: %9,6 -> %9,6'si gibi."""
    if not isinstance(metin, str):
        metin = str(int(metin))
    h, v, kalin = _OKU[_coz(metin)]
    unlu = h in _UNLU
    a = "a" if kalin else "e"
    if kip == "poss":     ek = ("s" + v) if unlu else v
    elif kip == "possacc":ek = (("s" + v) if unlu else v) + "n" + v
    elif kip == "possloc":ek = (("s" + v) if unlu else v) + "n" + ("da" if kalin else "de")
    elif kip == "dat":    ek = ("y" + a) if unlu else a
    elif kip == "abl":    ek = ("t" if h in _SERT else "d") + a + "n"
    elif kip == "loc":    ek = ("t" if h in _SERT else "d") + a
    elif kip == "acc":    ek = ("y" + v) if unlu else v
    else: raise ValueError(kip)
    return metin + "'" + ek

