import type {
  ApiEnvelope,
  ApiErrorBody,
  ApiErrorDetail,
  ChatReply,
  Conversation,
  DeleteConversationResult,
  ExtractedDocument,
  HealthStatus,
  History,
  PredictionResult,
} from "@/types/api";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
    public readonly requestId?: string,
    public readonly details: ApiErrorDetail[] = [],
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

type RequestOptions = Omit<RequestInit, "body"> & { body?: BodyInit | null };

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      cache: "no-store",
      headers: typeof FormData !== "undefined" && options.body instanceof FormData
        ? options.headers
        : { "Content-Type": "application/json", ...options.headers },
    });
  } catch {
    throw new ApiClientError("The service could not be reached. Check your connection and try again.", 0);
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = payload as ApiErrorBody | null;
    throw new ApiClientError(
      error?.error?.message ?? "The request could not be completed. Please try again.",
      response.status,
      error?.error?.code,
      error?.error?.request_id,
      error?.error?.details ?? [],
    );
  }

  if (!payload || typeof payload !== "object" || !("data" in payload)) {
    throw new ApiClientError("The service returned an unexpected response.", response.status);
  }
  return (payload as ApiEnvelope<T>).data;
}

export const apiClient = {
  sendMessage(input: { message: string; conversation_id?: string; prediction_id?: string }) {
    return request<ChatReply>("/api/v1/chat/message", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  predictText(input: { text: string; conversation_id?: string }) {
    return request<PredictionResult>("/api/v1/predict/text", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  predictImage(file: File, conversationId?: string) {
    const body = new FormData();
    body.append("file", file);
    if (conversationId) body.append("conversation_id", conversationId);
    return request<PredictionResult>("/api/v1/predict/image", { method: "POST", body });
  },

  extractDocument(file: File, conversationId?: string) {
    const body = new FormData();
    body.append("file", file);
    if (conversationId) body.append("conversation_id", conversationId);
    return request<ExtractedDocument>("/api/v1/documents/extract", { method: "POST", body });
  },

  getHistory(conversationId: string) {
    const query = new URLSearchParams({ conversation_id: conversationId });
    return request<History>(`/api/v1/chat/history?${query.toString()}`);
  },

  getConversation(conversationId: string) {
    return request<Conversation>(`/api/v1/chat/${encodeURIComponent(conversationId)}`);
  },

  deleteConversation(conversationId: string) {
    return request<DeleteConversationResult>(`/api/v1/chat/${encodeURIComponent(conversationId)}`, {
      method: "DELETE",
    });
  },

  getHealth() {
    return request<HealthStatus>("/api/v1/health");
  },
};

export type ApiClient = typeof apiClient;
