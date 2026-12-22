import * as Phaser from "phaser";
import points from "@shared/config/points.json";
import type { GuideKey } from "@shared/types/contracts";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { group, icon, paper, text, type Flow, type Node } from "../ui/flow";
import { Keycap } from "../ui/keycap";
import { openPopup } from "../ui/popup";
import { SHADE, SIZE, SOFT } from "../ui/theme";
import { FACILITIES } from "../world/names";
import type { World } from "../world/world";

const WIDE = 840;
const PAD = 42;
const PICTURE = 192;
const SPACE = 30;
const BETWEEN = 27;
const CAP = 45;
const CAP_GAP = 6;
const AGAIN = "설정의 디스플레이 탭에서 다시 볼 수 있습니다.";

interface Row {
  picture: Node;
  title: string;
  words: string;
}

interface Guide {
  title: string;
  heading: string;
  rooms: string[] | null;
  lead?: (world: World) => string;
  rows: (scene: Phaser.Scene, world: World) => Row[];
}

const cap = (scene: Phaser.Scene, words: string) => new Keycap(scene, words, { tall: CAP, pad: 12, most: PICTURE });
const thing = (scene: Phaser.Scene, frame: string, scale = 1) => new Phaser.GameObjects.Image(scene, 0, 0, "hall", frame).setOrigin(0).setScale(scale);

function arrows(scene: Phaser.Scene, { keys }: World) {
  const up = cap(scene, keys.name("up"));
  const under = (["left", "down", "right"] as const).map((action) => cap(scene, keys.name(action)));
  const wide = under.reduce((sum, { width }) => sum + width + CAP_GAP, -CAP_GAP);
  let x = 0;
  for (const each of under) {
    each.setPosition(x, CAP + CAP_GAP);
    x += each.width + CAP_GAP;
  }
  const down = under[1];
  up.setPosition(Math.round(down.x + (down.width - up.width) / 2), 0);
  const box = new Phaser.GameObjects.Container(scene, 0, 0, [up, ...under]).setSize(wide, CAP * 2 + CAP_GAP);
  return wide > PICTURE ? box.setScale(PICTURE / wide) : box;
}

export const GUIDES: Record<GuideKey, Guide> = {
  MOVE: {
    title: "움직이기",
    heading: "움직이는 방법",
    rooms: null,
    rows: (scene, world) => [
      { picture: arrows(scene, world), title: "걷기", words: "누르고 있는 동안 걷습니다. 두 키를 함께 누르면 대각선으로 갑니다." },
      { picture: cap(scene, world.keys.name("run")), title: "뛰기", words: "한 번 누르면 뛰고, 다시 누르면 걷습니다." },
      { picture: icon(scene, "menu_settings", 2), title: "키 바꾸기", words: `설정(${world.keys.name("settings")} 키)의 키 입력 탭에서 바꿀 수 있습니다.` },
    ],
  },
  BOARD: {
    title: "게시판",
    heading: "로비의 게시판",
    rooms: ["guild_hall_example"],
    lead: ({ keys }) => `게시판 가까이에서 ${keys.name("use")} 키를 누르거나, 게시판을 클릭하면 열립니다.`,
    rows: (scene) => [
      { picture: thing(scene, "display_red_r"), title: FACILITIES.recruitment_board, words: "팀원을 구하는 글을 보고, 내 모집글을 올립니다." },
      { picture: thing(scene, "wall_grand_board_r"), title: FACILITIES.contest_board, words: "공모전과 해커톤을 찾고, 그 공모전으로 모집글을 씁니다." },
      { picture: thing(scene, "display_blue_r"), title: FACILITIES.student_board, words: "직무, 기술, 소속으로 교육생을 찾고 연락합니다." },
    ],
  },
  STUDY: {
    title: "공부 모드",
    heading: "공부 모드",
    rooms: ["reading_room", "cafe"],
    rows: (scene, { keys }) => [
      { picture: thing(scene, "reading_chair_r", 2), title: "시작하기", words: `의자 가까이에서 ${keys.name("use")} 키를 누르면 앉아서 공부를 시작합니다.` },
      { picture: icon(scene, "coin"), title: "포인트 받기", words: `1분마다 ${points.study_points_per_minute}포인트를 얻습니다. 한 번에 ${points.study_max_minutes}분까지 인정합니다.` },
      { picture: cap(scene, keys.name("use")), title: "끝내기", words: "다시 누르거나 움직이면 일어납니다. 포인트는 이때 들어옵니다." },
    ],
  },
};

export const GUIDE_KEYS = Object.keys(GUIDES) as GuideKey[];

export const guideIn = (room: string, left: ReadonlySet<GuideKey>) =>
  GUIDE_KEYS.find((key) => left.has(key) && (GUIDES[key].rooms?.includes(room) ?? true)) ?? null;

function lay(flow: Flow, { picture, title, words }: Row) {
  const side = group(flow.scene, flow.width - PICTURE - SPACE, (inner) => {
    inner.text(title, { bold: true });
    inner.text(words, { color: SOFT }, 6);
  });
  const top = flow.y + BETWEEN;
  const tall = Math.max(picture.displayHeight, side.displayHeight);
  const middle = ({ displayHeight }: Node) => top + Math.round((tall - displayHeight) / 2);
  picture.setPosition(flow.x + Math.round((PICTURE - picture.displayWidth) / 2), middle(picture));
  side.setPosition(flow.x + PICTURE + SPACE, middle(side));
  flow.box.add([picture, side]);
  flow.y = top + tall;
}

export function openGuide(scene: Phaser.Scene, world: World, key: GuideKey) {
  const { heading, lead, rows } = GUIDES[key];
  openPopup(
    scene,
    (popup) => {
      const shade = new Phaser.GameObjects.Rectangle(popup, 0, 0, WIDTH, HEIGHT, SHADE, 0.5).setOrigin(0).setInteractive({ cursor: "default" });
      const { box, skin } = paper(popup, "panel", WIDE, PAD, (flow) => {
        flow.text(heading, { size: SIZE.title, bold: true });
        if (lead) flow.text(lead(world), {}, 12);
        for (const row of rows(popup, world)) lay(flow, row);
        flow.middle(new Button(popup, "확인", () => popup.close(), { look: "main", width: 192, height: 60 }), 36);
        flow.middle(text(popup, AGAIN, { size: SIZE.small, color: SOFT }), 15);
      });
      skin.setInteractive({ cursor: "default" });
      popup.frame.add([shade, box.setPosition(Math.round((WIDTH - box.width) / 2), Math.round((HEIGHT - box.height) / 2))]);
    },
    (forced) => {
      if (!forced) void world.finishGuide(key);
    },
  );
}
