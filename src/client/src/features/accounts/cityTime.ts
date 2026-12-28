import { ref } from "vue";
import { useRoute } from "vue-router";
import { isTimeOfDay, timeOfDay, type TimeOfDay } from "@/shared/timeOfDay";

const mode = ref<TimeOfDay>(timeOfDay());

export function useCityTime() {
  const { time } = useRoute().query;
  if (isTimeOfDay(time)) mode.value = time;
  return mode;
}
