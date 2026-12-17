export type ApiEnvelope<T> = { data: T };

export type ApiErrorDetail = { field?: string | null; issue: string };

export type ApiErrorBody = {
  error: {
    code: string;
    message: string;
    details?: ApiErrorDetail[];
    request_id?: string;
  };
};

export type ChatRole = "user" | "assistant";
export type MessageType = "text" | "prediction" | "guidance";
export type PredictionInputType = "image" | "text";

export type ChatMessage = {
  message_id: string;
  role: ChatRole;
  message: string;
  message_type?: MessageType;
  prediction_id?: string | null;
  created_at: string;
};

export type AssessmentLevel =
  | "covid" | "reports" | "questions" | "unclear" | "urgent" | "test_soon" | "watch" | "other";

/** What to tell the user about a result, decided by the backend's confidence bands. */
export type Assessment = { level: AssessmentLevel; title: string; message: string };

export type PredictionResult = {
  prediction_id: string;
  conversation_id: string | null;
  model_type: PredictionInputType;
  prediction: string;
  confidence?: number | null;
  guidance?: string | null;
  assessment?: Assessment;
  created_at: string;
};

export type ChatReply = {
  conversation_id: string;
  message_id: string;
  role: "assistant";
  message: string;
  created_at: string;
  /** Set when the assistant recorded a new model result in this reply. */
  prediction_id?: string | null;
};

export type Conversation = {
  conversation_id: string;
  created_at?: string;
  messages: ChatMessage[];
  predictions?: PredictionResult[];
};

export type History = {
  conversation_id: string;
  messages: ChatMessage[];
};

export type DeleteConversationResult = {
  conversation_id: string;
  deleted: boolean;
};

export type HealthStatus = { status: string; service: string };

export type ExtractedDocument = {
  document_id: string;
  conversation_id: string | null;
  extracted_text: string;
  source: {
    filename: string;
    content_type: string;
    file_size: number;
    page_count: number;
    extraction_method: "pdf_text" | "ocr";
  };
};
