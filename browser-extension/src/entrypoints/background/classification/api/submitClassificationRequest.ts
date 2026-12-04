import z from "zod";
import type { SocialNetworkName } from "@/shared/model/SocialNetworkName";
import { apiBaseUrl } from "./baseUrl";
import { ClassificationApiError } from "./ClassificationApiError";
import { apiToken } from "./apiToken";

export type ClassificationRequest = {
  social_network?: SocialNetworkName;
  post_id?: string;
  title?: string;
  text_content?: string;
  author: ClassificationAuthor;
  comments: ClassificationComment[];
};

export type ClassificationComment = {
  id: string;
  comment_id?: string;
  comment_url?: string;
  text_content: string;
  author: ClassificationAuthor;
  replies: ClassificationComment[];
};

export type ClassificationAuthor = {
  name: string;
  account_href: string;
};

export const ClassificationResponse = z.object({
  job_id: z.string(),
});
export type ClassificationResponse = z.infer<typeof ClassificationResponse>;

export async function postClassificationRequest(
  classificationRequest: ClassificationRequest,
): Promise<ClassificationResponse> {
  const response = await fetch(apiBaseUrl + "/classification/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-token": apiToken,
    },
    body: JSON.stringify(classificationRequest),
  });

  if (response.ok) {
    const data = (await response.json()) as unknown;
    return ClassificationResponse.parse(data);
  } else {
    throw new ClassificationApiError(response.status, await response.text());
  }
}
