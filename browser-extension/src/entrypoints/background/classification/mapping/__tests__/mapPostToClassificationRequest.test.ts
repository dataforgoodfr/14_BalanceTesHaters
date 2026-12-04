import { expect, it } from "vitest";
import type {
  CommentSnapshot,
  PostSnapshot,
} from "@/shared/model/PostSnapshot";
import { SocialNetwork } from "@/shared/model/SocialNetworkName";
import { mapPostToClassificationRequest } from "../mapPostToClassificationRequest";

it("keeps snapshot and platform IDs distinct, including nested replies", () => {
  const author = { name: "Author", accountHref: "https://example.com/author" };
  const comment: CommentSnapshot = {
    id: "reply-snapshot",
    commentId: "platform-reply",
    textContent: "Reply",
    author,
    publishedAt: { type: "absolute", date: "2026-01-01T00:00:00Z" },
    scrapedAt: "2026-01-02T00:00:00Z",
    nbLikes: 0,
    replies: [],
  };
  const post: PostSnapshot = {
    id: "post-snapshot",
    postId: "platform-post",
    socialNetwork: SocialNetwork.YouTube,
    url: "https://example.com/post",
    author,
    publishedAt: comment.publishedAt,
    scrapedAt: comment.scrapedAt,
    comments: [
      {
        ...comment,
        id: "root-snapshot",
        commentId: "platform-root",
        replies: [comment],
      },
    ],
  };

  const request = mapPostToClassificationRequest(post);

  expect(request.comments[0]).toMatchObject({
    id: "root-snapshot",
    comment_id: "platform-root",
    replies: [
      {
        id: "reply-snapshot",
        comment_id: "platform-reply",
      },
    ],
  });
});
