import type { ChannelList } from "@shared/types/contracts";
import { request } from "@/shared/api/request";

export const fetchChannels = async () => (await request<ChannelList>("/realtime/channels")).data.items;
