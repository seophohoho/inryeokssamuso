import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { paper, text } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { SHADE, SIZE, SOFT, WINE } from "../ui/theme";
import type { World } from "../world/world";

const ASK = { w: 600, button: 192, tall: 60 };
const NAME_MAX = 30;

export function openRename(scene: Phaser.Scene, world: World, done: (words: string) => void) {
  const { me } = world;
  openPopup(scene, (popup) => {
    const shade = new Phaser.GameObjects.Rectangle(popup, 0, 0, WIDTH, HEIGHT, SHADE, 0.5).setOrigin(0);
    const calm = `바꿀 기회가 ${me.nickname_changes_left}번 남았습니다.`;
    let isSaving = false;
    const { box, skin } = paper(popup, "panel", ASK.w, 42, (flow) => {
      flow.text("닉네임 변경", { align: "center", bold: true });
      const field = new Field(popup, { width: flow.width, hint: "새 닉네임 입력", max: NAME_MAX, onChange: () => tell(calm, false), onEnter: () => void save() });
      flow.put(field, 24);
      const note = flow.put(text(popup, calm, { width: flow.width, align: "center", size: SIZE.small, color: SOFT }), 12);
      const no = new Button(popup, "취소", () => popup.close(), { width: ASK.button, height: ASK.tall });
      const yes = new Button(popup, "바꾸기", () => void save(), { look: "main", width: ASK.button, height: ASK.tall });
      flow.row([yes, no], { align: "center", gap: 30, space: 24 });

      const tell = (words: string, isWrong: boolean) => {
        note.setText(words).setColor(isWrong ? WINE : SOFT);
        field.setWrong(isWrong);
      };
      const save = async () => {
        if (isSaving) return;
        const wanted = field.value.trim();
        if (!wanted) return tell("닉네임을 적어 주세요.", true);
        if (wanted === me.nickname) return tell("지금 쓰는 닉네임입니다.", true);
        const { nickname, nickname_changes_left: left } = me;
        isSaving = true;
        yes.setOff(true);
        try {
          await world.rename(wanted);
        } catch (error) {
          isSaving = false;
          const { message } = describeError(error);
          const isStale = me.nickname !== nickname || me.nickname_changes_left !== left;
          if (field.scene && !isStale) {
            yes.setOff(false);
            return tell(message, true);
          }
          if (field.scene) popup.close();
          return done(message);
        }
        if (field.scene) popup.close();
        done("닉네임을 바꿨습니다.");
      };
    });
    skin.setInteractive({ cursor: "default" });
    popup.frame.add([shade, box.setPosition((WIDTH - box.width) / 2, Math.round((HEIGHT - box.height) / 2))]);
  });
}
