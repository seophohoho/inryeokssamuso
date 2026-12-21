import { loadChoices } from "./choices";
import { authorizeGithub } from "./githubAuth";
import * as server from "./server";

export type Guild = ReturnType<typeof createGuild>;

export const createGuild = (userId: string) => ({
  isMe: (user: { user_id: string }) => user.user_id === userId,
  choices: loadChoices,
  findContests: server.findContests,
  contest: server.fetchContest,
  findPosts: server.findPosts,
  post: server.fetchPost,
  createPost: server.createPost,
  updatePost: server.updatePost,
  setPostStatus: server.setPostStatus,
  removePost: server.removePost,
  contactAuthor: server.contactAuthor,
  contactStudent: server.contactStudent,
  findStudents: server.findStudents,
  student: server.fetchStudent,
  profile: server.fetchProfile,
  saveProfile: server.saveProfile,
  setSeeking: server.setSeeking,
  saveProject: server.saveProject,
  removeProject: server.removeProject,
  github: server.fetchGithub,
  authorizeGithub,
});
