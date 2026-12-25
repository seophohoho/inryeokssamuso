import costume
import remix
import street
from modern import (BEIGE, BLACK, BLUE, BROWN, CAMEL, CHARCOAL, CREAM, GRAY, KHAKI, LIGHT, NAVY, ORANGE, PINK, RED, STONE, WHITE, WINE,
                    cargo, cargoskirt, denim, fold, hue, jogger, leggings, office, parachute, plaid, pleats, santaskirt, satin, shorts, skirt, slacks, track)
from wear import Bottom


def school(s):
    if s.z > 16.9:
        return "navy", 0
    lines = fold(s, 3.6, 0.5) + (s.band(8, 9) or s.band(11, 12))
    return ("navy", 2 - lines) if lines else ("ash", 0)

STRAIGHT = {"cuff": ((0, 0.4), (0.94, 0.9))}
SKINNY = {"leg": 0.88, "grow": 0.3, "cuff": ((0, 0.3), (1, 0.3))}
WIDE = {"cuff": ((0, 0.5), (0.4, 0.9), (0.94, 1.7))}
FLARE = {"cuff": ((0, 0.3), (0.5, 0.3), (0.94, 1.8))}
CARGO = {"cuff": ((0, 0.6), (0.5, 1.2), (0.94, 1.5))}
JOGGER = {"cuff": ((0, 0.6), (0.6, 1.1), (0.78, 1.1), (0.86, 0.4), (0.94, 0.4))}
TRACK = {"cuff": ((0, 0.4), (0.5, 0.8), (0.94, 1.4))}
BALLOON = {"cuff": ((0, 0.7), (0.5, 1.5), (0.8, 1.4), (0.88, 0.5), (0.94, 0.5))}
LEGGINGS = {"leg": 0.92, "grow": 0.25, "cuff": ((0, 0.2), (1, 0.15))}
SHORTS = {"leg": 0.55, "cuff": ((0, 0.4), (0.55, 1.0))}
BERMUDA = {"leg": 0.68, "cuff": ((0, 0.5), (0.68, 1.3))}
TOP = ((13, 6.5, 5.3), (16, 5.6, 4.5), (18.2, 5.0, 4.2))
PLEATS = {"leg": -1, "skirt": ((7.6, 7.6, 6.4),) + TOP}
MIDI = {"leg": -1, "skirt": ((4.4, 8.0, 6.8), (9, 7.2, 6.0)) + TOP}
DENIM = {"leg": -1, "skirt": ((7.8, 6.9, 5.7), (13, 6.3, 5.1)) + TOP[1:]}
MAXI = {"leg": -1, "skirt": ((4, 7.4, 6.2), (9, 6.8, 5.6), (13, 6.3, 5.1)) + TOP[1:]}
SATIN = {"leg": -1, "skirt": ((4.2, 7.7, 6.6), (9, 6.6, 5.5), (13, 6.0, 4.9)) + TOP[1:]}
PENCIL = {"leg": -1, "skirt": ((6.8, 5.7, 4.6), (12, 6.0, 4.9)) + TOP[1:]}
SCHOOL = {"leg": -1, "skirt": ((6.6, 7.6, 6.4),) + TOP}
SANTA = {"leg": -1, "skirt": ((7, 7.9, 6.7), (8.9, 7.7, 6.5)) + TOP}
TIERS = {"leg": -1, "skirt": ((5, 8.6, 7.2), (8.8, 7.8, 6.6), (12.6, 7.1, 5.9)) + TOP}
APRON = {**STRAIGHT, "skirt": ((8.6, 6.4, 5.2), (13, 6.4, 5.2), (16, 5.6, 4.5), (18.2, 5.0, 4.2))}
RUNNER = {"cuff": ((0, 0.5), (0.4, 1.1), (0.45, 0.25), (0.94, 0.2))}
CHIMA = {"leg": -1, "waist": 20.2, "skirt": ((3.6, 8.2, 7.0), (9, 7.6, 6.4), (13, 6.9, 5.7), (16, 6.0, 5.0), (18.2, 5.2, 4.6), (20.2, 4.8, 4.4))}
TUTU = {"leg": -1, "skirt": ((9.4, 9.0, 7.8), (11.5, 8.8, 7.6), (14.5, 7.4, 6.2), (16.6, 5.8, 4.8), (18.2, 5.0, 4.2))}

GARMENTS = (
    Bottom("female_jeans", denim(BLUE), **STRAIGHT),
    Bottom("female_jeans_light", denim(LIGHT), **STRAIGHT),
    Bottom("female_jeans_black", denim(CHARCOAL), **STRAIGHT),
    Bottom("female_skinny", denim(NAVY), **SKINNY),
    Bottom("female_wide", denim(BLUE), **WIDE),
    Bottom("female_wide_light", denim(LIGHT), **WIDE),
    Bottom("female_wide_black", denim(BLACK), **WIDE),
    Bottom("female_ripped", denim(LIGHT, ripped=True), **STRAIGHT),
    Bottom("female_bootcut", denim(NAVY), **FLARE),
    Bottom("female_bootcut_black", slacks(BLACK), **FLARE),
    Bottom("female_slacks", slacks(BLACK), **STRAIGHT),
    Bottom("female_wideslacks", slacks(GRAY), **WIDE),
    Bottom("female_wideslacks_beige", slacks(BEIGE), **WIDE),
    Bottom("female_wideslacks_cream", slacks(CREAM), **WIDE),
    Bottom("female_cargo", cargo(KHAKI), **CARGO),
    Bottom("female_cargo_gray", cargo(GRAY), **CARGO),
    Bottom("female_cargo_black", cargo(CHARCOAL), **CARGO),
    Bottom("female_jogger", jogger(GRAY), **JOGGER),
    Bottom("female_jogger_pink", jogger(PINK), **JOGGER),
    Bottom("female_sweatpants", jogger(GRAY), **WIDE),
    Bottom("female_sweatpants_black", jogger(BLACK), **WIDE),
    Bottom("female_track", track(BLACK), **TRACK),
    Bottom("female_track_pink", track(PINK), **TRACK),
    Bottom("female_parachute", parachute(CREAM), **BALLOON),
    Bottom("female_parachute_gray", parachute(GRAY), **BALLOON),
    Bottom("female_leggings", leggings(BLACK), **LEGGINGS),
    Bottom("female_leggings_gray", leggings(STONE), **LEGGINGS),
    Bottom("female_shorts", denim(LIGHT, WHITE, last=0.47), **SHORTS),
    Bottom("female_shorts_dark", denim(NAVY, BLUE, last=0.47), **SHORTS),
    Bottom("female_shorts_black", slacks(BLACK), **SHORTS),
    Bottom("female_trackshorts", shorts(PINK, WHITE, 0.6), **SHORTS),
    Bottom("female_bermuda", slacks(BEIGE), **BERMUDA),
    Bottom("female_jorts", denim(BLUE, WHITE, last=0.62), **BERMUDA),
    Bottom("female_tennis", pleats(WHITE), **PLEATS),
    Bottom("female_tennis_black", pleats(BLACK), **PLEATS),
    Bottom("female_tennis_gray", pleats(GRAY), **PLEATS),
    Bottom("female_tennis_navy", pleats(NAVY, WHITE), **PLEATS),
    Bottom("female_check", plaid(WINE, CREAM), **PLEATS),
    Bottom("female_check_gray", plaid(GRAY, BLACK, -1), **PLEATS),
    Bottom("female_pleats", pleats(CREAM), **MIDI),
    Bottom("female_pleats_black", pleats(BLACK), **MIDI),
    Bottom("female_denim", skirt(BLUE, 7.8), **DENIM),
    Bottom("female_denim_black", skirt(CHARCOAL, 7.8), **DENIM),
    Bottom("female_longdenim", skirt(BLUE, 4, True), **MAXI),
    Bottom("female_longdenim_light", skirt(LIGHT, 4, True), **MAXI),
    Bottom("female_cargoskirt", cargoskirt(KHAKI), **DENIM),
    Bottom("female_satin", satin(CREAM), **SATIN),
    Bottom("female_satin_black", satin(BLACK), **SATIN),
    Bottom("female_pencil", office(BLACK), **PENCIL),
    Bottom("female_school", school, **SCHOOL),
    Bottom("female_santa", santaskirt(7), **SANTA),
    Bottom("female_tiers", street.tiers, **TIERS),
    Bottom("female_split", street.split, **FLARE),
    Bottom("female_buttons", street.buttons, **DENIM),
    Bottom("female_patch", street.patch, **SHORTS),
    Bottom("female_tartan", street.tartan, **PLEATS),
    Bottom("female_tailored", street.turnup(street.OAT, CAMEL, 0.55), **BERMUDA),
    Bottom("female_twinkle", street.twinkle, **FLARE),
    Bottom("female_trail", street.trail, leg=-1, skirt=((6, 7.2, 6.3),) + TOP),
    Bottom("female_dungarees", street.turnup(NAVY, LIGHT, 0.75), **WIDE),
    Bottom("female_wildflower", street.wildflower, **MIDI),
    Bottom("female_scrubs", costume.scrubpants(PINK), **TRACK),
    Bottom("female_scrubs_blue", costume.scrubpants(LIGHT), **TRACK),
    Bottom("female_chef", costume.chefpants(BLACK, WHITE), **STRAIGHT),
    Bottom("female_chef_gray", costume.chefpants(STONE, WHITE), **STRAIGHT),
    Bottom("female_apron", costume.apronpants(BLACK, BROWN), **APRON),
    Bottom("female_apron_green", costume.apronpants(BEIGE, KHAKI), **APRON),
    Bottom("female_attendant", costume.uniformskirt(NAVY, ORANGE), **PENCIL),
    Bottom("female_attendant_blue", costume.uniformskirt(LIGHT, NAVY), **PENCIL),
    Bottom("female_dobok", costume.dobokpants(WHITE), **WIDE),
    Bottom("female_dobok_blue", costume.dobokpants(BLUE), **WIDE),
    Bottom("female_cheer", costume.cheerskirt(ORANGE, NAVY), **PLEATS),
    Bottom("female_cheer_blue", costume.cheerskirt(street.COBALT, street.BUTTER), **PLEATS),
    Bottom("female_runner", costume.runner(PINK), **RUNNER),
    Bottom("female_runner_purple", costume.runner(street.VIOLET), **RUNNER),
    Bottom("female_hanbok", costume.chima(WINE), **CHIMA),
    Bottom("female_hanbok_navy", costume.chima(NAVY), **CHIMA),
    Bottom("female_tulle", costume.tulle(PINK), **TUTU),
    Bottom("female_tulle_black", costume.tulle(BLACK), **TUTU),
    Bottom("female_pajama", costume.pajama(WINE, NAVY), **TRACK),
    Bottom("female_pajama_green", costume.pajama(street.LEAF, NAVY), **TRACK),
    Bottom("female_board", costume.board(PINK, WHITE), **SHORTS),
    Bottom("female_board_blue", costume.board(street.COBALT, WHITE), **SHORTS),
    Bottom("female_pinstripe", costume.pinstripe(CHARCOAL, GRAY), **WIDE),
    Bottom("female_pinstripe_navy", costume.pinstripe(NAVY, LIGHT), **WIDE),
    Bottom("female_dots", costume.dots(NAVY, WHITE), **MIDI),
    Bottom("female_dots_wine", costume.dots(WINE, WHITE), **MIDI),
    Bottom("female_stripes", costume.stripeskirt(WHITE, NAVY), **MAXI),
    Bottom("female_stripes_wine", costume.stripeskirt(CREAM, WINE), **MAXI),
    Bottom("female_twotone", costume.twotone(BLUE, LIGHT), **WIDE),
    Bottom("female_twotone_pink", costume.twotone(PINK, WHITE), **WIDE),
    Bottom("female_skinny_black", denim(CHARCOAL), **SKINNY),
    Bottom("female_bootcut_light", denim(LIGHT), **FLARE),
    Bottom("female_slacks_navy", slacks(NAVY), **STRAIGHT),
    Bottom("female_cargo_pink", cargo(PINK), **CARGO),
    Bottom("female_jogger_violet", jogger(street.VIOLET), **JOGGER),
    Bottom("female_leggings_navy", leggings(NAVY), **LEGGINGS),
    Bottom("female_tennis_pink", pleats(PINK), **PLEATS),
    Bottom("female_pleats_navy", pleats(NAVY), **MIDI),
    Bottom("female_pleats_wine", pleats(WINE), **MIDI),
    Bottom("female_denim_light", skirt(LIGHT, 7.8), **DENIM),
    Bottom("female_longdenim_black", skirt(CHARCOAL, 4, True), **MAXI),
    Bottom("female_satin_wine", satin(WINE), **SATIN),
    Bottom("female_cargoskirt_black", cargoskirt(CHARCOAL), **DENIM),
    Bottom("female_pencil_navy", office(NAVY), **PENCIL),
    Bottom("female_check_navy", plaid(NAVY, WHITE), **PLEATS),
    Bottom("female_jeans_bleach", remix.printed(denim(BLUE), remix.dip(BLUE, LIGHT, 0), BLUE, hue(BLUE, 1)), **STRAIGHT),
    Bottom("female_wide_stripe", remix.printed(denim(LIGHT), remix.pins(LIGHT, WHITE), LIGHT, hue(LIGHT, 1)), **WIDE),
    Bottom("female_slacks_gingham", remix.printed(slacks(CREAM), remix.gingham(CREAM, CAMEL, BROWN), CREAM), **STRAIGHT),
    Bottom("female_wideslacks_houndstooth", remix.printed(slacks(BLACK), remix.checker(BLACK, WHITE, 2), BLACK), **WIDE),
    Bottom("female_cargo_camo", remix.printed(cargo(PINK), remix.camo(PINK, WHITE, GRAY), PINK), **CARGO),
    Bottom("female_jogger_dip", remix.printed(jogger(street.VIOLET), remix.dip(PINK, street.VIOLET, 0), street.VIOLET), **JOGGER),
    Bottom("female_leggings_camo", remix.printed(leggings(BLACK), remix.camo(BLACK, GRAY, STONE), BLACK), **LEGGINGS),
    Bottom("female_shorts_gingham", remix.printed(slacks(WHITE), remix.gingham(WHITE, PINK, RED), WHITE), **SHORTS),
    Bottom("female_shorts_dots", remix.printed(slacks(NAVY), remix.polka(NAVY, WHITE), NAVY), **SHORTS),
    Bottom("female_tennis_argyle", remix.printed(pleats(CREAM), remix.argyle(CREAM, PINK, NAVY), CREAM, hue(CREAM, 1)), **PLEATS),
    Bottom("female_tennis_checker", remix.printed(pleats(WHITE), remix.checker(WHITE, BLACK), WHITE, hue(WHITE, 1)), **PLEATS),
    Bottom("female_pleats_gingham", remix.printed(pleats(WHITE), remix.gingham(WHITE, LIGHT, BLUE), WHITE, hue(WHITE, 1)), **MIDI),
    Bottom("female_satin_leopard", remix.printed(satin(CAMEL), remix.leopard(CAMEL, BLACK, BROWN), CAMEL, hue(CAMEL, 1)), **SATIN),
    Bottom("female_pencil_houndstooth", remix.printed(office(BLACK), remix.checker(BLACK, WHITE, 2), hue(BLACK, 1)), **PENCIL),
    Bottom("female_denim_paint", remix.printed(skirt(LIGHT, 7.8), remix.speckle(LIGHT, WHITE, PINK), LIGHT), **DENIM),
)
