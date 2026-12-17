import * as server from "./server";

export type Guild = ReturnType<typeof createGuild>;

export const createGuild = (userId: string) => ({
  isMe: (user: { user_id: string }) => user.user_id === userId,
  choices: server.fetchChoices,
  technologies: server.fetchTechnologies,
  findContests: server.findContests,
  contest: server.fetchContest,
  findPosts: server.findPosts,
  post: server.fetchPost,
  myOpenPosts: server.fetchMyOpenPosts,
  createPost: server.createPost,
  updatePost: server.updatePost,
  setPostStatus: server.setPostStatus,
  removePost: server.removePost,
  requestsOf: server.fetchJoinRequests,
  sendRequest: server.sendRequest,
  cancelRequest: server.cancelRequest,
  answerRequest: server.answerRequest,
  proposalsOf: server.fetchJoinProposals,
  sendProposal: server.sendProposal,
  cancelProposal: server.cancelProposal,
  answerProposal: server.answerProposal,
  findStudents: server.findStudents,
  student: server.fetchStudent,
});
