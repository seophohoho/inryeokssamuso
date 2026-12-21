import { ref } from "vue";
import { useRoute } from "vue-router";
import type { TimeOfDay } from "./PixelCityCanvas.vue";

function currentTime(): TimeOfDay {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 8) return "sunrise";
  if (hour >= 8 && hour < 17) return "day";
  if (hour >= 17 && hour < 20) return "sunset";
  return "night";
}

const mode = ref<TimeOfDay>(currentTime());

export function useCityTime() {
  const time = useRoute().query.time;
  if (time === "sunrise" || time === "day" || time === "sunset" || time === "night") mode.value = time;
  return mode;
}
