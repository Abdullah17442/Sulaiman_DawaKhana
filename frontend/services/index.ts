/**
 * The service layer the UI imports. Set NEXT_PUBLIC_USE_MOCK_API=true to use the
 * Phase 0 fixtures instead of the FastAPI backend; switch it off once the real
 * endpoints are ready. Components do not change either way.
 */
import { apiClient, type ApiClient } from "@/services/api-client";
import { createMockApiClient } from "@/services/mock-api-client";

export { ApiClientError, type ApiClient } from "@/services/api-client";

export const isMockApi = process.env.NEXT_PUBLIC_USE_MOCK_API === "true";

export const api: ApiClient = isMockApi ? createMockApiClient() : apiClient;
