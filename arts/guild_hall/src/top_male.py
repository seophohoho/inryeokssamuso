import costume
import remix
import street
from modern import (BLACK, BLUE, BROWN, CAMEL, CHARCOAL, CREAM, GOLD, GRAY, KHAKI, LIGHT, LONG, NAVY, ORANGE, PINK, RED, STONE, WHITE, WINE,
                    bomber, cardigan, check, coat, fleece, football, halfzip, hoodie, hue, jacket, knit, knitvest, lapel, letters, polo, poster, puffer, raglan, rider, santa, shirt, stripe, sweat, tee, tie, tracktop, trench, trucker, varsity, windbreaker, ziphood)
from wear import Garment


def office(s):
    if s.arm:
        return "snow", -1 if s.along > 0.46 else 0
    if s.front and s.z > 23.6 and abs(s.x) < 1.1:
        return "navy", 0
    if s.front and abs(s.x) < (0.55 if s.z > 21 else 1.1) and s.z > 15.4 + abs(s.x):
        return "navy", -1 if s.z % 2.6 < 0.9 else 1
    if s.notch(22.4, 0.7) or s.collar(1.6):
        return "snow", 1
    if s.front and 2 < abs(s.x) < 4 and s.band(20.4, 21.4):
        return "snow", -1
    return "snow", 0


def suit(s):
    if s.arm:
        return ("snow", 0) if s.along > 0.89 else ("steel", 0)
    found = s.z > 18.8 and tie(s, WINE, 19) or lapel(s, hue(STONE, 1), 17.4)
    if found:
        return found
    if s.front and 1.4 < abs(s.x) < 2.5 and s.z < 18 and s.z % 2.8 < 1:
        return "coal", 0
    return "steel", -1 if s.line() else 0


def school(s):
    if s.arm:
        return ("snow", 0) if s.along > 0.88 else ("gold", 0) if 0.78 < s.along < 0.84 else ("navy", 0)
    found = s.z > 19 and tie(s, WINE, 19.4, 2) or lapel(s, NAVY, 17.6)
    if found:
        return found
    if s.front and -4.2 < s.x < -2 and s.band(19.6, 22):
        return "gold", 1
    if s.line():
        return ("gold", 1) if s.band(16.2, 17.2) or s.band(13.9, 14.9) else ("navy", -1)
    return "navy", 0


def schoolvest(s):
    if s.arm:
        return "snow", -1 if s.along > 0.84 else 0
    found = s.z > 20.6 and tie(s, NAVY, 20.8, 2)
    if found:
        return found
    if s.notch(20, 0.5) or s.collar(1.6) or s.z > 22 and abs(s.x) > 5.6:
        return "snow", 0
    if s.notch(18.2, 0.56) or s.z < 14.2:
        return "navy", 0
    return "ash", -1 if s.front and 1.6 < abs(s.x) < 2.6 and s.z % 2 < 1 else 0


def summer(s):
    if s.arm:
        return ("navy", 1) if s.along > 0.4 else ("snow", 0)
    if s.notch(24.2, 0.5):
        return None
    if s.notch(22.8, 0.75) or s.collar(1.8):
        return "navy", 1
    if s.front and -4.2 < s.x < -1.6 and s.band(18.8, 22):
        return ("gold", 0) if s.z > 21 else ("snow", -1)
    if s.line():
        return ("navy", 1) if s.z % 2.8 < 1 else ("snow", -1)
    return "snow", 0


HOOD = tuple(((x, y, z), r, "hood") for x, y, z, r in (
    (0, -4.6, 25.4, (4.2, 2.0, 2.6)), (-3.6, -2.8, 26.8, (1.9, 1.9, 1.5)), (3.6, -2.8, 26.8, (1.9, 1.9, 1.5)),
    (-4.2, -0.4, 26.8, (1.6, 1.9, 1.4)), (4.2, -0.4, 26.8, (1.6, 1.9, 1.4)), (-3.4, 2.0, 26.2, (1.6, 1.6, 1.3)), (3.4, 2.0, 26.2, (1.6, 1.6, 1.3))))
NECK = tuple(((0, 0.1, z), (w, w * 0.94, 0.9), "roll") for z, w in ((26.4, 4.1), (27.2, 3.8), (27.9, 3.6)))
TEE = {"grow": 0.9, "sleeve": 0.52, "cuff": ((0, 0.8), (0.52, 1.4)), "hem": (11.8, 0.9, 0.9)}
LAYER = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.8), (0.46, 1.3), (0.55, 0.4), (0.94, 0.4)), "hem": (12, 0.9, 0.9)}
SLIM = {"grow": 0.7, "sleeve": LONG, "cuff": ((0, 0.6), (0.94, 0.6)), "hem": (12.4, 0.7, 0.7)}
POLO = {"grow": 0.7, "sleeve": 0.48, "cuff": ((0, 0.6), (0.48, 0.9)), "hem": (12.6, 0.7, 0.7)}
SHIRT = {"grow": 0.8, "sleeve": LONG, "cuff": ((0, 0.8), (0.8, 1.0), (0.94, 0.5)), "hem": (11.8, 0.9, 0.9)}
SWEAT = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 0.9), (0.8, 1.1), (0.86, 0.5), (0.94, 0.4)), "hem": (12.8, 0.7, 0.7)}
HOODIE = {**SWEAT, "extra": HOOD}
ZIPPED = {**SWEAT, "extra": NECK}
VEST = {"grow": 0.8, "sleeve": LONG, "cuff": ((0, 0.5), (0.7, 0.9), (0.94, 0.3)), "hem": (12.8, 0.8, 0.8)}
CARDIGAN = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.8), (0.8, 1.0), (0.94, 0.5)), "hem": (12, 0.9, 0.9)}
BLOUSON = {"grow": 1.2, "sleeve": LONG, "cuff": ((0, 1.1), (0.8, 1.3), (0.86, 0.5), (0.94, 0.4)), "hem": (13.2, 0.8, 0.8)}
TRUCKER = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 1.0), (0.94, 0.7)), "hem": (14.4, 0.8, 0.8)}
SHELL = {"grow": 1.1, "sleeve": LONG, "cuff": ((0, 1.0), (0.84, 1.2), (0.94, 0.5)), "hem": (12.4, 0.9, 0.9), "extra": HOOD}
PUFFER = {"grow": 1.7, "sleeve": LONG, "cuff": ((0, 1.5), (0.8, 1.5), (0.88, 0.7), (0.94, 0.5)), "hem": (13.6, 1.4, 1.4), "extra": NECK}
PARKA = {"grow": 1.5, "sleeve": LONG, "cuff": ((0, 1.4), (0.8, 1.4), (0.88, 0.7), (0.94, 0.5)), "hem": (5, 2.0, 2.2), "extra": NECK}
COAT = {"grow": 1.1, "sleeve": LONG, "cuff": ((0, 1.0), (0.94, 0.9)), "hem": (6.6, 1.7, 1.9)}
TRENCH = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 1.0), (0.94, 1.0)), "hem": (8.8, 1.7, 1.9)}
JACKET = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 1.0), (0.86, 0.8), (0.94, 0.5)), "hem": (11.4, 1.0, 1.0)}
RIDER = {"grow": 0.9, "sleeve": LONG, "cuff": ((0, 0.9), (0.94, 0.6)), "hem": (13.2, 0.7, 0.7)}
JERSEY = {"grow": 0.8, "sleeve": 0.48, "cuff": ((0, 0.7), (0.48, 1.2)), "hem": (12, 0.9, 0.9)}
SANTA = {"grow": 1.1, "sleeve": LONG, "cuff": ((0, 1.0), (0.76, 1.1), (0.8, 1.6), (0.94, 1.5)), "hem": (10.6, 1.5, 1.6), "extra": NECK}
BAG = (((-1.3, 5.1, 18.4), (3.8, 1.6, 2.4), "bag"),)
SCARF = tuple(((2.7, 5.0, z), (1.55, 1.1, 1.4), "scarf") for z in range(17, 27))
LABCOAT = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 0.9), (0.94, 0.8)), "hem": (8.8, 1.5, 1.6)}
APRON = {**SHIRT, "hem": (10.6, 0.9, 0.9)}
DOBOK = {"grow": 1.0, "sleeve": 0.8, "cuff": ((0, 0.9), (0.8, 1.5)), "hem": (12.4, 1.1, 1.1)}
TANK = {"grow": 0.8, "sleeve": -1, "hem": (11.8, 0.9, 0.9)}
HANBOK = {"grow": 1.0, "sleeve": LONG, "cuff": ((0, 1.0), (0.5, 1.6), (0.94, 0.8)), "hem": (12.2, 1.0, 1.0)}
RAIN = {"grow": 1.1, "sleeve": LONG, "cuff": ((0, 1.0), (0.94, 1.1)), "hem": (8.8, 1.7, 1.9), "extra": HOOD}
TURTLE = {**SLIM, "extra": NECK}

GARMENTS = (
    Garment("male_tee", tee(WHITE), **TEE),
    Garment("male_tee_black", tee(BLACK), **TEE),
    Garment("male_tee_gray", tee(GRAY), **TEE),
    Garment("male_graphic", tee(CHARCOAL, art=poster(CREAM, ORANGE)), **TEE),
    Garment("male_layered", tee(GRAY, inner=WHITE), **LAYER),
    Garment("male_layered_black", tee(BLACK, inner=GRAY), **LAYER),
    Garment("male_ringer", tee(WHITE, trim=NAVY, art=letters(NAVY)), **TEE),
    Garment("male_raglan", raglan(WHITE, NAVY), **{**SLIM, "sleeve": 0.68}),
    Garment("male_stripe", stripe(CREAM, NAVY), **SLIM),
    Garment("male_stripe_black", stripe(BLACK, WHITE), **SLIM),
    Garment("male_polo", polo(NAVY, WHITE), **POLO),
    Garment("male_polo_brown", polo(BROWN, hue(BROWN, -1)), **POLO),
    Garment("male_shirt", shirt(WHITE), **SHIRT),
    Garment("male_shirt_blue", shirt(LIGHT), **SHIRT),
    Garment("male_shirt_stripe", shirt(WHITE, BLUE), **SHIRT),
    Garment("male_check_red", check(WINE), **SHIRT),
    Garment("male_check_blue", check(BLUE), **SHIRT),
    Garment("male_sweat", sweat(GRAY), **SWEAT),
    Garment("male_sweat_navy", sweat(NAVY, letters(WHITE)), **SWEAT),
    Garment("male_sweat_cream", sweat(CREAM, letters(KHAKI)), **SWEAT),
    Garment("male_hoodie", hoodie(GRAY), **HOODIE),
    Garment("male_hoodie_black", hoodie(BLACK), **HOODIE),
    Garment("male_hoodie_cream", hoodie(CREAM, BROWN), **HOODIE),
    Garment("male_ziphood", ziphood(BLACK), **HOODIE),
    Garment("male_ziphood_gray", ziphood(GRAY, BLACK), **HOODIE),
    Garment("male_halfzip", halfzip(NAVY, WHITE), **ZIPPED),
    Garment("male_halfzip_cream", halfzip(CREAM, BROWN), **ZIPPED),
    Garment("male_knit", knit(CREAM), **SWEAT),
    Garment("male_knit_blue", knit(LIGHT), **SWEAT),
    Garment("male_knitvest", knitvest(NAVY), **VEST),
    Garment("male_cardigan", cardigan(GRAY), **CARDIGAN),
    Garment("male_cardigan_black", cardigan(BLACK), **CARDIGAN),
    Garment("male_varsity", varsity(NAVY), **{**BLOUSON, "extra": NECK}),
    Garment("male_varsity_black", varsity(BLACK, WHITE, WHITE), **{**BLOUSON, "extra": NECK}),
    Garment("male_bomber", bomber(KHAKI), **BLOUSON),
    Garment("male_bomber_black", bomber(BLACK, GRAY, GRAY), **BLOUSON),
    Garment("male_trucker", trucker(BLUE), **TRUCKER),
    Garment("male_trucker_black", trucker(CHARCOAL), **TRUCKER),
    Garment("male_windbreaker", windbreaker(BLACK, GRAY), **SHELL),
    Garment("male_windbreaker_blue", windbreaker(NAVY, LIGHT), **SHELL),
    Garment("male_fleece", fleece(CREAM, BROWN), **{**BLOUSON, "extra": NECK}),
    Garment("male_fleece_brown", fleece(CAMEL, BLACK), **{**BLOUSON, "extra": NECK}),
    Garment("male_padding", puffer(BLACK), **PUFFER),
    Garment("male_padding_cream", puffer(CREAM), **PUFFER),
    Garment("male_longpadding", puffer(BLACK), **PARKA),
    Garment("male_longpadding_white", puffer(WHITE, GRAY), **PARKA),
    Garment("male_coat", coat(BLACK, GRAY), **COAT),
    Garment("male_coat_camel", coat(CAMEL, BLACK), **COAT),
    Garment("male_trench", trench(CAMEL), **TRENCH),
    Garment("male_blazer", jacket(BLACK), **JACKET),
    Garment("male_rider", rider(), **RIDER),
    Garment("male_football", football(RED, WINE), **JERSEY),
    Garment("male_football_blue", football(LIGHT, WHITE, NAVY), **JERSEY),
    Garment("male_tracktop", tracktop(BLACK), **ZIPPED),
    Garment("male_tracktop_navy", tracktop(NAVY), **ZIPPED),
    Garment("male_suit", suit, grow=0.9, sleeve=LONG, cuff=((0, 1.0), (0.86, 0.7), (0.94, 0.3)), hem=(11.6, 0.9, 0.9)),
    Garment("male_office", office, sleeve=0.58, cuff=((0, 0.7), (0.44, 0.9), (0.58, 1.0)), hem=(13.4, 0.5, 0.5)),
    Garment("male_school", school, grow=0.9, sleeve=LONG, cuff=((0, 0.9), (0.86, 0.7), (0.94, 0.3)), hem=(11.8, 0.9, 0.9)),
    Garment("male_schoolvest", schoolvest, grow=0.8, sleeve=LONG, cuff=((0, 0.5), (0.7, 0.9), (0.94, 0.3)), hem=(12.8, 0.8, 0.8)),
    Garment("male_summer", summer, grow=0.7, sleeve=0.48, cuff=((0, 0.7), (0.48, 1.0)), hem=(12.8, 0.7, 0.7)),
    Garment("male_santa", santa(10.6, 15.2), **SANTA),
    Garment("male_racing", street.racing, **{**BLOUSON, "extra": NECK}),
    Garment("male_rugby", street.rugby, **SWEAT),
    Garment("male_chore", street.chore, **JACKET),
    Garment("male_jersey", street.jersey, **TEE),
    Garment("male_nordic", street.nordic, **SWEAT),
    Garment("male_sling", street.sling, **{**HOODIE, "extra": HOOD + BAG}),
    Garment("male_camp", street.camp, **POLO),
    Garment("male_gilet", street.gilet, **HOODIE),
    Garment("male_baseball", street.baseball, **LAYER),
    Garment("male_duffle", street.duffle, **{**TRENCH, "extra": NECK + SCARF}),
    Garment("male_labcoat", costume.labcoat(LIGHT, NAVY), **LABCOAT),
    Garment("male_scrubs", costume.scrubs(street.LEAF), **TEE),
    Garment("male_scrubs_blue", costume.scrubs(LIGHT), **TEE),
    Garment("male_chef", costume.chef(WHITE, STONE), **JACKET),
    Garment("male_chef_black", costume.chef(BLACK, WHITE), **JACKET),
    Garment("male_apron", costume.apron(WHITE, BROWN), **APRON),
    Garment("male_apron_green", costume.apron(CREAM, KHAKI), **APRON),
    Garment("male_pilot", costume.pilot(NAVY), **JACKET),
    Garment("male_pilot_white", costume.pilot(WHITE, LIGHT), **JACKET),
    Garment("male_dobok", costume.dobok(WHITE, BLACK, BLACK), **DOBOK),
    Garment("male_dobok_blue", costume.dobok(BLUE, BLACK), **DOBOK),
    Garment("male_tank", costume.tank(ORANGE, NAVY), **TANK),
    Garment("male_tank_purple", costume.tank(street.VIOLET, street.BUTTER), **TANK),
    Garment("male_rashguard", costume.rashguard(NAVY, street.COBALT), **SLIM),
    Garment("male_rashguard_black", costume.rashguard(BLACK, ORANGE), **SLIM),
    Garment("male_hanbok", costume.hanbok(LIGHT, NAVY, WINE), **HANBOK),
    Garment("male_hanbok_wine", costume.hanbok(CREAM, WINE, GOLD), **HANBOK),
    Garment("male_tuxedo", costume.tuxedo(BLACK, hue(BLACK, 2)), **JACKET),
    Garment("male_tuxedo_white", costume.tuxedo(CREAM, hue(CREAM, 1)), **JACKET),
    Garment("male_rudolph", costume.rudolph(street.LEAF, WINE), **SWEAT),
    Garment("male_rudolph_red", costume.rudolph(WINE, WHITE), **SWEAT),
    Garment("male_raincoat", costume.raincoat(street.BUTTER), **RAIN),
    Garment("male_raincoat_blue", costume.raincoat(street.COBALT), **RAIN),
    Garment("male_turtleneck", costume.turtleneck(BLACK), **TURTLE),
    Garment("male_turtleneck_cream", costume.turtleneck(CREAM), **TURTLE),
    Garment("male_turtleneck_wine", costume.turtleneck(WINE), **TURTLE),
    Garment("male_bowling", costume.bowling(CREAM, WINE), **POLO),
    Garment("male_bowling_black", costume.bowling(BLACK, street.BUTTER), **POLO),
    Garment("male_tiedye", costume.tiedye(PINK, street.BUTTER, LIGHT), **TEE),
    Garment("male_tiedye_blue", costume.tiedye(street.COBALT, WHITE, street.VIOLET), **TEE),
    Garment("male_tee_navy", tee(NAVY), **TEE),
    Garment("male_tee_green", tee(street.LEAF), **TEE),
    Garment("male_raglan_red", raglan(WHITE, RED), **{**SLIM, "sleeve": 0.68}),
    Garment("male_polo_green", polo(street.LEAF, WHITE), **POLO),
    Garment("male_shirt_pink", shirt(PINK), **SHIRT),
    Garment("male_stripe_red", stripe(WHITE, RED), **SLIM),
    Garment("male_check_green", check(KHAKI), **SHIRT),
    Garment("male_sweat_green", sweat(street.LEAF, letters(CREAM)), **SWEAT),
    Garment("male_hoodie_navy", hoodie(NAVY), **HOODIE),
    Garment("male_hoodie_wine", hoodie(WINE), **HOODIE),
    Garment("male_knit_wine", knit(WINE), **SWEAT),
    Garment("male_cardigan_navy", cardigan(NAVY), **CARDIGAN),
    Garment("male_varsity_wine", varsity(WINE, CREAM, GOLD), **{**BLOUSON, "extra": NECK}),
    Garment("male_padding_red", puffer(RED), **PUFFER),
    Garment("male_coat_navy", coat(NAVY, GRAY), **COAT),
    Garment("male_tee_star", tee(WHITE, trim=NAVY, art=remix.emblem(NAVY, remix.STAR)), **TEE),
    Garment("male_tee_stripe", remix.printed(tee(WHITE, trim=NAVY), remix.bars(WHITE, NAVY, 2.4), WHITE), **TEE),
    Garment("male_tee_retro", tee(CREAM, trim=BROWN, art=remix.ribbons((BROWN, ORANGE, GOLD), 18.6)), **TEE),
    Garment("male_shirt_gingham", remix.printed(shirt(WHITE), remix.gingham(WHITE, LIGHT, BLUE), WHITE), **SHIRT),
    Garment("male_shirt_dots", remix.printed(shirt(NAVY), remix.polka(NAVY, WHITE), NAVY), **SHIRT),
    Garment("male_polo_stripe", remix.printed(polo(WHITE, NAVY), remix.bars(WHITE, street.LEAF, 3.2, 1.2), WHITE), **POLO),
    Garment("male_hoodie_camo", remix.printed(hoodie(KHAKI), remix.camo(KHAKI, ("tan", 0), ("bark", 0)), KHAKI), **HOODIE),
    Garment("male_hoodie_dip", remix.printed(hoodie(BLACK), remix.dip(GRAY, BLACK, 18.6), BLACK), **HOODIE),
    Garment("male_sweat_checker", remix.printed(sweat(BLACK), remix.checker(BLACK, WHITE), BLACK), **SWEAT),
    Garment("male_knit_stripe", remix.printed(knit(CREAM), remix.bars(CREAM, NAVY, 3.6, 1.4), CREAM), **SWEAT),
    Garment("male_knitvest_argyle", remix.printed(knitvest(NAVY), remix.argyle(NAVY, WINE, CREAM), NAVY), **VEST),
    Garment("male_cardigan_check", remix.printed(cardigan(CAMEL), remix.gingham(CAMEL, hue(CAMEL, -1), BROWN, 5), CAMEL), **CARDIGAN),
    Garment("male_padding_camo", remix.printed(puffer(KHAKI), remix.camo(KHAKI, ("tan", 0), ("bark", 0)), KHAKI), **PUFFER),
    Garment("male_coat_check", remix.printed(coat(GRAY, BLACK), remix.gingham(GRAY, STONE, CHARCOAL, 5), GRAY), **COAT),
    Garment("male_blazer_check", remix.printed(jacket(CAMEL), remix.checker(CAMEL, BROWN, 2), CAMEL), **JACKET),
)
