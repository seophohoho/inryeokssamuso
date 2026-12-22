export const PHOTO_HINT = "JPG, PNG, WebP. 8MB까지. 가운데를 정사각형으로 잘라 씁니다.";

const SIDE = 256;
const QUALITY = 0.9;
const MAX_BYTES = 8 * 1024 * 1024;
const TYPES = ["image/jpeg", "image/png", "image/webp"];

export interface Photo {
  data: string;
  preview: string;
}

export class PhotoError extends Error {}

function pickFile() {
  return new Promise<File | null>((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = TYPES.join(",");
    input.addEventListener("change", () => resolve(input.files?.[0] ?? null));
    input.addEventListener("cancel", () => resolve(null));
    input.click();
  });
}

async function shrink(file: File): Promise<Photo> {
  if (!TYPES.includes(file.type)) throw new PhotoError("JPG, PNG, WebP 사진만 올릴 수 있습니다.");
  if (file.size > MAX_BYTES) throw new PhotoError("사진은 8MB까지 올릴 수 있습니다.");
  const image = await createImageBitmap(file).catch(() => {
    throw new PhotoError("사진을 읽을 수 없습니다. 다른 사진을 골라 주세요.");
  });
  const side = Math.min(image.width, image.height);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = SIDE;
  const context = canvas.getContext("2d")!;
  context.imageSmoothingQuality = "high";
  context.drawImage(image, (image.width - side) / 2, (image.height - side) / 2, side, side, 0, 0, SIDE, SIDE);
  image.close();
  const preview = canvas.toDataURL("image/webp", QUALITY);
  return { data: preview.slice(preview.indexOf(",") + 1), preview };
}

export async function choosePhoto() {
  const file = await pickFile();
  return file && shrink(file);
}
