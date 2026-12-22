import { startMetrics } from "./features/metrics/metrics.js";
import { startServer } from "./server.js";
import { recordError, writeError } from "./shared/errorLog.js";

process.on("uncaughtExceptionMonitor", (error) => writeError("처리하지 못한 오류로 게임 서버가 멈췄습니다.", error));
await startServer(Number(process.env.PORT ?? 2567));
await startMetrics(9464).catch((error) => recordError("측정값 서버를 열지 못했습니다.", error));
