import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { wearName } from "../character/names";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { paper, text } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { SHADE, SIZE, SOFT, WINE } from "../ui/theme";
import type { World } from "../world/world";

const ASK = { w: 600, button: 192, tall: 60 };
const NAME_MAX = 30;
const CALM = "빈칸으로 저장하면 이름을 지웁니다.";

export function openPetName(scene: Phaser.Scene, world: World, pet: string, done: (words: string) => void) {
  const nickname = () => world.petOf(pet)?.nickname ?? null;
  openPopup(scene, (popup) => {
    const shade = new Phaser.GameObjects.Rectangle(popup, 0, 0, WIDTH, HEIGHT, SHADE, 0.5).setOrigin(0);
    let isSaving = false;
    const { box, skin } = paper(popup, "panel", ASK.w, 42, (flow) => {
      flow.text(`${wearName("pet", pet)} 이름 짓기`, { align: "center", bold: true });
      const field = new Field(popup, { width: flow.width, hint: "펫 이름 입력", max: NAME_MAX, value: nickname() ?? "", onChange: () => tell(CALM, false), onEnter: () => void save() });
      flow.put(field, 24);
      const note = flow.put(text(popup, CALM, { width: flow.width, align: "center", size: SIZE.small, color: SOFT }), 12);
      const no = new Button(popup, "취소", () => popup.close(), { width: ASK.button, height: ASK.tall });
      const yes = new Button(popup, "저장", () => void save(), { look: "main", width: ASK.button, height: ASK.tall });
      flow.row([yes, no], { align: "center", gap: 30, space: 24 });

      const tell = (words: string, isWrong: boolean) => {
        note.setText(words).setColor(isWrong ? WINE : SOFT);
        field.setWrong(isWrong);
      };
      const save = async () => {
        if (isSaving) return;
        const wanted = field.value.trim() || null;
        if (wanted === nickname()) return popup.close();
        isSaving = true;
        yes.setOff(true);
        try {
          await world.namePet(pet, wanted);
        } catch (error) {
          isSaving = false;
          const { message } = describeError(error);
          if (!field.scene) return done(message);
          yes.setOff(false);
          return tell(message, true);
        }
        if (field.scene) popup.close();
        done(wanted ? "펫 이름을 지었습니다." : "펫 이름을 지웠습니다.");
      };
    });
    skin.setInteractive({ cursor: "default" });
    popup.frame.add([shade, box.setPosition((WIDTH - box.width) / 2, Math.round((HEIGHT - box.height) / 2))]);
  });
}
