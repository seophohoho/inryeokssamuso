import costume
import remix
import street
from modern import (BLACK, BLUE, BROWN, CAMEL, CHARCOAL, CREAM, GRAY, KHAKI, LIGHT, LONG, NAVY, ORANGE, PINK, RED, STONE, WHITE, WINE,
                    blouse, bomber, buttoned, cardigan, check, coat, fleece, football, halfzip, hoodie, hue, jacket, knit, knitvest, lapel, letters, polo, poster, puffer, raglan, rider, santa, shirt, stripe, sweat, tee, tie, tracktop, trench, trucker, tweed, varsity, windbreaker, ziphood)
from wear import Garment


def ribbon(s):
    return "red", -1 if abs(s.x) < 0.6 and s.z > 23.4 else 1


def blazer(s):
    if s.part == "bow":
        return ribbon(s)
    if s.arm:
        return ("linen", 0) if s.along > 0.88 else ("navy", 0)
    if s.notch(19.4, 0.42) or s.collar(0.8):
        return "linen", 0
    if s.notch(18, 0.6) or s.collar(1.8):
        return "navy", 1
    if s.line():
        return ("gold", 1) if s.band(16.8, 18) else ("navy", -1)
    return "navy", 0


def school(s):
    if s.arm:
        return ("snow", 0) if s.along > 0.88 else ("steel", 0)
    found = s.z > 19.6 and tie(s, WINE, 20, 2) or lapel(s, hue(STONE, 1), 18)
    if found:
        return found
    if s.front and -3.8 < s.x < -1.8 and s.band(19.4, 21.6):
        return "gold", 1
    if s.line():
        return ("gold", 1) if s.band(16.6, 17.6) or s.band(14.2, 15.2) else ("steel", -1)
    return "steel", 0


def schoolvest(s):
    if s.part == "bow":
        return ribbon(s)
    if s.arm:
        return "snow", -1 if s.along > 0.84 else 0
    if s.notch(22.2, 0.6) or s.collar(1.2):
        return "snow", 0
    if s.notch(20.6, 0.7) or s.band(14, 14.9):
        return "snow", -1
    return "navy", 0 if s.z < 14 else 1


def sailor(s):
    if s.part == "bow":
        return ribbon(s)
    if s.arm:
        return ("navy", 1) if s.along > 0.4 else ("snow", 0)
    if s.notch(24, 0.5):
        return None
    if s.front and s.notch(20.8, 0.72) or not s.front and s.z > 20.2 and abs(s.x) < 4:
        rim = abs((s.z - 20.8) * 0.72 - abs(s.x)) < 0.9 if s.front else s.z < 21.3
        return ("snow", 0) if rim and not s.front else ("navy", 1)
    if s.collar(1.8):
        return "navy", 1
    return "snow", 0


def schoolcardigan(s):
    if s.arm:
        return "camel", -1 if s.along > 0.82 else 0
    found = s.z > 19.6 and tie(s, NAVY, 19.8, 2)
    if found:
        return found
    if s.notch(18.4, 0.46) or s.collar(1.4):
        return "snow", 0
    if s.notch(17, 0.6) or s.front and abs(s.x) < 1.2:
        return ("snow", 0) if s.x > 0 and s.z < 17.6 and s.z % 2.4 < 1 else ("camel", -1)
    return "camel", -1 if s.z < 12.8 or s.front and 2 < abs(s.x) < 4 and s.band(14.6, 15.6) else 0


BOW = (((1.5, 5.1, 24.4), (1.2, 0.9, 0.9), "bow"), ((-1.5, 5.1, 24.4), (1.2, 0.9, 0.9), "bow"), ((0.7, 5.8, 23.0), (0.7, 0.6, 0.9), "bow"), ((-0.7, 5.8, 23.0), (0.7, 0.6, 0.9), "bow"))
RIBBON = tuple(((x, y + 0.3, z), r, part) for (x, y, z), r, part in BOW)
NECK = tuple(((0, 0.1, z), (w, w * 0.94, 0.9), "roll") for z, w in ((26.0, 3.7), (26.9, 3.4), (27.7, 3.2)))
HOOD = tuple(((x, y, z), r, "hood") for x, y, z, r in (
    (0, -4.0, 25.2, (3.7, 1.9, 2.5)), (-3.2, -2.5, 26.4, (1.7, 1.8, 1.4)), (3.2, -2.5, 26.4, (1.7, 1.8, 1.4)),
    (-3.7, -0.4, 26.4, (1.5, 1.8, 1.3)), (3.7, -0.4, 26.4, (1.5, 1.8, 1.3)), (-3.0, 1.7, 25.8, (1.4, 1.5, 1.2)), (3.0, 1.7, 25.8, (1.4, 1.5, 1.2))))
TEE = {"grow": 0.9, "sleeve": 0.52, "cuff": ((0, 0.8), (0.52, 1.4)), "hem": (12, 0.9, 0.9)}
CROP = {"grow": 0.6, "sleeve": 0.42, "cuff": ((0, 0.5), (0.42, 0.7)), "hem": (15.8, 0.6, 0.6)}
LAYER = {"grow": 0.8, "sleeve": LONG, "cuff": ((0, 0.8), (0.46, 1.3), (0.55, 0.4), (0.94, 0.4)), "hem": (12.2, 0.8, 0.8)}
SLIM = {"grow": 0.6, "sleeve": LONG, "cuff": ((0, 0.5), (0.94, 0.5)), "hem": (13, 0.6, 0.6)}
POLO = {"grow": 0.5, "sleeve": 0.46, "cuff": ((0, 0.5), (0.46, 0.7)), "hem": (14.2, 0.5, 0.5)}
PUFF = {"grow": 0.6, "sleeve": 0.46, "cuff": ((0, 0.8), (0.2, 1.5), (0.36, 1.2), (0.46, 0.4)), "hem": (13.6, 0.7, 0.7)}
SHIRT = {"grow": 0.8, "sleeve": LONG, "cuff": ((0, 0.8), (0.8, 1.0), (0.94, 0.5)), "hem": (11.8, 0.9, 0.9)}
SWEAT = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 0.9), (0.8, 1.2), (0.86, 0.6), (0.94, 0.5)), "hem": (13, 0.8, 0.8)}
HOODIE = {**SWEAT, "extra": HOOD}
CROPZIP = {**SWEAT, "grow": 0.8, "hem": (15.4, 0.7, 0.7), "extra": HOOD}
ZIPPED = {**SWEAT, "extra": NECK}
VEST = {"grow": 0.7, "sleeve": LONG, "cuff": ((0, 0.5), (0.7, 1.0), (0.94, 0.3)), "hem": (13.4, 0.7, 0.7)}
SHRUG = {"grow": 0.6, "sleeve": LONG, "cuff": ((0, 0.5), (0.8, 0.8), (0.94, 0.4)), "hem": (15.4, 0.5, 0.5)}
CARDIGAN = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.8), (0.8, 1.1), (0.94, 0.6)), "hem": (11.8, 1.0, 1.0)}
BLOUSON = {"grow": 1.1, "sleeve": LONG, "cuff": ((0, 1.0), (0.8, 1.2), (0.86, 0.6), (0.94, 0.5)), "hem": (13.6, 0.9, 0.9)}
TRUCKER = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.8), (0.94, 0.6)), "hem": (15, 0.8, 0.8)}
SHELL = {"grow": 1.1, "sleeve": LONG, "cuff": ((0, 1.0), (0.84, 1.2), (0.94, 0.5)), "hem": (13, 0.9, 0.9), "extra": HOOD}
PUFFER = {"grow": 1.6, "sleeve": LONG, "cuff": ((0, 1.5), (0.8, 1.5), (0.88, 0.7), (0.94, 0.5)), "hem": (15, 1.3, 1.3), "extra": NECK}
PARKA = {"grow": 1.4, "sleeve": LONG, "cuff": ((0, 1.3), (0.8, 1.3), (0.88, 0.7), (0.94, 0.5)), "hem": (5, 2.0, 2.2), "extra": NECK}
COAT = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 0.9), (0.94, 0.9)), "hem": (6, 1.9, 2.0)}
TRENCH = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.9), (0.94, 1.0)), "hem": (8.6, 2.2, 2.4)}
JACKET = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.9), (0.86, 0.8), (0.94, 0.5)), "hem": (12, 1.0, 1.0)}
TWEED = {"grow": 0.7, "sleeve": LONG, "cuff": ((0, 0.7), (0.94, 0.7)), "hem": (14.4, 0.7, 0.7)}
RIDER = {"grow": 0.8, "sleeve": LONG, "cuff": ((0, 0.8), (0.94, 0.6)), "hem": (14.6, 0.7, 0.7)}
JERSEY = {"grow": 0.7, "sleeve": 0.46, "cuff": ((0, 0.6), (0.46, 1.0)), "hem": (13.4, 0.8, 0.8)}
SANTA = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.8), (0.76, 0.9), (0.8, 1.5), (0.94, 1.4)), "hem": (12.8, 1.4, 1.4), "extra": NECK}
LABCOAT = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.8), (0.94, 0.8)), "hem": (8.6, 1.7, 1.8)}
APRON = {**SHIRT, "hem": (10.8, 0.9, 0.9)}
UNIFORM = {**JACKET, "grow": 0.8, "hem": (13, 0.9, 0.9)}
DOBOK = {"grow": 0.9, "sleeve": 0.8, "cuff": ((0, 0.8), (0.8, 1.4)), "hem": (12.6, 1.1, 1.1)}
CHEER = {"grow": 0.6, "sleeve": -1, "hem": (16.6, 0.6, 0.6)}
GOREUM = tuple(((1.2, 5.3, z), (0.95, 0.7, 1.1), "tie") for z in (14.4, 15.8, 17.2, 18.6, 20))
JEOGORI = {"grow": 0.8, "sleeve": LONG, "cuff": ((0, 0.8), (0.5, 1.5), (0.94, 0.7)), "hem": (18.6, 0.8, 0.8), "extra": GOREUM}
GOWN = {"grow": 0.6, "sleeve": -1, "hem": (4.8, 2.6, 2.8)}
RAIN = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 0.9), (0.94, 1.0)), "hem": (8.6, 2.0, 2.2), "extra": HOOD}
TURTLE = {**SLIM, "extra": NECK}
FLORAL = {**PUFF, "hem": (8.4, 2.0, 2.2)}

GARMENTS = (
    Garment("female_tee", tee(WHITE), **TEE),
    Garment("female_tee_black", tee(BLACK), **TEE),
    Garment("female_tee_pink", tee(PINK), **TEE),
    Garment("female_croptee", tee(WHITE), **CROP),
    Garment("female_croptee_black", tee(BLACK), **CROP),
    Garment("female_graphic", tee(CHARCOAL, art=poster(PINK, RED)), **TEE),
    Garment("female_layered", tee(GRAY, inner=WHITE), **LAYER),
    Garment("female_raglan", raglan(WHITE, PINK), **{**SLIM, "sleeve": 0.68}),
    Garment("female_stripe", stripe(CREAM, NAVY), **SLIM),
    Garment("female_stripe_black", stripe(BLACK, WHITE), **SLIM),
    Garment("female_polo", polo(NAVY, WHITE), **POLO),
    Garment("female_polo_pink", polo(PINK, WHITE), **POLO),
    Garment("female_blouse", blouse(WHITE), **PUFF),
    Garment("female_blouse_blue", blouse(LIGHT), **PUFF),
    Garment("female_shirt", shirt(WHITE), **SHIRT),
    Garment("female_shirt_blue", shirt(LIGHT), **SHIRT),
    Garment("female_shirt_stripe", shirt(WHITE, BLUE), **SHIRT),
    Garment("female_check_blue", check(LIGHT), **SHIRT),
    Garment("female_sweat", sweat(GRAY), **SWEAT),
    Garment("female_sweat_pink", sweat(PINK, letters(WHITE, 17.6)), **SWEAT),
    Garment("female_sweat_navy", sweat(NAVY, letters(WHITE, 17.6)), **SWEAT),
    Garment("female_hoodie", hoodie(GRAY), **HOODIE),
    Garment("female_hoodie_black", hoodie(BLACK), **HOODIE),
    Garment("female_hoodie_pink", hoodie(PINK), **HOODIE),
    Garment("female_cropzip", ziphood(GRAY), **CROPZIP),
    Garment("female_cropzip_black", ziphood(BLACK), **CROPZIP),
    Garment("female_ziphood", ziphood(NAVY), **HOODIE),
    Garment("female_halfzip", halfzip(CREAM, BROWN), **ZIPPED),
    Garment("female_knit", knit(CREAM), **SWEAT),
    Garment("female_knit_pink", knit(PINK), **SWEAT),
    Garment("female_knitvest", knitvest(GRAY, wide=4.2), **VEST),
    Garment("female_cropcardigan", buttoned(WHITE, GRAY, 15.4), **SHRUG),
    Garment("female_cropcardigan_black", buttoned(BLACK, WHITE, 15.4), **SHRUG),
    Garment("female_cropcardigan_pink", buttoned(PINK, WHITE, 15.4), **SHRUG),
    Garment("female_cardigan", cardigan(GRAY), **CARDIGAN),
    Garment("female_varsity", varsity(NAVY), **{**BLOUSON, "extra": NECK}),
    Garment("female_varsity_black", varsity(BLACK, WHITE, PINK), **{**BLOUSON, "extra": NECK}),
    Garment("female_bomber", bomber(KHAKI), **BLOUSON),
    Garment("female_trucker", trucker(BLUE, low=15), **TRUCKER),
    Garment("female_trucker_light", trucker(LIGHT, low=15), **TRUCKER),
    Garment("female_windbreaker", windbreaker(WHITE, LIGHT, NAVY), **SHELL),
    Garment("female_windbreaker_pink", windbreaker(GRAY, PINK), **SHELL),
    Garment("female_fleece", fleece(CREAM, BROWN), **{**BLOUSON, "extra": NECK}),
    Garment("female_fleece_brown", fleece(CAMEL, WHITE), **{**BLOUSON, "extra": NECK}),
    Garment("female_padding", puffer(WHITE), **PUFFER),
    Garment("female_padding_black", puffer(BLACK), **PUFFER),
    Garment("female_padding_pink", puffer(PINK), **PUFFER),
    Garment("female_longpadding", puffer(BLACK), **PARKA),
    Garment("female_longpadding_white", puffer(WHITE, GRAY), **PARKA),
    Garment("female_coat", coat(BLACK, GRAY), **COAT),
    Garment("female_coat_camel", coat(CAMEL, BLACK), **COAT),
    Garment("female_trench", trench(CAMEL), **TRENCH),
    Garment("female_jacket", jacket(CHARCOAL), **JACKET),
    Garment("female_tweed", tweed(CREAM, NAVY, NAVY), **TWEED),
    Garment("female_tweed_pink", tweed(PINK, WHITE, BLACK), **TWEED),
    Garment("female_rider", rider(), **RIDER),
    Garment("female_football", football(LIGHT, WHITE, NAVY), **JERSEY),
    Garment("female_tracktop", tracktop(NAVY), **ZIPPED),
    Garment("female_blazer", blazer, grow=0.8, sleeve=LONG, cuff=((0, 0.8), (0.86, 0.6), (0.94, 0.3)), hem=(11.6, 1.0, 1.1), extra=BOW, shaped=False),
    Garment("female_school", school, grow=0.8, sleeve=LONG, cuff=((0, 0.8), (0.86, 0.6), (0.94, 0.3)), hem=(12, 1.0, 1.0), shaped=False),
    Garment("female_schoolvest", schoolvest, grow=0.7, sleeve=LONG, cuff=((0, 0.5), (0.7, 1.0), (0.94, 0.3)), hem=(13, 0.7, 0.7), extra=RIBBON, shaped=False),
    Garment("female_sailor", sailor, sleeve=0.48, cuff=((0, 0.6), (0.48, 0.9)), hem=(12.8, 0.8, 0.8), extra=RIBBON, shaped=False),
    Garment("female_schoolcardigan", schoolcardigan, grow=0.9, sleeve=LONG, cuff=((0, 0.8), (0.8, 1.2), (0.94, 0.7)), hem=(11.8, 1.0, 1.0), shaped=False),
    Garment("female_santa", santa(12.8, 16.2), **SANTA),
    Garment("female_wrap", street.wrap, **SHRUG),
    Garment("female_sprint", street.sprint, **{**ZIPPED, "hem": (15.4, 0.7, 0.7)}),
    Garment("female_cherry", street.cherry, **TWEED),
    Garment("female_cat", street.cat, **{**SWEAT, "hem": (11.8, 1.0, 1.0)}),
    Garment("female_shearling", street.shearling, **{**TRUCKER, "hem": (14, 0.9, 0.9)}),
    Garment("female_argyle", street.argyle, **PUFF),
    Garment("female_bolero", street.bolero, **SHRUG),
    Garment("female_anorak", street.anorak, **SHELL),
    Garment("female_bib", street.bib, **POLO),
    Garment("female_bowtie", street.bowtie, **{**PUFF, "extra": RIBBON}),
    Garment("female_labcoat", costume.labcoat(PINK, bare=False), **LABCOAT),
    Garment("female_scrubs", costume.scrubs(PINK, WHITE), **TEE),
    Garment("female_scrubs_blue", costume.scrubs(LIGHT, WHITE), **TEE),
    Garment("female_chef", costume.chef(WHITE, STONE), **JACKET),
    Garment("female_chef_black", costume.chef(BLACK, WHITE), **JACKET),
    Garment("female_apron", costume.apron(WHITE, BROWN, bare=False), **APRON),
    Garment("female_apron_green", costume.apron(CREAM, KHAKI, bare=False), **APRON),
    Garment("female_attendant", costume.attendant(NAVY, ORANGE), **UNIFORM),
    Garment("female_attendant_blue", costume.attendant(LIGHT, NAVY), **UNIFORM),
    Garment("female_dobok", costume.dobok(WHITE, BLACK, BLACK, inner=True), **DOBOK),
    Garment("female_dobok_blue", costume.dobok(BLUE, BLACK, inner=True), **DOBOK),
    Garment("female_cheer", costume.cheer(ORANGE, NAVY), **CHEER),
    Garment("female_cheer_blue", costume.cheer(street.COBALT, street.BUTTER), **CHEER),
    Garment("female_rashguard", costume.rashguard(WHITE, PINK, NAVY), **SLIM),
    Garment("female_rashguard_black", costume.rashguard(BLACK, street.VIOLET), **SLIM),
    Garment("female_hanbok", costume.jeogori(street.BUTTER, WINE, WINE), **JEOGORI),
    Garment("female_hanbok_pink", costume.jeogori(PINK, NAVY, NAVY), **JEOGORI),
    Garment("female_gown", costume.gown(BLACK, hue(BLACK, 2)), **GOWN),
    Garment("female_gown_wine", costume.gown(WINE, hue(WINE, 2)), **GOWN),
    Garment("female_rudolph", costume.rudolph(street.LEAF, WINE), **SWEAT),
    Garment("female_rudolph_red", costume.rudolph(WINE, WHITE), **SWEAT),
    Garment("female_raincoat", costume.raincoat(street.BUTTER, bare=False), **RAIN),
    Garment("female_raincoat_pink", costume.raincoat(PINK, bare=False), **RAIN),
    Garment("female_turtleneck", costume.turtleneck(BLACK), **TURTLE),
    Garment("female_turtleneck_cream", costume.turtleneck(CREAM), **TURTLE),
    Garment("female_turtleneck_pink", costume.turtleneck(PINK), **TURTLE),
    Garment("female_floral", costume.floral(CREAM, RED, WINE), **FLORAL),
    Garment("female_floral_navy", costume.floral(NAVY, WHITE, WHITE), **FLORAL),
    Garment("female_tiedye", costume.tiedye(PINK, street.BUTTER, LIGHT), **TEE),
    Garment("female_tiedye_blue", costume.tiedye(street.COBALT, WHITE, street.VIOLET), **TEE),
    Garment("female_tee_yellow", tee(street.BUTTER), **TEE),
    Garment("female_croptee_pink", tee(PINK), **CROP),
    Garment("female_raglan_navy", raglan(WHITE, NAVY), **{**SLIM, "sleeve": 0.68}),
    Garment("female_polo_green", remix.modest(polo(street.LEAF, WHITE), WHITE), **POLO),
    Garment("female_blouse_pink", remix.modest(blouse(PINK), hue(PINK, 1)), **PUFF),
    Garment("female_shirt_pink", remix.modest(shirt(PINK), hue(PINK, 1)), **SHIRT),
    Garment("female_sweat_violet", sweat(street.VIOLET, letters(WHITE, 17.6)), **SWEAT),
    Garment("female_hoodie_cream", hoodie(CREAM, BROWN), **HOODIE),
    Garment("female_cropzip_pink", ziphood(PINK), **CROPZIP),
    Garment("female_knit_blue", knit(LIGHT), **SWEAT),
    Garment("female_cropcardigan_blue", remix.modest(buttoned(LIGHT, WHITE, 15.4), hue(LIGHT, -1)), **SHRUG),
    Garment("female_cardigan_pink", remix.modest(cardigan(PINK), WHITE), **CARDIGAN),
    Garment("female_padding_violet", puffer(street.VIOLET), **PUFFER),
    Garment("female_coat_pink", remix.modest(coat(PINK, WHITE), WHITE), **COAT),
    Garment("female_tweed_black", tweed(BLACK, WHITE, WHITE), **TWEED),
    Garment("female_tee_heart", tee(WHITE, trim=RED, art=remix.emblem(RED, remix.HEART)), **TEE),
    Garment("female_tee_stripe", remix.printed(tee(WHITE, trim=NAVY), remix.bars(WHITE, NAVY, 2.4), WHITE), **TEE),
    Garment("female_tee_retro", tee(CREAM, trim=WINE, art=remix.ribbons((WINE, PINK, street.BUTTER), 18.6)), **TEE),
    Garment("female_croptee_checker", remix.printed(tee(BLACK), remix.checker(BLACK, WHITE), BLACK), **CROP),
    Garment("female_blouse_dots", remix.modest(remix.printed(blouse(WHITE), remix.polka(WHITE, NAVY), WHITE), hue(WHITE, 1)), **PUFF),
    Garment("female_shirt_gingham", remix.modest(remix.printed(shirt(WHITE), remix.gingham(WHITE, PINK, RED), WHITE), hue(WHITE, 1)), **SHIRT),
    Garment("female_polo_stripe", remix.modest(remix.printed(polo(WHITE, NAVY), remix.bars(WHITE, PINK, 3.2, 1.2), WHITE), NAVY), **POLO),
    Garment("female_sweat_dip", remix.printed(sweat(street.VIOLET), remix.dip(PINK, street.VIOLET, 18.6), street.VIOLET), **SWEAT),
    Garment("female_hoodie_camo", remix.printed(hoodie(PINK), remix.camo(PINK, WHITE, GRAY), PINK), **HOODIE),
    Garment("female_knit_stripe", remix.printed(knit(CREAM), remix.bars(CREAM, WINE, 3.6, 1.4), CREAM), **SWEAT),
    Garment("female_knit_zigzag", remix.printed(knit(NAVY), remix.zigzag(NAVY, WHITE, 18.4, RED), NAVY), **SWEAT),
    Garment("female_cropcardigan_dots", remix.modest(remix.printed(buttoned(NAVY, WHITE, 15.4), remix.polka(NAVY, WHITE), NAVY), hue(NAVY, -1)), **SHRUG),
    Garment("female_cardigan_check", remix.modest(remix.printed(cardigan(CREAM), remix.gingham(CREAM, CAMEL, BROWN, 5), CREAM), WHITE), **CARDIGAN),
    Garment("female_coat_check", remix.printed(coat(CAMEL, BLACK), remix.gingham(CAMEL, hue(CAMEL, -1), BROWN, 5), CAMEL), **COAT),
    Garment("female_padding_leopard", remix.printed(puffer(CAMEL), remix.leopard(CAMEL, BLACK, BROWN), CAMEL), **PUFFER),
)
