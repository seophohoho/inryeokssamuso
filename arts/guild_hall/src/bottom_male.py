import costume
import street
from modern import (BEIGE, BLACK, BLUE, BROWN, CAMEL, CHARCOAL, CREAM, GOLD, GRAY, KHAKI, LIGHT, NAVY, ORANGE, RED, STONE, WHITE, WINE,
                    camo, cargo, chino, corduroy, denim, hue, jogger, parachute, santapants, shorts, slacks, track)
from wear import Bottom

STRAIGHT = {"cuff": ((0, 0.4), (1, 0.8))}
ROLLED = {"cuff": ((0, 0.4), (0.78, 0.6), (0.84, 1.0), (1, 1.0))}
WIDE = {"cuff": ((0, 0.6), (0.5, 1.2), (0.94, 1.6))}
CARGO = {"cuff": ((0, 0.6), (0.5, 1.2), (0.94, 1.4))}
JOGGER = {"cuff": ((0, 0.6), (0.6, 1.1), (0.78, 1.1), (0.87, 0.4), (0.94, 0.4))}
TRACK = {"cuff": ((0, 0.5), (0.6, 1.0), (0.94, 1.2))}
BALLOON = {"cuff": ((0, 0.7), (0.5, 1.5), (0.82, 1.4), (0.9, 0.5), (0.94, 0.5))}
SHORTS = {"leg": 0.56, "cuff": ((0, 0.6), (0.56, 1.4))}
BERMUDA = {"leg": 0.68, "cuff": ((0, 0.6), (0.68, 1.5))}
SANTA = {"cuff": ((0, 0.6), (0.72, 1.0), (0.76, 1.6), (0.94, 1.6))}
APRON = {**STRAIGHT, "skirt": ((8.6, 6.0, 5.0), (13, 5.9, 4.9), (18.2, 5.5, 4.6))}
RUNNER = {"cuff": ((0, 0.6), (0.4, 1.3), (0.45, 0.3), (0.94, 0.25))}

GARMENTS = (
    Bottom("male_jeans", denim(BLUE), **STRAIGHT),
    Bottom("male_jeans_light", denim(LIGHT), **STRAIGHT),
    Bottom("male_jeans_dark", denim(NAVY, BLUE), **ROLLED),
    Bottom("male_jeans_black", denim(CHARCOAL), **STRAIGHT),
    Bottom("male_wide", denim(BLUE), **WIDE),
    Bottom("male_wide_light", denim(LIGHT), **WIDE),
    Bottom("male_wide_black", denim(BLACK), **WIDE),
    Bottom("male_ripped", denim(LIGHT, ripped=True), **STRAIGHT),
    Bottom("male_slacks", slacks(BLACK), **STRAIGHT),
    Bottom("male_slacks_gray", slacks(STONE), **STRAIGHT),
    Bottom("male_wideslacks", slacks(BLACK), **WIDE),
    Bottom("male_wideslacks_gray", slacks(GRAY), **WIDE),
    Bottom("male_wideslacks_beige", slacks(BEIGE), **WIDE),
    Bottom("male_chino", chino(BEIGE), **STRAIGHT),
    Bottom("male_chino_cream", chino(CREAM), **STRAIGHT),
    Bottom("male_cargo", cargo(KHAKI), **CARGO),
    Bottom("male_cargo_black", cargo(CHARCOAL), **CARGO),
    Bottom("male_cargo_beige", cargo(BEIGE), **CARGO),
    Bottom("male_jogger", jogger(GRAY), **JOGGER),
    Bottom("male_jogger_black", jogger(BLACK), **JOGGER),
    Bottom("male_jogger_navy", jogger(NAVY), **JOGGER),
    Bottom("male_sweatpants", jogger(GRAY), **WIDE),
    Bottom("male_sweatpants_cream", jogger(CREAM, BROWN, BROWN), **WIDE),
    Bottom("male_track", track(BLACK), **TRACK),
    Bottom("male_track_navy", track(hue(NAVY, 1)), **TRACK),
    Bottom("male_parachute", parachute(GRAY), **BALLOON),
    Bottom("male_parachute_black", parachute(BLACK), **BALLOON),
    Bottom("male_corduroy", corduroy(BROWN), **STRAIGHT),
    Bottom("male_camo", camo(), **CARGO),
    Bottom("male_jorts", denim(BLUE, WHITE, last=0.62), **BERMUDA),
    Bottom("male_jorts_light", denim(LIGHT, WHITE, last=0.62), **BERMUDA),
    Bottom("male_shorts", shorts(BLACK, last=0.48), **SHORTS),
    Bottom("male_shorts_gray", shorts(GRAY, last=0.48), **SHORTS),
    Bottom("male_shorts_beige", shorts(BEIGE, last=0.48), **SHORTS),
    Bottom("male_bermuda", slacks(CHARCOAL), **BERMUDA),
    Bottom("male_hoops", shorts(NAVY, WHITE, 0.6), **BERMUDA),
    Bottom("male_school", slacks(GRAY), **STRAIGHT),
    Bottom("male_school_navy", slacks(NAVY), **STRAIGHT),
    Bottom("male_santa", santapants, **SANTA),
    Bottom("male_moto", street.moto, **TRACK),
    Bottom("male_cuffdenim", street.turnup(BLUE, LIGHT, 0.75), **WIDE),
    Bottom("male_carpenter", street.carpenter, **CARGO),
    Bottom("male_courtside", street.courtside, **BERMUDA),
    Bottom("male_barrel", street.barrel, **BALLOON),
    Bottom("male_buckle", street.buckle, **JOGGER),
    Bottom("male_linen", street.turnup(street.OAT, CREAM, 0.5), **SHORTS),
    Bottom("male_summit", street.summit, **CARGO),
    Bottom("male_skater", street.turnup(CHARCOAL, GRAY, 0.55), **BERMUDA),
    Bottom("male_windowpane", street.windowpane, **STRAIGHT),
    Bottom("male_scrubs", costume.scrubpants(street.LEAF), **TRACK),
    Bottom("male_scrubs_blue", costume.scrubpants(LIGHT), **TRACK),
    Bottom("male_chef", costume.chefpants(BLACK, WHITE), **STRAIGHT),
    Bottom("male_chef_gray", costume.chefpants(STONE, WHITE), **STRAIGHT),
    Bottom("male_apron", costume.apronpants(BLACK, BROWN), **APRON),
    Bottom("male_apron_green", costume.apronpants(BEIGE, KHAKI), **APRON),
    Bottom("male_pilot", costume.uniform(NAVY, hue(GOLD, 1)), **STRAIGHT),
    Bottom("male_pilot_white", costume.uniform(WHITE, NAVY), **STRAIGHT),
    Bottom("male_dobok", costume.dobokpants(WHITE), **WIDE),
    Bottom("male_dobok_blue", costume.dobokpants(BLUE), **WIDE),
    Bottom("male_mesh", costume.mesh(ORANGE, NAVY), **BERMUDA),
    Bottom("male_mesh_purple", costume.mesh(street.VIOLET, street.BUTTER), **BERMUDA),
    Bottom("male_runner", costume.runner(street.COBALT), **RUNNER),
    Bottom("male_runner_orange", costume.runner(ORANGE), **RUNNER),
    Bottom("male_hanbok", costume.hanbokpants(WHITE, NAVY), **BALLOON),
    Bottom("male_hanbok_cream", costume.hanbokpants(CREAM, WINE), **BALLOON),
    Bottom("male_pajama", costume.pajama(WINE, NAVY), **TRACK),
    Bottom("male_pajama_green", costume.pajama(street.LEAF, NAVY), **TRACK),
    Bottom("male_snow", costume.snow(ORANGE), **CARGO),
    Bottom("male_snow_blue", costume.snow(street.COBALT), **CARGO),
    Bottom("male_board", costume.board(street.COBALT, WHITE), **BERMUDA),
    Bottom("male_board_red", costume.board(RED, WHITE), **BERMUDA),
    Bottom("male_pinstripe", costume.pinstripe(CHARCOAL, GRAY), **STRAIGHT),
    Bottom("male_pinstripe_navy", costume.pinstripe(NAVY, LIGHT), **STRAIGHT),
    Bottom("male_twotone", costume.twotone(BLUE, LIGHT), **WIDE),
    Bottom("male_twotone_black", costume.twotone(BLACK, GRAY), **WIDE),
    Bottom("male_patchwork", costume.patchwork(BLUE, LIGHT, NAVY), **STRAIGHT),
    Bottom("male_patchwork_brown", costume.patchwork(BROWN, CAMEL, CREAM), **STRAIGHT),
    Bottom("male_flame", costume.flame(BLACK), **WIDE),
    Bottom("male_flame_blue", costume.flame(NAVY, street.COBALT, WHITE), **WIDE),
)
