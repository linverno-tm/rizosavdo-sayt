"""Shriftlarni o'zbek lotin uchun kichraytiradi (subset) va saytga yozadi.

Rubik (Google Fonts lotin to'plami) ichida U+02BB (ʻ — oʻ, gʻ) belgisi yo'q: brauzer uni boshqa
shriftdan olib, sarlavhada «oʻ» notekis chiqadi. Shuning uchun U+02BB ni Rubik'ning o'z
quoteleft (‘) glifiga bog'laymiz — ko'rinishi bir xil, brendbukdagi «Narx yorligʻi» sarlavhasidek.
OFL 1.1: Rubik'da «Reserved Font Name» yo'q, o'zgartirish ruxsat etilgan.

Ishlatish: python tools/shrift.py
"""
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ILDIZ = Path(__file__).resolve().parent.parent
MANBA = ILDIZ / 'manba' / 'shrift'
CHIQ = ILDIZ / 'src' / 'shrift'
CHIQ.mkdir(parents=True, exist_ok=True)

# ASCII, Latin-1, oʻ/gʻ/tutuq, tire, qo'shtirnoq, «», ellipsis, minus, strelka, no-break space
BELGILAR = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) +
            [0x2BB, 0x2BC, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x201E,
             0x2026, 0x2212, 0x2192, 0x2009, 0x202F, 0x2116])


def yasash(manba, nom, ozgartir=None):
    f = TTFont(MANBA / manba)
    if ozgartir:
        ozgartir(f)
    opt = subset.Options()
    opt.flavor = 'woff2'
    opt.layout_features = ['kern', 'liga', 'calt', 'tnum', 'lnum', 'case']
    opt.name_IDs = ['*']
    s = subset.Subsetter(opt)
    s.populate(unicodes=BELGILAR)
    s.subset(f)
    f.flavor = 'woff2'
    yol = CHIQ / nom
    f.save(yol)
    print(nom, yol.stat().st_size, 'bayt')


def rubik_okina(f):
    """U+02BB (ʻ) → shu shriftning ‘ glifi (tor, harfga yopishgan)."""
    for jadval in f['cmap'].tables:
        if jadval.isUnicode() and 0x2018 in jadval.cmap:
            jadval.cmap[0x2BB] = jadval.cmap[0x2018]


yasash('rubik-lat.woff2', 'rubik.woff2', rubik_okina)
def nunito_belgilar(f):
    """Nunito'da U+02BB (500 birlik) va U+02BC (300) keng — «O ʻyinchoq», «Qur ʼon» boʻlib chiqadi.
    Ularni ‘ va ’ glifiga (211) bogʻlaymiz."""
    rubik_okina(f)
    for jadval in f['cmap'].tables:
        if jadval.isUnicode() and 0x2019 in jadval.cmap:
            jadval.cmap[0x2BC] = jadval.cmap[0x2019]


yasash('nunito-lat.woff2', 'nunito.woff2', nunito_belgilar)
