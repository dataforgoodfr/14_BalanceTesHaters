import type {
  CommentSnapshot,
  PostSnapshot,
} from "@/shared/model/PostSnapshot";
import type {
  ClassificationAuthor,
  ClassificationComment,
  ClassificationRequest,
} from "../api/submitClassificationRequest";
import type { Author } from "@/shared/model/Author";

export function mapPostToClassificationRequest(
  post: PostSnapshot,
): ClassificationRequest {
  return {
    social_network: post.socialNetwork,
    post_id: post.postId,
    title: post.title,
    text_content: post.textContent,
    author: adaptAuthorForApi(post.author),
    comments: post.comments.map((c) => mapCommentForApi(c)),
  };
}

function mapCommentForApi(comment: CommentSnapshot): ClassificationComment {
  return {
    id: comment.id,
    comment_id: comment.commentId,
    comment_url: comment.url,
    text_content: comment.textContent,
    author: adaptAuthorForApi(comment.author),
    replies: comment.replies.map(mapCommentForApi),
  };
}

function adaptAuthorForApi(author: Author): ClassificationAuthor {
  return {
    name: author.name,
    account_href: author.accountHref,
  };
}
