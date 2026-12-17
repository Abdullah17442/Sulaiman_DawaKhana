/**
 * In-memory stand-in for `apiClient`, seeded from the Phase 0 fixtures.
 *
 * It has the same methods and return types as the real client and throws the same
 * `ApiClientError`s for the contract's error cases, so the UI can be built and tested
 * before the FastAPI endpoints exist. State lives only in memory and resets on reload.
 */
import { phase0Fixtures } from "@/fixtures/phase0";
import { ApiClientError, type ApiClient } from "@/services/api-client";
import type {
  ApiErrorDetail,
  ChatMessage,
  Conversation,
  ExtractedDocument,
  PredictionResult,
} from "@/types/api";

type MockOptions = {
  /** Simulated network delay in milliseconds. */
  latencyMs?: number;
};

/** Mirrors backend/api/predict.py. */
const ACCEPTED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
/** Mirrors the backend's default MAX_IMAGE_SIZE_BYTES. */
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const ACCEPTED_DOCUMENT_TYPES = ["application/pdf", "image/jpeg", "image/png", "image/webp"];
const MAX_DOCUMENT_BYTES = 15 * 1024 * 1024;

const MOCK_REPLY =
  "This is a mock reply from the Phase 0 fixtures. The real assistant will explain model results " +
  "and their limitations. Results are decision support, not a confirmed diagnosis.";

export function createMockApiClient({ latencyMs = 400 }: MockOptions = {}): ApiClient {
  const conversations = new Map<string, Conversation>();
  const seeded = structuredClone(phase0Fixtures.conversation);
  conversations.set(seeded.conversation_id, seeded);
  let counter = 0;

  const nextId = (prefix: string) => `${prefix}_mock_${++counter}`;
  const now = () => new Date().toISOString();
  const delay = () => new Promise<void>((resolve) => setTimeout(resolve, latencyMs));

  function fail(status: number, code: string, message: string, details: ApiErrorDetail[] = []): never {
    throw new ApiClientError(message, status, code, nextId("req"), details);
  }

  /** Mirrors the backend's Pydantic rule, Field(min_length=1, max_length=4000), and its wording. */
  function requireText(field: string, value: string) {
    const issue = value.length === 0
      ? "String should have at least 1 character"
      : value.length > 4000 ? "String should have at most 4000 characters" : null;
    if (issue) fail(422, "SCHEMA_VALIDATION_ERROR", "The request could not be processed.", [{ field, issue }]);
  }

  /**
   * A mock assistant reply. Following API-Contract.md §5.3, it restates a referenced
   * prediction unchanged and never presents it as a diagnosis.
   */
  function replyTo(conversation: Conversation, predictionId?: string): string {
    const prediction = conversation.predictions?.find((item) => item.prediction_id === predictionId);
    if (!prediction) return MOCK_REPLY;
    return (
      `The ${prediction.model_type} model's recorded result is "${prediction.prediction}". ` +
      "This is decision support from a research model, not a confirmed diagnosis. " +
      "Please discuss it with a healthcare professional. (Mock reply from the Phase 0 fixtures.)"
    );
  }

  function find(conversationId: string): Conversation {
    return conversations.get(conversationId) ?? fail(404, "NOT_FOUND", "This conversation could not be found.");
  }

  function findOrCreate(conversationId?: string): Conversation {
    if (conversationId) return find(conversationId);
    const conversation: Conversation = {
      conversation_id: nextId("conv"),
      created_at: now(),
      messages: [],
      predictions: [],
    };
    conversations.set(conversation.conversation_id, conversation);
    return conversation;
  }

  function addPrediction(
    template: PredictionResult,
    conversationId: string | undefined,
  ): PredictionResult {
    const conversation = findOrCreate(conversationId);
    const prediction: PredictionResult = {
      ...template,
      prediction_id: nextId(`pred_${template.model_type === "image" ? "img" : "txt"}`),
      conversation_id: conversation.conversation_id,
      created_at: now(),
    };
    conversation.predictions = [...(conversation.predictions ?? []), prediction];
    return structuredClone(prediction);
  }

  return {
    async sendMessage({ message, conversation_id, prediction_id }) {
      await delay();
      requireText("message", message);
      const conversation = findOrCreate(conversation_id);
      const user: ChatMessage = {
        message_id: nextId("msg_user"),
        role: "user",
        message,
        message_type: "text",
        prediction_id: prediction_id ?? null,
        created_at: now(),
      };
      const assistant: ChatMessage = {
        message_id: nextId("msg_assistant"),
        role: "assistant",
        message: replyTo(conversation, prediction_id),
        message_type: "text",
        prediction_id: prediction_id ?? null,
        created_at: now(),
      };
      conversation.messages.push(user, assistant);
      return {
        conversation_id: conversation.conversation_id,
        message_id: assistant.message_id,
        role: "assistant",
        message: assistant.message,
        created_at: assistant.created_at,
      };
    },

    async predictText({ text, conversation_id }) {
      await delay();
      requireText("text", text);
      return addPrediction(phase0Fixtures.textPrediction, conversation_id);
    },

    async predictImage(file, conversationId) {
      await delay();
      if (!ACCEPTED_IMAGE_TYPES.includes(file.type)) {
        fail(415, "UNSUPPORTED_MEDIA_TYPE", "Only JPEG, PNG, and WebP images are supported.");
      }
      if (file.size > MAX_IMAGE_BYTES) {
        fail(413, "FILE_TOO_LARGE", "The uploaded image exceeds the maximum allowed size.");
      }
      return addPrediction(phase0Fixtures.imagePrediction, conversationId);
    },

    async extractDocument(file, conversationId) {
      await delay();
      if (!ACCEPTED_DOCUMENT_TYPES.includes(file.type)) {
        fail(415, "UNSUPPORTED_MEDIA_TYPE", "Only PDF, JPEG, PNG, and WebP documents are supported.");
      }
      if (file.size > MAX_DOCUMENT_BYTES) {
        fail(413, "FILE_TOO_LARGE", "The uploaded document exceeds the maximum allowed size.");
      }
      const conversation = findOrCreate(conversationId);
      const result: ExtractedDocument = {
        document_id: nextId("doc"),
        conversation_id: conversation.conversation_id,
        extracted_text: "Lab Report\nHemoglobin 12.5 g/dL",
        source: {
          filename: file.name,
          content_type: file.type,
          file_size: file.size,
          page_count: 1,
          extraction_method: "ocr",
        },
      };
      conversation.messages.push({
        message_id: nextId("msg_assistant"),
        role: "assistant",
        message: `This is the text I read from ${file.name}. Please check that it is right. ` +
          `You can now ask me about it.\n\n${result.extracted_text}`,
        message_type: "guidance",
        created_at: now(),
      });
      return structuredClone(result);
    },

    async getHistory(conversationId) {
      await delay();
      const { conversation_id, messages } = find(conversationId);
      return structuredClone({ conversation_id, messages });
    },

    async getConversation(conversationId) {
      await delay();
      return structuredClone(find(conversationId));
    },

    async deleteConversation(conversationId) {
      await delay();
      find(conversationId);
      conversations.delete(conversationId);
      return { conversation_id: conversationId, deleted: true };
    },

    async getHealth() {
      await delay();
      return structuredClone(phase0Fixtures.health);
    },
  };
}
