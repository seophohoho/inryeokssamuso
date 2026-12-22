import { startMetrics } from "./features/metrics/metrics.js";
import { startServer } from "./server.js";

await startServer(Number(process.env.PORT ?? 2567));
await startMetrics(9464).catch((error) => console.error("측정값 서버를 열지 못했습니다.", error));
