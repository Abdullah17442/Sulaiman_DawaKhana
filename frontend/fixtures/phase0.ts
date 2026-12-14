/**
 * Phase 0 fixtures: sample API responses taken from API-Contract.md (sections 4 and 5).
 *
 * Shared, agreed example data for building the UI before the FastAPI endpoints exist.
 * Prediction labels and confidence values are placeholders: the real values depend on
 * the trained models (API-Contract.md §5.1–5.2). Update these when the contract changes.
 */
import type {
  ApiErrorBody,
  ChatMessage,
  ChatReply,
  Conversation,
  DeleteConversationResult,
  HealthStatus,
  History,
  PredictionResult,
} from "@/types/api";

const CONVERSATION_ID = "conv_abc123";

const imagePrediction: PredictionResult = {
  prediction_id: "pred_img_001",
  conversation_id: CONVERSATION_ID,
  model_type: "image",
  prediction: "MODEL_OUTPUT_LABEL",
  confidence: 0.92,
  guidance: "Decision-support guidance reviewed for the application.",
  created_at: "2026-12-10T08:30:00Z",
};

const textPrediction: PredictionResult = {
  prediction_id: "pred_txt_001",
  conversation_id: CONVERSATION_ID,
  model_type: "text",
  prediction: "MODEL_OUTPUT_LABEL",
  confidence: 0.87,
  guidance: "Decision-support guidance reviewed for the application.",
  created_at: "2026-12-10T08:35:00Z",
};

const messages: ChatMessage[] = [
  {
    message_id: "msg_user_001",
    role: "user",
    message: "Please explain this result.",
    message_type: "text",
    prediction_id: null,
    created_at: "2026-12-10T08:39:00Z",
  },
  {
    message_id: "msg_assistant_002",
    role: "assistant",
    message:
      "I can explain the model output and its limitations. This result is decision support, not a confirmed diagnosis.",
    message_type: "text",
    prediction_id: null,
    created_at: "2026-12-10T08:40:00Z",
  },
];

const conversation: Conversation = {
  conversation_id: CONVERSATION_ID,
  created_at: "2026-12-10T08:20:00Z",
  messages,
  predictions: [imagePrediction],
};

const chatReply: ChatReply = {
  conversation_id: CONVERSATION_ID,
  message_id: "msg_assistant_002",
  role: "assistant",
  message: messages[1].message,
  created_at: "2026-12-10T08:40:00Z",
};

const history: History = { conversation_id: CONVERSATION_ID, messages };

const deleteResult: DeleteConversationResult = { conversation_id: CONVERSATION_ID, deleted: true };

const health: HealthStatus = { status: "ok", service: "covid-ai-chatbot-api" };

const validationError: ApiErrorBody = {
  error: {
    code: "VALIDATION_ERROR",
    message: "The request could not be processed.",
    details: [{ field: "text", issue: "This field is required." }],
    request_id: "req_xyz789",
  },
};

const serverError: ApiErrorBody = {
  error: {
    code: "AI_SERVICE_UNAVAILABLE",
    message: "Upstream model service failed while processing the request.",
    request_id: "req_server_error_001",
  },
};

export const phase0Fixtures = {
  conversation,
  history,
  chatReply,
  imagePrediction,
  textPrediction,
  deleteResult,
  health,
  validationError,
  serverError,
} as const;
